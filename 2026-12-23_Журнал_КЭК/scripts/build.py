# -*- coding: utf-8 -*-
"""«Журнал клинико-экспертной комиссии (КЭК)» в шаблоне заказчика (IDML InDesign 18, A4 альбомная, развороты).

python3 -I build.py [--spreads N]  ->  out/Zhurnal_KEK(.idml|.pdf)      (N_SPREADS по умолчанию 1)

Шаблон src/template.idml берётся целиком (Resources, MasterSpreads A/B, Section, Layer, Preferences, metadata).
  * стр. 1 — story u161a: текст заменён на «журнал / клинико-экспертной комиссии / (КЭК)» в тех же двух
    CharacterStyleRange шаблона (Cambria Bold 24; первая строка AllCaps, как в шаблоне), фрейм тот же;
    u1631, u1648 — без изменений;
  * развороты таблицы — разворот u984 шаблона (мастер B) и его копии; фрейм u9a6 (монтажный стол) — только на первом;
  * последняя стр. — разворот u167d шаблона («прошнуровано» u1236 + Rectangle u122a с PDF по ссылке) без изменений;
  * таблица — ОДНА Table в ОДНОЙ истории; на каждом развороте текстовый фрейм цепочки, пересекающий корешок:
    от наружного поля левой страницы до наружного поля правой, сверху/снизу — поля шаблона.
    HeaderRowCount=3 (2 строки шапки + номера граф) — шапка повторяется на каждом следующем развороте.
"""
import sys, os, re, zipfile, importlib.util, math, json, copy
from xml.sax.saxutils import escape as _esc
from lxml import etree
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "src/template.idml")
OUT = os.path.join(HERE, "out"); TMP = os.path.join(HERE, "tools_lay")
NAME = "Zhurnal_KEK"
FD = "/home/claude/kf/fonts"
for _wg in ("Regular", "Bold", "Italic", "BoldItalic"):
    pdfmetrics.registerFont(TTFont("C-" + _wg, f"{FD}/Cambria-{_wg}.ttf"))
def font(wg): return "C-" + wg

MM = 72 / 25.4
LS = "\u2028"
ASC = 1593 / 2048; DESC = 455 / 2048; CAP = 1365 / 2048
IDSTYLE = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}
WG_OF = {v: k for k, v in IDSTYLE.items()}
HJ = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign"}
VJ = {"T": "TopAlign", "C": "CenterAlign", "B": "BottomAlign"}
LAYER = "uc5"
SP_STEP = 775.2755905510003          # шаг разворотов шаблона по вертикали (pt)
PFX = "ukek"
WARN = []

def esc(s): return _esc(s, {'"': "&quot;"})
def fnum(v, d=6):
    s = f"{v:.{d}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s
def xparse(b): return etree.fromstring(b, etree.XMLParser(remove_blank_text=False))
def xdump(root): return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + etree.tostring(root, encoding="UTF-8")
def mat(s): return [float(v) for v in s.split()]
def apply(m, x, y): return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])
def sw(t, wg, size, tr=0.0): return pdfmetrics.stringWidth(t, font(wg), size) + tr / 1000 * size * len(t)

# ===================================================================== стили таблицы
STYLES = {}   # имя -> dict(size, wg, al, lead)
def style(name, size, wg="Regular", al="C", lead=None):
    v = dict(size=float(size), wg=wg, al=al, lead=float(lead) if lead else round(size * 1.1, 3))
    if name in STYLES and STYLES[name] != v: raise ValueError(f"стиль {name}: {STYLES[name]} != {v}")
    STYLES[name] = v; return name

def style_xml(nm):
    s = STYLES[nm]
    return (f'<ParagraphStyle Self="ParagraphStyle/{esc(nm)}" Name="{esc(nm)}" Imported="false" NextStyle="ParagraphStyle/{esc(nm)}" '
            f'KeyboardShortcut="0 0" FontStyle="{IDSTYLE[s["wg"]]}" PointSize="{fnum(s["size"])}" Justification="{HJ[s["al"]]}" '
            f'FillColor="Color/Black" Tracking="0" Capitalization="Normal" Hyphenation="false" AppliedLanguage="$ID/Russian" '
            f'LeftIndent="0" RightIndent="0" FirstLineIndent="0" SpaceBefore="0" SpaceAfter="0" KerningMethod="$ID/Metrics" '
            f'MinimumWordSpacing="80" DesiredWordSpacing="100" MaximumWordSpacing="133">'
            f'<Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor>'
            f'<AppliedFont type="string">Cambria</AppliedFont><Leading type="unit">{fnum(s["lead"])}</Leading></Properties></ParagraphStyle>')

# ===================================================================== модель таблицы (pt)
class Table:
    """cols/rows — pt; cells: dict(c, r, cs, rs, text[list], st, h, v, ins(t,l,b,r pt)); Hg/Vg — толщины граней."""
    def __init__(self, cols, rows, cells, hdr, hw, vw, inset):
        self.cols, self.rows, self.hdr = cols, rows, hdr
        self.empty_style = None
        nc, nr = len(cols), len(rows)
        self.xs = [0.0]; self.ys = [0.0]
        for c in cols: self.xs.append(self.xs[-1] + c)
        for r in rows: self.ys.append(self.ys[-1] + r)
        own = [[None] * nc for _ in range(nr)]; out = []
        for d in cells:
            d = dict(d); d.setdefault("cs", 1); d.setdefault("rs", 1); d.setdefault("v", "C")
            t = d.get("text"); d["text"] = [] if not t else ([t] if isinstance(t, str) else list(t))
            d.setdefault("h", STYLES[d["st"]]["al"]); d.setdefault("ins", inset)
            for r in range(d["r"], d["r"] + d["rs"]):
                for c in range(d["c"], d["c"] + d["cs"]):
                    if own[r][c] is not None: raise ValueError(f"ячейка {c}:{r} занята дважды")
                    own[r][c] = len(out)
            out.append(d)
        for r in range(nr):
            for c in range(nc):
                if own[r][c] is None:
                    own[r][c] = len(out); out.append(dict(c=c, r=r, cs=1, rs=1, text=[], st=None, h="L", v="C", ins=inset))
        self.cells, self.own = out, own
        Hg = [[(hw(i, c) if (i in (0, nr) or own[i - 1][c] != own[i][c]) else None) for c in range(nc)] for i in range(nr + 1)]
        Vg = [[(vw(j, r) if (j in (0, nc) or own[r][j - 1] != own[r][j]) else None) for r in range(nr)] for j in range(nc + 1)]
        for d in out:
            c, r, cs, rs = d["c"], d["r"], d["cs"], d["rs"]
            for nm, seg in (("верх", [Hg[r][k] for k in range(c, c + cs)]), ("низ", [Hg[r + rs][k] for k in range(c, c + cs)]),
                            ("лево", [Vg[c][k] for k in range(r, r + rs)]), ("право", [Vg[c + cs][k] for k in range(r, r + rs)])):
                if len(set(seg)) != 1: raise ValueError(f"ячейка {c}:{r}: грань «{nm}» разной толщины {seg}")
            d["edges"] = (Hg[r][c], Vg[c][r], Hg[r + rs][c], Vg[c + cs][r])
        self.Hg, self.Vg = Hg, Vg

    def box(self, d):
        t, l, b, r = d["ins"]
        return (self.xs[d["c"]] + l, self.ys[d["r"]] + t, self.xs[d["c"] + d["cs"]] - r, self.ys[d["r"] + d["rs"]] - b)

    def layout(self, d):
        """[(строка, x_левый, базовая)] от угла таблицы (pt). Первая базовая — CapHeight (FirstBaselineOffset=CapHeight)."""
        if not d["text"]: return []
        s = STYLES[d["st"]]; x1, y1, x2, y2 = self.box(d)
        cap = CAP * s["size"]; blk = cap + (len(d["text"]) - 1) * s["lead"]
        top = {"T": y1, "C": (y1 + y2) / 2 - blk / 2, "B": y2 - blk}[d["v"]]
        res = []
        for i, t in enumerate(d["text"]):
            w = sw(t, s["wg"], s["size"])
            xl = {"L": x1, "C": (x1 + x2) / 2 - w / 2, "R": x2 - w}[d["h"]]
            res.append((t, xl, top + cap + i * s["lead"]))
        return res

    def check_fit(self):
        """строки помещаются в ячейки: ширина (запас 2 % на расхождение метрик) и высота (с выносными вниз).
        -> (мин. запас по высоте (pt, c, r), мин. зазор текст–линия по ширине с каждой стороны (pt, c, r, строка))"""
        hmin = wmin = None
        for d in self.cells:
            if not d["text"]: continue
            s = STYLES[d["st"]]; x1, y1, x2, y2 = self.box(d)
            for t in d["text"]:
                w = sw(t, s["wg"], s["size"])
                if w * 1.02 > x2 - x1 + 1e-6:
                    raise ValueError(f"ячейка {d['c']}:{d['r']}: «{t}» шире ячейки ({w / MM:.2f} мм ×1,02 > {(x2 - x1) / MM:.2f} мм)")
                gap = ((self.xs[d["c"] + d["cs"]] - self.xs[d["c"]]) - w) / 2
                if wmin is None or gap < wmin[0]: wmin = (gap, d["c"], d["r"], t)
            need = CAP * s["size"] + (len(d["text"]) - 1) * s["lead"] + DESC * s["size"]
            if need > y2 - y1 + 1e-6:
                raise ValueError(f"ячейка {d['c']}:{d['r']}: текст по высоте {need / MM:.2f} мм > {(y2 - y1) / MM:.2f} мм")
            if hmin is None or (y2 - y1) - need < hmin[0]: hmin = ((y2 - y1) - need, d["c"], d["r"])
        return hmin, wmin

    def strokes(self, row_ids):
        """линии для набора строк row_ids, выводимых подряд от y=0 (шапка + кусок тела).
        -> [(x1, y1, x2, y2, pt)] в координатах фрейма."""
        ys = [0.0]
        for r in row_ids: ys.append(ys[-1] + self.rows[r])
        res = []
        def runs(seq):
            k = 0
            while k < len(seq):
                w = seq[k]; j = k
                while j + 1 < len(seq) and seq[j + 1] == w: j += 1
                if w: yield k, j + 1, w
                k = j + 1
        hl = [(ys[k], self.Hg[r]) for k, r in enumerate(row_ids)] + [(ys[-1], self.Hg[row_ids[-1] + 1])]
        for y, seq in hl:
            for a, b, w in runs(seq):
                e = w / 2; res.append((self.xs[a] - e, y, self.xs[b] + e, y, w))
        for j, seq_all in enumerate(self.Vg):
            seq = [seq_all[r] for r in row_ids]
            for a, b, w in runs(seq):
                e = w / 2; res.append((self.xs[j], ys[a] - e, self.xs[j], ys[b] + e, w))
        return res

def idml_table(T, tid):
    nc, nr = len(T.cols), len(T.rows)
    BL, SOL = "Color/Black", "StrokeStyle/$ID/Solid"
    def border(name, seq):
        s = set(seq)
        if len(s) != 1 or None in s: return ""
        w = s.pop()
        return (f' {name}BorderStrokeWeight="{fnum(w)}" {name}BorderStrokeColor="{BL if w else "Swatch/None"}" '
                f'{name}BorderStrokeType="{SOL}" {name}BorderStrokeTint="100"')
    t = (f'<Table Self="{tid}" HeaderRowCount="{T.hdr}" FooterRowCount="0" BodyRowCount="{nr - T.hdr}" ColumnCount="{nc}" '
         f'AppliedTableStyle="TableStyle/$ID/[Basic Table]" TableDirection="LeftToRightDirection" SpaceBefore="0" SpaceAfter="0" '
         f'HeaderRegion="RepeatEveryTextColumn" SkipFirstHeader="false"'
         + border("Top", T.Hg[0]) + border("Bottom", T.Hg[-1]) + border("Left", T.Vg[0]) + border("Right", T.Vg[-1]) + '>')
    for r, h in enumerate(T.rows):
        hp = repr(h)
        t += f'<Row Self="{tid}Row{r}" Name="{r}" SingleRowHeight="{hp}" MinimumHeight="{hp}" AutoGrow="false"/>'
    for c, w in enumerate(T.cols):
        t += f'<Column Self="{tid}Column{c}" Name="{c}" SingleColumnWidth="{repr(w)}"/>'
    for d in sorted(T.cells, key=lambda d: (d["r"], d["c"])):
        ti, li, bi, ri = d["ins"]
        e = ""
        for nm, w in zip(("Top", "Left", "Bottom", "Right"), d["edges"]):
            w = w or 0
            e += (f' {nm}EdgeStrokeWeight="{fnum(w)}" {nm}EdgeStrokeColor="{BL if w else "Swatch/None"}" '
                  f'{nm}EdgeStrokeType="{SOL}" {nm}EdgeStrokeTint="100"')
        st = d["st"] or T.empty_style
        j = "" if HJ[d["h"]] == STYLES[st]["al"] else f' Justification="{HJ[d["h"]]}"'
        cont = f'<Content>{esc(LS.join(d["text"])).replace(LS, "&#x2028;")}</Content>' if d["text"] else ""
        t += (f'<Cell Self="{tid}i{d["c"]}i{d["r"]}" Name="{d["c"]}:{d["r"]}" RowSpan="{d["rs"]}" ColumnSpan="{d["cs"]}" '
              f'AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" VerticalJustification="{VJ[d["v"]]}" '
              f'FirstBaselineOffset="CapHeight" ClipContentToCell="false" '
              f'TextTopInset="{fnum(ti)}" TextLeftInset="{fnum(li)}" TextBottomInset="{fnum(bi)}" TextRightInset="{fnum(ri)}"{e}>'
              f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(st)}"{j}>'
              f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{cont}</CharacterStyleRange>'
              f'</ParagraphStyleRange></Cell>')
    return t + '</Table>'

STORY_HDR = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">')
def table_story(sid, T, tid):
    return (STORY_HDR + f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" '
            f'StoryTitle="$ID/" AppliedNamedGrid="n">'
            f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" '
            f'StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(T.empty_style)}">'
            f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{idml_table(T, tid)}'
            f'</CharacterStyleRange></ParagraphStyleRange></Story></idPkg:Story>').encode("utf-8")

def load_mod(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

# ===================================================================== истории шаблона для PDF
def tpl_story(xml_bytes, styles_root):
    sty = {el.get("Self"): el for el in styles_root.iter("ParagraphStyle")}
    def sattr(name, a, default):
        while name:
            el = sty.get(name)
            if el is None: break
            if el.get(a) is not None: return el.get(a)
            b = el.find("Properties/BasedOn"); name = ("ParagraphStyle/" + b.text) if b is not None else None
        return default
    root = xparse(xml_bytes); paras = []; cur = None
    for psr in root.iter("ParagraphStyleRange"):
        ps = psr.get("AppliedParagraphStyle")
        al = psr.get("Justification") or sattr(ps, "Justification", "LeftAlign")
        fli = float(psr.get("FirstLineIndent") or sattr(ps, "FirstLineIndent", "0"))
        size0 = float(sattr(ps, "PointSize", "12"))
        def newp():
            p = dict(al=al, fli=fli, runs=[], size0=size0); paras.append(p); return p
        if cur is None: cur = newp()
        for csr in psr.iter("CharacterStyleRange"):
            sz = float(csr.get("PointSize") or size0)
            fs = csr.get("FontStyle") or sattr(ps, "FontStyle", "Regular")
            wg = WG_OF[fs]
            tr = float(csr.get("Tracking") or 0); caps = csr.get("Capitalization") == "AllCaps"
            for ch in csr:
                if ch.tag == "Content":
                    t = ch.text or ""
                    cur["runs"].append(dict(t=t.upper() if caps else t, wg=wg, size=sz, tr=tr))
                elif ch.tag == "Br":
                    cur["end_size"] = sz; cur = newp()
    if paras and not paras[-1]["runs"]: paras.pop()
    return paras

TOL = 1.0
def compose(paras, width):
    out = []
    for p in paras:
        toks = []
        for r in p["runs"]:
            for piece in re.split(r"( |\t)", r["t"]):
                if piece: toks.append(dict(r, t=piece))
        lines, cur, x = [], [], p["fli"]
        for tk in toks:
            if tk["t"] == "\t":
                x = (math.floor(x / 36.0 + 1e-6) + 1) * 36.0
                cur.append(dict(tk, t="", tab_to=x)); continue
            w = sw(tk["t"], tk["wg"], tk["size"], tk["tr"])
            if cur and tk["t"] != " " and x + w > width + TOL:
                lines.append(cur); cur, x = [], 0.0
            cur.append(dict(tk)); x += w
        lines.append(cur)
        out.append((p, lines))
    return out

# ===================================================================== шаблон
class TPage:
    def __init__(self, el, spread_el):
        self.el, self.spread = el, spread_el
        gb = mat(el.get("GeometricBounds")); it = mat(el.get("ItemTransform"))
        self.x0, self.y0 = apply(it, gb[1], gb[0])          # угол страницы в координатах разворота
        self.w, self.h = gb[3] - gb[1], gb[2] - gb[0]
        self.self = el.get("Self")
    def S(self, x, y): return (self.x0 + x, self.y0 + y)
    def P(self, X, Y): return (X - self.x0, Y - self.y0)

def item_box(el, pg):
    m = mat(el.get("ItemTransform"))
    pts = [pg.P(*apply(m, *map(float, pp.get("Anchor").split()))) for pp in el.find("Properties").iter("PathPointType")]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

TITLE = ["журнал", "клинико-экспертной комиссии", "(КЭК)"]
def new_title(xml_bytes):
    """u161a: те же два CharacterStyleRange шаблона (1-й — AllCaps «журнал», 2-й — как набрано), новый текст"""
    root = xparse(xml_bytes)
    csrs = list(root.iter("CharacterStyleRange"))
    assert len(csrs) == 2 and csrs[0].get("Capitalization") == "AllCaps" and csrs[1].get("Capitalization") is None
    c0 = [ch for ch in csrs[0] if ch.tag == "Content"]; assert len(c0) == 1 and c0[0].text == "журнал "
    c0[0].text = TITLE[0]
    tail = None
    for ch in [ch for ch in csrs[1] if ch.tag in ("Content", "Br")]:
        tail = ch.tail; csrs[1].remove(ch)
    for t in TITLE[1:]:
        c = etree.SubElement(csrs[1], "Content"); c.text = t; c.tail = tail
        b = etree.SubElement(csrs[1], "Br"); b.tail = tail
    return xdump(root)

def main(n_spreads=1):
    z = zipfile.ZipFile(TPL); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    assert order[0] == "mimetype"
    styles_root = xparse(files["Resources/Styles.xml"])
    pref = xparse(files["Resources/Preferences.xml"]).find("DocumentPreference")
    PW, PH = float(pref.get("PageWidth")), float(pref.get("PageHeight"))
    dm = files["designmap.xml"].decode("utf-8")
    assert dm.splitlines()[1].startswith('<?aid style="50" type="document"')
    sp_files = re.findall(r'<idPkg:Spread src="([^"]+)"', dm)
    assert sp_files == ["Spreads/Spread_u1611.xml", "Spreads/Spread_u984.xml", "Spreads/Spread_u167d.xml"], sp_files
    sp = {f: xparse(files[f]) for f in sp_files}

    # ---- титул
    files["Stories/Story_u161a.xml"] = new_title(files["Stories/Story_u161a.xml"])

    # ---- развороты таблицы: u984 + копии
    base = sp["Spreads/Spread_u984.xml"]
    new_sp_files = []
    for k in range(2, n_spreads + 1):
        r = copy.deepcopy(base); s = r.find("Spread")
        s.set("Self", f"{PFX}sp{k}")
        for el in list(s):
            if el.tag not in ("Page", "FlattenerPreference"): s.remove(el)     # фрейм u9a6 монтажного стола — только на 1-м
        for pg, lr in zip(s.findall("Page"), "LR"): pg.set("Self", f"{PFX}pg{k}{lr}")
        m = mat(s.get("ItemTransform")); m[5] = SP_STEP * k; s.set("ItemTransform", " ".join(fnum(v, 10) for v in m))
        fn = f"Spreads/Spread_{PFX}sp{k}.xml"; new_sp_files.append(fn); sp[fn] = r
    last = sp["Spreads/Spread_u167d.xml"].find("Spread")
    m = mat(last.get("ItemTransform")); m[5] = SP_STEP * (n_spreads + 1); last.set("ItemTransform", " ".join(fnum(v, 10) for v in m))
    all_sp = ["Spreads/Spread_u1611.xml", "Spreads/Spread_u984.xml"] + new_sp_files + ["Spreads/Spread_u167d.xml"]
    pages = [TPage(pe, sp[f].find("Spread")) for f in all_sp for pe in sp[f].find("Spread").findall("Page")]
    for i, p in enumerate(pages, 1):
        p.el.set("Name", str(i)); assert abs(p.w - PW) < 0.01 and abs(p.h - PH) < 0.01
    npages = len(pages); assert npages == 2 + 2 * n_spreads
    for k in range(n_spreads):
        L, R = pages[1 + 2 * k], pages[2 + 2 * k]
        assert L.el.get("AppliedMaster") == "u130c" and R.el.get("AppliedMaster") == "u130c"
        assert abs(L.x0 + PW - R.x0) < 1e-6 and abs(R.x0) < 1e-6

    # ---- поля (Page шаблона: Left — внутреннее, Right — наружное)
    mp = pages[1].el.find("MarginPreference")
    M_TOP, M_BOT, M_OUT, M_IN = (float(mp.get(a)) for a in ("Top", "Bottom", "Right", "Left"))
    FW = 2 * (PW - M_OUT); FH = PH - M_TOP - M_BOT

    # ---- таблица
    kt = load_mod(os.path.join(HERE, "kek_table.py"))
    T, meta = kt.build(FW, FH, PW - M_OUT, n_spreads, False, style, Table, MM, WARN)
    assert abs(sum(T.cols) - FW) < 1e-6, (sum(T.cols), FW)
    assert abs(T.xs[meta["spine_col"]] - (PW - M_OUT)) < 1e-6
    per = meta["body_per_spread"]
    assert abs(sum(T.rows[:T.hdr]) + sum(T.rows[T.hdr:T.hdr + per]) - FH) < 1e-6
    sid, tid = f"{PFX}S1", f"{PFX}Tb1"
    files[f"Stories/Story_{sid}.xml"] = table_story(sid, T, tid)
    fids = [f"{PFX}TF{k + 1}" for k in range(n_spreads)]
    frames = []
    for k in range(n_spreads):
        L = pages[1 + 2 * k]; s = L.spread
        x1, y1 = L.S(M_OUT, M_TOP); x2, y2 = L.S(M_OUT + FW, M_TOP + FH)
        pts = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
        pp = "".join(f'<PathPointType Anchor="{fnum(x, 9)} {fnum(y, 9)}" LeftDirection="{fnum(x, 9)} {fnum(y, 9)}" '
                     f'RightDirection="{fnum(x, 9)} {fnum(y, 9)}"/>' for x, y in pts)
        prev = fids[k - 1] if k else "n"; nxt = fids[k + 1] if k + 1 < n_spreads else "n"
        xml = (f'<TextFrame Self="{fids[k]}" ParentStory="{sid}" PreviousTextFrame="{prev}" NextTextFrame="{nxt}" ContentType="TextType" '
               f'ItemLayer="{LAYER}" Locked="false" Visible="true" Name="Таблица КЭК" ItemTransform="1 0 0 1 0 0" '
               f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
               f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray>'
               f'</GeometryPathType></PathGeometry></Properties>'
               f'<TextFramePreference TextColumnCount="1" TextColumnFixedWidth="{fnum(FW, 9)}" FirstBaselineOffset="AscentOffset" '
               f'VerticalJustification="TopAlign" AutoSizingType="Off" IgnoreWrap="false"><Properties><InsetSpacing type="list">'
               f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
               f'<ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference>'
               f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
               f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference></TextFrame>')
        s.append(etree.fromstring(xml)); frames.append((x1, y1, x2, y2))
    for f in all_sp: files[f] = xdump(sp[f])

    # ---- designmap
    i0 = order.index("Spreads/Spread_u984.xml")
    for j, fn in enumerate(new_sp_files): order.insert(i0 + 1 + j, fn)
    order.append(f"Stories/Story_{sid}.xml")
    a = '\t<idPkg:Spread src="Spreads/Spread_u984.xml" />\n'
    assert a in dm
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Spread src="{fn}" />\n' for fn in new_sp_files))
    m = re.search(r'StoryList="([^"]*)"', dm); sl = m.group(1).split(); assert sl[-1] == "uaa"
    sl = sl[:-1] + [sid, "uaa"]
    dm = dm[:m.start()] + f'StoryList="{" ".join(sl)}"' + dm[m.end():]
    a = '\t<idPkg:Story src="Stories/Story_u9a9.xml" />\n'
    assert a in dm
    dm = dm.replace(a, a + f'\t<idPkg:Story src="Stories/Story_{sid}.xml" />\n')
    sec = re.search(r"<Section [^>]*>", dm).group(0)
    assert 'PageStart="u1616"' in sec and pages[0].self == "u1616"
    sec2 = re.sub(r' Length="\d+"', f' Length="{npages}"', sec)
    sec2 = re.sub(r'AlternateLayoutLength="\d+"', f'AlternateLayoutLength="{npages}"', sec2)
    dm = dm.replace(sec, sec2)
    assert re.search(r'<Section [^>]*>\s*<Properties>\s*<PageNumberStyle type="enumeration">Arabic</PageNumberStyle>', dm)
    files["designmap.xml"] = dm.encode("utf-8")

    # ---- стили
    rg = styles_root.find("RootParagraphStyleGroup")
    have = {el.get("Self") for el in rg.iter("ParagraphStyle")}
    for nm in sorted(STYLES):
        assert f"ParagraphStyle/{nm}" not in have
        rg.append(etree.fromstring(style_xml(nm)))
    files["Resources/Styles.xml"] = xdump(styles_root)

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, NAME + ("" if n_spreads == 1 else f"_{n_spreads}razv") + ".idml")
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 23, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)

    # ---- данные для PDF
    tplf = {}
    for pno in (1, npages):
        pg = pages[pno - 1]
        for el in pg.spread:
            if el.tag not in ("TextFrame", "Rectangle") or (el.get("Self") or "").startswith(PFX): continue
            box = item_box(el, pg)
            if not (-1 < (box[0] + box[2]) / 2 < PW): continue
            if el.tag == "TextFrame":
                tplf.setdefault(pno, []).append(dict(sid=el.get("ParentStory"), box=box,
                                                     paras=tpl_story(files[f"Stories/Story_{el.get('ParentStory')}.xml"], styles_root)))
            else:
                link = el.find(".//Link")
                tplf.setdefault("rect", []).append(dict(pno=pno, box=box, uri=link.get("LinkResourceURI") if link is not None else ""))
    geo = dict(PW=PW, PH=PH, M_TOP=M_TOP, M_OUT=M_OUT, M_IN=M_IN, FW=FW, FH=FH, npages=npages, n_spreads=n_spreads, frames=frames)
    return out, T, meta, tplf, geo

# ===================================================================== PDF
def draw_run(c, x, b, r):
    to = c.beginText(x, b); to.setFont(font(r["wg"]), r["size"]); to.setCharSpace(r.get("tr", 0) / 1000 * r["size"])
    to.textOut(r["t"]); c.drawText(to)

def build_pdf(T, meta, tplf, geo, path):
    from urllib.parse import unquote
    PW, PH = geo["PW"], geo["PH"]
    c = canvas.Canvas(path, pagesize=(PW, PH), initialFontName=font("Regular"), initialFontSize=9)
    c.setTitle("Журнал клинико-экспертной комиссии (КЭК)"); c.setAuthor(""); c.setCreator("")
    Y = lambda y: PH - y
    rep = []
    per = meta["body_per_spread"]
    for pno in range(1, geo["npages"] + 1):
        c.setFillColorCMYK(0, 0, 0, 1); c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineCap(0)
        if 2 <= pno < geo["npages"]:
            k = (pno - 2) // 2; left = pno % 2 == 0
            ox = geo["M_OUT"] - (0 if left else PW); oy = geo["M_TOP"]
            rows = list(range(T.hdr)) + list(range(T.hdr + k * per, T.hdr + (k + 1) * per))
            ys = {}; y = 0.0
            for r in rows: ys[r] = y; y += T.rows[r]
            for x1, y1, x2, y2, w in T.strokes(rows):
                xa, xb = ox + x1, ox + x2
                if max(xa, xb) < -w or min(xa, xb) > PW + w: continue
                c.setLineWidth(w); c.line(xa, Y(oy + y1), xb, Y(oy + y2))
            for d in T.cells:
                if d["r"] not in ys or not d["text"]: continue
                cx = ox + (T.xs[d["c"]] + T.xs[d["c"] + d["cs"]]) / 2
                if not (0 <= cx <= PW): continue
                s = STYLES[d["st"]]; dy = ys[d["r"]] - T.ys[d["r"]]
                c.setFont(font(s["wg"]), s["size"])
                for t, xl, b in T.layout(d): c.drawString(ox + xl, Y(oy + b + dy), t)
        for fr in tplf.get(pno, []):
            x1, y1, x2, y2 = fr["box"]; b = y1; first = True; lastb = None; maxw = 0
            for p, lines in compose(fr["paras"], x2 - x1):
                for li_, ln in enumerate(lines):
                    sizes = [r["size"] for r in ln if r["t"]] or [p.get("end_size", p["runs"][-1]["size"] if p["runs"] else p["size0"])]
                    smax = max(sizes)
                    b = (b + ASC * smax) if first else (b + 1.2 * smax); first = False
                    ind = p["fli"] if li_ == 0 else 0.0
                    xpos = ind; segs = []
                    for r in ln:
                        if r.get("tab_to") is not None: xpos = r["tab_to"]; continue
                        segs.append((xpos, r)); xpos += sw(r["t"], r["wg"], r["size"], r["tr"])
                    while segs and segs[-1][1]["t"] == " ": segs.pop()
                    end = segs[-1][0] + sw(segs[-1][1]["t"], segs[-1][1]["wg"], segs[-1][1]["size"], segs[-1][1]["tr"]) if segs else ind
                    maxw = max(maxw, end)
                    shift = {"CenterAlign": ((x2 - x1) + ind) / 2 - (ind + end) / 2, "RightAlign": (x2 - x1) - end}.get(p["al"], 0.0)
                    for xx, r in segs: draw_run(c, x1 + xx + shift, Y(b), r)
                    lastb = b; lastsize = smax
            rep.append(dict(page=pno, story=fr["sid"], last_base=lastb, desc_bottom=lastb + DESC * lastsize, frame_bottom=y2,
                            max_line=maxw, frame_w=x2 - x1))
        for rc in tplf.get("rect", []):
            if rc["pno"] != pno: continue
            x1, y1, x2, y2 = rc["box"]
            c.saveState(); c.setStrokeColorCMYK(0, 0, 0, 0.45); c.setLineWidth(0.75); c.setDash(4, 3)
            c.rect(x1, Y(y2), x2 - x1, y2 - y1); c.setDash()
            c.setFillColorCMYK(0, 0, 0, 0.55)
            nm = unquote(rc["uri"].rsplit("/", 1)[-1]) if rc["uri"] else "PDF"
            for i, t in enumerate(["Место связанного PDF:", nm, "(вставка заказчика, в InDesign – по ссылке)"]):
                c.setFont(font("Italic" if i == 2 else "Regular"), 10)
                c.drawCentredString((x1 + x2) / 2, Y((y1 + y2) / 2 - 12 + i * 13), t)
            c.restoreState()
        c.showPage()
    c.save()
    return rep

if __name__ == "__main__":
    n = 1
    if "--spreads" in sys.argv: n = int(sys.argv[sys.argv.index("--spreads") + 1])
    idml, T, meta, tplf, geo = main(n)
    pdf = idml[:-5] + ".pdf"
    rep = build_pdf(T, meta, tplf, geo, pdf)
    print("IDML:", idml, "| PDF:", pdf, "| страниц", geo["npages"], "| разворотов таблицы", n)
    for r in rep:
        print("  шаблонный фрейм стр.%(page)s %(story)s: посл. базовая %(last_base).1f, низ выносных %(desc_bottom).1f, низ фрейма "
              "%(frame_bottom).1f pt; длиннейшая строка %(max_line).1f / ширина %(frame_w).1f pt" % r)
    h, w = T.check_fit()
    print("  мин. запас по высоте %.2f мм (ячейка %s:%s); мин. зазор текст–линия %.2f мм (ячейка %s:%s «%s»)" %
          (h[0] / MM, h[1], h[2], w[0] / MM, w[1], w[2], w[3]))
    print("  гр.16 нужно %.2f мм, расширена на %.2f мм" % (meta["need16_mm"], meta["widen16_mm"]))
    for x in WARN: print("  !", x)
    json.dump(dict(geo=geo, meta=meta, cols_mm=[c / MM for c in T.cols], rows_mm=[r / MM for r in T.rows], styles=STYLES),
              open(os.path.join(TMP, "model%s.json" % ("" if n == 1 else f"_{n}")), "w"), ensure_ascii=False, indent=1)

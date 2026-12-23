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
TPL = os.path.join(HERE, "in/template.idml")
OUT = os.path.join(HERE, "out"); TMP = os.path.join(HERE, "tools_lay")
NAME = "Zhurnal_ekspluatacii_SPZ"
FD = "/home/claude/kf/fonts"
for _wg in ("Regular", "Bold", "Italic", "BoldItalic"):
    pdfmetrics.registerFont(TTFont("C-" + _wg, f"{FD}/Cambria-{_wg}.ttf"))
def font(wg): return "C-" + wg

MM = 72 / 25.4
LS = "\u2028"
ASC = 1593 / 2048; DESC = 455 / 2048; CAP = 1365 / 2048
IDSTYLE = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}
WG_OF = {v: k for k, v in IDSTYLE.items()}
HJ = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign", "J": "LeftJustified"}
VJ = {"T": "TopAlign", "C": "CenterAlign", "B": "BottomAlign"}
LAYER = "uc5"
SP_STEP = 775.2755905510003          # шаг разворотов шаблона по вертикали (pt)
PFX = "upz"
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
def style(name, size, wg="Regular", al="C", lead=None, li=0.0, fli=0.0):
    v = dict(size=float(size), wg=wg, al=al, lead=float(lead) if lead else round(size * 1.1, 3), li=float(li), fli=float(fli))
    if name in STYLES and STYLES[name] != v: raise ValueError(f"стиль {name}: {STYLES[name]} != {v}")
    STYLES[name] = v; return name

def style_xml(nm):
    s = STYLES[nm]
    return (f'<ParagraphStyle Self="ParagraphStyle/{esc(nm)}" Name="{esc(nm)}" Imported="false" NextStyle="ParagraphStyle/{esc(nm)}" '
            f'KeyboardShortcut="0 0" FontStyle="{IDSTYLE[s["wg"]]}" PointSize="{fnum(s["size"])}" Justification="{HJ[s["al"]]}" '
            f'FillColor="Color/Black" Tracking="0" Capitalization="Normal" Hyphenation="false" AppliedLanguage="$ID/Russian" '
            f'LeftIndent="{fnum(s["li"])}" RightIndent="0" FirstLineIndent="{fnum(s["fli"])}" SpaceBefore="0" SpaceAfter="0" KerningMethod="$ID/Metrics" '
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
            d.setdefault("wgs", [STYLES[d["st"]]["wg"]] * len(d["text"])); d.setdefault("fill", None)
            for r in range(d["r"], d["r"] + d["rs"]):
                for c in range(d["c"], d["c"] + d["cs"]):
                    if own[r][c] is not None: raise ValueError(f"ячейка {c}:{r} занята дважды")
                    own[r][c] = len(out)
            out.append(d)
        for r in range(nr):
            for c in range(nc):
                if own[r][c] is None:
                    own[r][c] = len(out); out.append(dict(c=c, r=r, cs=1, rs=1, text=[], st=None, h="L", v="C", ins=inset, wgs=[], fill=None))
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
        for i, (t, wg) in enumerate(zip(d["text"], d["wgs"])):
            w = sw(t, wg, s["size"])
            xl = {"L": x1, "C": (x1 + x2) / 2 - w / 2, "R": x2 - w}[d["h"]]
            res.append((t, xl, top + cap + i * s["lead"], wg))
        return res

    def check_fit(self):
        """строки помещаются в ячейки: ширина (запас 2 % на расхождение метрик) и высота (с выносными вниз).
        -> (мин. запас по высоте (pt, c, r), мин. зазор текст–линия по ширине с каждой стороны (pt, c, r, строка))"""
        hmin = wmin = None
        for d in self.cells:
            if not d["text"]: continue
            s = STYLES[d["st"]]; x1, y1, x2, y2 = self.box(d)
            for t, wg in zip(d["text"], d["wgs"]):
                w = sw(t, wg, s["size"])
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
        runs = []
        for i, (tx, wg) in enumerate(zip(d["text"], d["wgs"])):
            tx = tx + (LS if i < len(d["text"]) - 1 else "")
            if runs and runs[-1][1] == wg: runs[-1][0] += tx
            else: runs.append([tx, wg])
        fill = f' FillColor="Color/Black" FillTint="{fnum(d["fill"])}"' if d["fill"] else ""
        t += (f'<Cell Self="{tid}i{d["c"]}i{d["r"]}" Name="{d["c"]}:{d["r"]}" RowSpan="{d["rs"]}" ColumnSpan="{d["cs"]}" '
              f'AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" VerticalJustification="{VJ[d["v"]]}" '
              f'FirstBaselineOffset="CapHeight" ClipContentToCell="false" '
              f'TextTopInset="{fnum(ti)}" TextLeftInset="{fnum(li)}" TextBottomInset="{fnum(bi)}" TextRightInset="{fnum(ri)}"{e}{fill}>'
              f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(st)}"{j}>'
              + ("".join(f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"'
                         + ("" if wg == STYLES[st]["wg"] else f' FontStyle="{IDSTYLE[wg]}"')
                         + f'><Content>{esc(tx).replace(LS, "&#x2028;")}</Content></CharacterStyleRange>' for tx, wg in runs)
                 or '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"/>')
              + '</ParagraphStyleRange></Cell>')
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

TITLE = ["журнал", "эксплуатации систем", "противопожарной защиты"]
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

def draw_run(c, x, b, r):
    to = c.beginText(x, b); to.setFont(font(r["wg"]), r["size"]); to.setCharSpace(r.get("tr", 0) / 1000 * r["size"])
    to.textOut(r["t"]); c.drawText(to)


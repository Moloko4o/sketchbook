# -*- coding: utf-8 -*-
"""«Вживление» страниц из spec-файлов в шаблон заказчика (IDML InDesign 18, A5, развороты).

python3 -I inject.py [--test]  ->  out/Bortovoy_zhurnal_A5(.idml|.pdf)

Шаблон src/template.idml берётся целиком: Resources (Styles — плюс наши абзацные стили «БЖ …» на Cambria,
его стили не трогаются; Fonts; Graphic; Preferences), MasterSpreads, Section, Layer, страницы 3 и 7.
  * story u35a («РАЗДЕЛ I…», другой журнал) и её 2 фрейма — удаляются (StoryList, ссылка, файл, фреймы);
  * story u109 (обложка шаблона) — остаётся, ЕЁ текст заменяется на текст обложки из spec_cover (3 абзаца),
    фрейм u106 — на полосу набора, первая базовая FixedHeight; линия «Гос. номер» — графическая линия;
  * фрейм u197 («В журнале прошнуровано…», story u19a) и прямоугольник u18d с размещённым PDF «Реклама для
    журналов.pdf» в шаблоне стоят на левой стр. 6 — переносятся на стр. 7 (тот же разворот, сдвиг на ширину
    страницы, положение на странице то же; поля симметричные). Ссылка на PDF не меняется;
  * стр. 2 «Памятка» — ОДИН текстовый фрейм с абзацами (spec_pamyatka.PARAGRAPHS: отступы, табуляции, отбивки),
    строки — по разбивке ELEMENTS через принудительный перенос U+2028, переносы слов выключены;
  * стр. 4, 5, 6 — каждая строка spec 'para' — текстовый фрейм с одним абзацем, 'rule' — графическая линия.
Координаты: мм страницы -> pt -> координаты разворота через GeometricBounds/ItemTransform страницы шаблона.
"""
import sys, os, re, zipfile, importlib.util, math, json
from xml.sax.saxutils import escape as _esc
from lxml import etree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/home/claude/kf")
import core                                   # шрифты Cambria для reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

MM = 72 / 25.4
TPL = os.path.join(HERE, "src/template_fix.idml")   # копия шаблона: «(нужное подчеркнуть)» на 1 табуляцию левее, чтобы не рвалось
BLOK = os.path.join(HERE, "src/blok.pdf")
OUT = os.path.join(HERE, "out"); TMP = os.path.join(HERE, "tools_lay")
NAME = "Bortovoy_zhurnal_A5"
LAYER = "uc7"
LS = "\u2028"
WEIGHTS = {"regular": "Regular", "normal": "Regular", "r": "Regular", "bold": "Bold", "b": "Bold",
           "italic": "Italic", "i": "Italic", "bolditalic": "BoldItalic", "bi": "BoldItalic", "bold italic": "BoldItalic"}
IDSTYLE = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}
WRU = {"Regular": "обычный", "Bold": "Ж", "Italic": "К", "BoldItalic": "ЖК"}
ALIGN = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign", "J": "LeftJustified"}
ARU = {"L": "влево", "C": "центр", "R": "вправо", "J": "формат"}
ASC = 1593 / 2048          # Cambria: typo ascender (первая базовая шаблонных фреймов, AscentOffset)
DESC = 455 / 2048          # Cambria: descender
FBO = 0.72                 # первая базовая новых фреймов = верх + FBO*кегль (FirstBaselineOffset=FixedHeight)
PW = PH = None
WARN = []
L_M = 36.0                 # поля шаблона, pt (12,7 мм)

def esc(s): return _esc(s, {'"': "&quot;"})
def fnum(v): return f"{v:.5f}".rstrip("0").rstrip(".")
def wgn(v): return WEIGHTS.get(str(v or "Regular").lower().replace("_", " ").replace("-", " "), v or "Regular")
def font(wg): return core.rl("Cambria", wg)
def run_w(r):
    """ширина куска, pt (advance без кернинга + трекинг InDesign на каждый знак)"""
    if r.get("tab"): return 0.0
    return pdfmetrics.stringWidth(r["t"], font(r["wg"]), r["size"]) + r.get("tr", 0) / 1000 * r["size"] * len(r["t"])

# ===================================================================== стили
STYLES = {}   # имя -> dict(size, wg, al, lead, tr)
def style(size, wg, al, lead, tr):
    nm = f"БЖ {fnum(size).replace('.', ',')} {WRU[wg]} {ARU[al]}, интерл. {fnum(lead).replace('.', ',')}"
    if tr: nm += f", трекинг {tr:g}"
    v = dict(size=size, wg=wg, al=al, lead=lead, tr=tr)
    if nm in STYLES and STYLES[nm] != v: raise ValueError(nm)
    STYLES[nm] = v
    return nm

def style_for_lines(lines, size, al, lead):
    cnt, trc = {}, {}
    for l in lines:
        for r in l:
            if r.get("tab"): continue
            cnt[r["wg"]] = cnt.get(r["wg"], 0) + len(r["t"]); trc[r["tr"]] = trc.get(r["tr"], 0) + len(r["t"])
    wg = max(cnt, key=cnt.get) if cnt else "Regular"
    tr = max(trc, key=trc.get) if trc else 0
    return style(size, wg, al, lead, tr)

# ===================================================================== spec -> модель (pt от угла страницы)
def norm_runs(line, e, tr):
    sz = float(e["pt"]); dwg = wgn(e.get("style") or e.get("wg") or "Regular")
    if isinstance(line, (str, dict)) or (isinstance(line, tuple) and len(line) == 2 and isinstance(line[0], str)
                                         and (line[1] is None or isinstance(line[1], (str, dict)))):
        line = [line]
    out = []
    for r in line:
        if isinstance(r, str): d = dict(t=r, wg=dwg)
        elif isinstance(r, dict):
            d = dict(t=r.get("t", r.get("text", "")), wg=wgn(r.get("wg") or r.get("style") or r.get("weight") or dwg))
            if r.get("size") or r.get("pt"): d["size"] = float(r.get("size") or r.get("pt"))
            if r.get("ul") or r.get("underline"): d["ul"] = True
        else:
            d = dict(t=r[0], wg=wgn(r[1]) if isinstance(r[1], str) else dwg)
        d.setdefault("size", sz); d.setdefault("ul", False); d["tr"] = tr
        if d["wg"] not in IDSTYLE: raise ValueError(f"начертание {d['wg']}")
        if d["t"]: out.append(d)
    return out

def spec_lines(e):
    tr = float(e.get("tracking", 0) or 0)
    if e.get("lines") is not None:
        trs = e.get("tracking_by_line") or [tr] * len(e["lines"])
        return [norm_runs(l, e, float(t)) for l, t in zip(e["lines"], trs)]
    return [norm_runs(e["runs"], e, tr)]

def _n(e, *keys):
    for k in keys:
        if e.get(k) is not None: return float(e[k])
    return None

def lw(runs, x0=0.0, tabs=()):
    """конечная x строки (pt от левого края фрейма), начиная с x0; табуляции — к следующей позиции из tabs"""
    x = x0
    for r in runs:
        if r.get("tab"):
            nxt = [t for t in tabs if t > x + 1e-6]
            if not nxt: raise ValueError("нет позиции табуляции")
            x = nxt[0]
        else: x += run_w(r)
    if runs and not runs[-1].get("tab"): x -= runs[-1].get("tr", 0) / 1000 * runs[-1]["size"]
    return x

def para_item(e):
    """строка spec 'para' -> текстовый фрейм с одним абзацем"""
    if (e.get("font") or "Cambria").lower() != "cambria": raise ValueError(f"{e.get('id')}: шрифт {e.get('font')}")
    lines = spec_lines(e); sz = float(e["pt"]); al = e.get("align", "L")
    lead = float(e.get("leading_pt") or round(sz * 1.2, 2))
    st = style_for_lines(lines, sz, al, lead)
    w = max(lw(l) for l in lines)
    smax = max((r["size"] for l in lines for r in l), default=sz)
    s1 = max((r["size"] for r in lines[0]), default=sz)
    b = e["baseline_mm"] * MM
    L, R = L_M, PW - L_M
    slack = max(2.0, 0.03 * w)
    if al == "C":
        cx = e["center_x_mm"] * MM; half = max(min(w / 2 + slack, cx - L, R - cx), w / 2 + 0.3)
        x1, x2 = cx - half, cx + half
    elif al == "R":
        xr = _n(e, "x_right_mm", "right_x_mm", "ink_right_mm", "x2_mm") * MM
        x1, x2 = max(L, xr - w - slack), xr
        if xr - x1 < w + 0.3: x1 = xr - w - 0.3
    elif al == "J":
        x1 = _n(e, "x_mm", "left_mm", "x1_mm") * MM; x2 = x1 + float(e["width_mm"]) * MM
    else:
        x1 = _n(e, "x_mm", "left_mm", "ink_left_mm", "x1_mm") * MM
        x2 = min(R, x1 + w + slack)
        if x2 - x1 < w + 0.3:
            # строка кончается у правого поля: фрейм до поля, выключка вправо (начало строки сдвигается < 0,1 мм)
            if x1 + w > R + 0.3: raise ValueError(f"{e.get('id')}: строка выходит за правое поле на {(x1 + w - R) / MM:.2f} мм")
            WARN.append(f"{e.get('id')}: «{lines[0][0]['t']}» у правого поля — выключка вправо, сдвиг начала {(R - w - x1) / MM:+.2f} мм")
            al = "R"; st = style_for_lines(lines, sz, al, lead); x2 = R; x1 = max(L, R - w - slack)
    top = b - FBO * s1
    last = b + (len(lines) - 1) * lead
    bot = min(PH - L_M, last + 0.45 * smax)
    if bot < last + DESC * smax + 0.3: bot = last + DESC * smax + 0.3
    P = dict(st=st, lead=lead, sb=0.0, li=0.0, fi=0.0, tabs=[], al=al, lines=lines, id=e.get("id"))
    return dict(k="text", box=(x1, top, x2, bot), fbo=FBO * s1, paras=[P], id=e.get("id"))

def spec_items(S, skip=()):
    items = []
    for e in S.ELEMENTS:
        t = e["type"]
        if e.get("id") in skip: continue
        if t in ("rule", "hline"):
            items.append(dict(k="line", p=(e["x1_mm"] * MM, e["y_mm"] * MM, e["x2_mm"] * MM, e["y_mm"] * MM),
                              w=float(e.get("pt", getattr(S, "RULE_PT", 0.5))), id=e.get("id")))
        elif t == "vline":
            items.append(dict(k="line", p=(e["x_mm"] * MM, e["y1_mm"] * MM, e["x_mm"] * MM, e["y2_mm"] * MM),
                              w=float(e.get("pt", 0.5)), id=e.get("id")))
        elif t in ("rect", "box"):
            items.append(dict(k="rect", p=tuple(e[k] * MM for k in ("x1_mm", "y1_mm", "x2_mm", "y2_mm")),
                              w=float(e.get("pt", 0.5)), id=e.get("id")))
        elif t == "para":
            items.append(para_item(e))
        else:
            raise ValueError(f"неизвестный тип элемента spec: {t}")
    return items

# ---- обложка: story u109 шаблона, 3 абзаца + линия
def cover_items(S):
    E = {e["id"]: e for e in S.ELEMENTS}
    paras = [e for e in S.ELEMENTS if e["type"] == "para"]
    rules = [e for e in S.ELEMENTS if e["type"] != "para"]
    L, R = L_M, PW - L_M
    P = []; prev_b = None
    for e in paras:
        lines = spec_lines(e); sz = float(e["pt"]); al = e.get("align", "L"); b = e["baseline_mm"] * MM
        lead = float(e.get("leading_pt") or sz * 1.2) if prev_b is None else (b - prev_b)
        st = style_for_lines(lines, sz, al, float(e.get("leading_pt") or sz * 1.2))
        li = 0.0
        if al == "L": li = e["x_mm"] * MM - L
        elif al == "C": assert abs(e["center_x_mm"] * MM - (L + R) / 2) < 0.2, "обложка: центр строки не по центру полосы"
        P.append(dict(st=st, lead=lead, sb=0.0, li=li, fi=0.0, tabs=[], al=al, lines=lines, id=e["id"], b=b))
        prev_b = b
    s1 = max(r["size"] for r in P[0]["lines"][0])
    top = P[0]["b"] - FBO * s1
    smax = P[-1]["lines"][-1][0]["size"]
    bot = P[-1]["b"] + 0.45 * smax
    items = [dict(k="text", box=(L, top, R, bot), fbo=FBO * s1, paras=P, id="cover", reuse=("u109", "u106"))]
    items += spec_items(type("S", (), dict(ELEMENTS=rules))())
    return items

# ---- памятка: один фрейм, абзацы из PARAGRAPHS, разбивка строк — по ELEMENTS
PAM_ADJ = {"s2": -0.4}      # мм: поправка отбивки (последняя строка иначе впритык к нижнему полю, см. отчёт)
def pamyatka_items(S):
    L, R = L_M, PW - L_M
    byline = {}
    for e in S.ELEMENTS:
        if e["type"] != "para": continue
        byline.setdefault((e["para"], e["line"]), []).append(e)
    P = []
    for p in S.PARAGRAPHS:
        pid = p["id"]; kind = p["kind"]
        ns = sorted(n for (q, n) in byline if q == pid)
        assert ns == list(range(1, len(ns) + 1)), (pid, ns)
        lines, xs_first, al = [], [], p.get("align", "L")
        tabs = set(); size = None; lead = None
        for n in ns:
            els = sorted(byline[(pid, n)], key=lambda e: e.get("x_mm", 0.0))
            runs = []
            for i, e in enumerate(els):
                if i: runs.append(dict(tab=True, t="\t", wg="Regular", size=float(e["pt"]), tr=0, ul=False)); tabs.add(round((e["x_mm"] * MM - L), 4))
                runs += norm_runs(e["runs"], e, float(e.get("tracking", 0) or 0))
            lines.append(runs); xs_first.append(els[0].get("x_mm", 0.0) * MM - L)
            size = float(els[0]["pt"])
        if kind == "title":
            li = fi = 0.0; lead = float(p["leading_pt"])
        elif kind == "num":
            li = p["cont_x_mm"] * MM; fi = p["number_x_mm"] * MM - li
        elif kind == "plain":
            li = p["cont_x_mm"] * MM; fi = p["first_x_mm"] * MM - li
        elif kind == "fixed":
            li = 0.0; fi = p["pieces"][0][0] * MM
        else: raise ValueError(kind)
        if lead is None: lead = float(getattr(S, "LEADING_BODY_PT", 10.0))
        st = style_for_lines(lines, size, "J" if al == "J" else ("C" if al == "C" else "L"), lead)
        sb = (p.get("space_before_mm", 0.0) + PAM_ADJ.get(pid, 0.0)) * MM
        P.append(dict(st=st, lead=lead, sb=sb, li=li, fi=fi, tabs=sorted(tabs), al=al, lines=lines, id=pid,
                      xs_first=xs_first))
    first = byline[(P[0]["id"], 1)][0]
    s1 = float(first["pt"])
    top = L_M; fbo = first["baseline_mm"] * MM - top
    return [dict(k="text", box=(L, top, R, PH - L_M), fbo=fbo, paras=P, id="pamyatka")]

# ===================================================================== раскладка строк модели (общая для PDF и проверок)
def layout(it):
    """-> [(P, i, baseline, x_start, x_end_natural, extra_word_space, runs)] в pt страницы"""
    x1, y1, x2, y2 = it["box"]; out = []; b = None
    for pi, P in enumerate(it["paras"]):
        al = STYLES[P["st"]]["al"]
        for i, runs in enumerate(P["lines"]):
            if b is None: b = y1 + it["fbo"]
            else: b += P["lead"] + (P["sb"] if i == 0 else 0.0)
            ind = P["li"] + (P["fi"] if i == 0 else 0.0)
            end = lw(runs, ind, P["tabs"])
            avail = (x2 - x1)
            shift = 0.0; extra = 0.0
            if al == "C": shift = (ind + avail) / 2 - (ind + end) / 2
            elif al == "R": shift = avail - end
            elif al == "J" and i < len(P["lines"]) - 1:
                n = sum(r["t"].count(" ") for r in runs if not r.get("tab"))
                if n: extra = (avail - end) / n
            out.append(dict(P=P, i=i, b=b, x0=x1 + ind + shift, xend=x1 + end + shift, extra=extra, runs=runs, x1=x1))
    return out

# ===================================================================== шаблон
def xparse(b): return etree.fromstring(b, etree.XMLParser(remove_blank_text=False))
def xdump(root): return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + etree.tostring(root, encoding="UTF-8")
def mat(s): return [float(v) for v in s.split()]
def apply(m, x, y): return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])

class TPage:
    def __init__(self, el, spread_el):
        self.el, self.spread = el, spread_el
        gb = mat(el.get("GeometricBounds")); it = mat(el.get("ItemTransform"))
        self.x0, self.y0 = apply(it, gb[1], gb[0])
        self.w, self.h = gb[3] - gb[1], gb[2] - gb[0]
        self.name = el.get("Name"); self.self = el.get("Self")
    def S(self, x, y): return (self.x0 + x, self.y0 + y)
    def P(self, X, Y): return (X - self.x0, Y - self.y0)

# ===================================================================== XML новых объектов
SEQ = [0]
def nid(p):
    SEQ[0] += 1; return f"ubj{p}{SEQ[0]}"

def path_xml(pts, closed=True):
    s = "".join(f'<PathPointType Anchor="{fnum(x)} {fnum(y)}" LeftDirection="{fnum(x)} {fnum(y)}" RightDirection="{fnum(x)} {fnum(y)}"/>'
                for x, y in pts)
    return (f'<Properties><PathGeometry><GeometryPathType PathOpen="{"false" if closed else "true"}"><PathPointArray>{s}'
            f'</PathPointArray></GeometryPathType></PathGeometry></Properties>')

ZERO = ('<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
        '<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties>')
STORY_HDR = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">')

def csr_xml(lines, st, br):
    s = STYLES[st]; seq = []
    for i, runs in enumerate(lines):
        for j, r in enumerate(runs):
            key = (r["wg"], r["size"], r["ul"], r["tr"]) if not r.get("tab") else (seq[-1][0] if seq else (s["wg"], s["size"], False, s["tr"]))
            t = r["t"] + (LS if j == len(runs) - 1 and i < len(lines) - 1 else "")
            if seq and seq[-1][0] == key: seq[-1][1] += t
            else: seq.append([key, t])
    xml = ""
    for k, ((wg, sz, ul, tr), t) in enumerate(seq):
        a = ""
        if wg != s["wg"]: a += f' FontStyle="{IDSTYLE[wg]}"'
        if abs(sz - s["size"]) > 1e-9: a += f' PointSize="{fnum(sz)}"'
        if ul: a += ' Underline="true"'
        if tr != s["tr"]: a += f' Tracking="{fnum(tr)}"'
        cont = esc(t).replace(LS, "&#x2028;").replace("\t", "&#x9;")
        xml += (f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{a}>'
                f'<Content>{cont}</Content>{"<Br/>" if br and k == len(seq) - 1 else ""}</CharacterStyleRange>')
    return xml

def tablist_xml(tabs):
    if not tabs: return ""
    li = "".join(f'<ListItem type="record"><Alignment type="enumeration">LeftAlign</Alignment><AlignmentCharacter type="string">.</AlignmentCharacter>'
                 f'<Leader type="string"></Leader><Position type="unit">{fnum(t)}</Position></ListItem>' for t in tabs)
    return f'<Properties><TabList type="list">{li}</TabList></Properties>'

def story_inner(it):
    xml = ""
    for k, P in enumerate(it["paras"]):
        s = STYLES[P["st"]]; pa = ""
        if abs(P["lead"] - s["lead"]) > 1e-6: pa += f' Leading="{fnum(P["lead"])}"'
        if P["sb"]: pa += f' SpaceBefore="{fnum(P["sb"])}"'
        if P["li"]: pa += f' LeftIndent="{fnum(P["li"])}"'
        if P["fi"]: pa += f' FirstLineIndent="{fnum(P["fi"])}"'
        xml += (f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(P["st"])}"{pa}>{tablist_xml(P["tabs"])}'
                f'{csr_xml(P["lines"], P["st"], k < len(it["paras"]) - 1)}</ParagraphStyleRange>')
    return xml

def story_file(sid, it):
    return (STORY_HDR + f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" '
            f'StoryTitle="$ID/" AppliedNamedGrid="n">'
            f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" '
            f'StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            f'{story_inner(it)}</Story></idPkg:Story>').encode("utf-8")

def tfp_xml(it):
    return (f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="FixedHeight" MinimumFirstBaselineOffset="{fnum(it["fbo"])}" '
            f'VerticalJustification="TopAlign" AutoSizingType="Off" IgnoreWrap="false">{ZERO}</TextFramePreference>')

def text_xml(it, pg, files, stories):
    sid, fid = nid("S"), nid("T")
    x1, y1, x2, y2 = it["box"]
    files[f"Stories/Story_{sid}.xml"] = story_file(sid, it); stories.append(sid)
    it["sid"], it["fid"] = sid, fid
    return (f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
            f'ItemLayer="{LAYER}" Locked="false" Visible="true" Name="$ID/" ItemTransform="1 0 0 1 0 0" '
            f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
            f'{path_xml([pg.S(x1, y1), pg.S(x1, y2), pg.S(x2, y2), pg.S(x2, y1)])}{tfp_xml(it)}'
            f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
            f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference>'
            f'</TextFrame>')

def line_xml(it, pg):
    x1, y1, x2, y2 = it["p"]
    return (f'<GraphicLine Self="{nid("L")}" ItemLayer="{LAYER}" Locked="false" Visible="true" Name="$ID/" ItemTransform="1 0 0 1 0 0" '
            f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="Color/Black" StrokeWeight="{fnum(it["w"])}" '
            f'StrokeType="StrokeStyle/$ID/Solid" EndCap="ButtEndCap" LeftLineEnd="None" RightLineEnd="None">'
            f'{path_xml([pg.S(x1, y1), pg.S(x2, y2)], closed=False)}</GraphicLine>')

def rect_xml(it, pg):
    x1, y1, x2, y2 = it["p"]
    return (f'<Rectangle Self="{nid("R")}" ItemLayer="{LAYER}" Locked="false" Visible="true" Name="$ID/" ItemTransform="1 0 0 1 0 0" '
            f'ContentType="Unassigned" AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="Color/Black" '
            f'StrokeWeight="{fnum(it["w"])}" StrokeType="StrokeStyle/$ID/Solid">'
            f'{path_xml([pg.S(x1, y1), pg.S(x1, y2), pg.S(x2, y2), pg.S(x2, y1)])}</Rectangle>')

def style_xml(nm):
    s = STYLES[nm]
    return (f'<ParagraphStyle Self="ParagraphStyle/{esc(nm)}" Name="{esc(nm)}" Imported="false" NextStyle="ParagraphStyle/{esc(nm)}" '
            f'KeyboardShortcut="0 0" FontStyle="{IDSTYLE[s["wg"]]}" PointSize="{fnum(s["size"])}" Justification="{ALIGN[s["al"]]}" '
            f'FillColor="Color/Black" Tracking="{fnum(s["tr"])}" Capitalization="Normal" Hyphenation="false" AppliedLanguage="$ID/Russian" '
            f'LeftIndent="0" RightIndent="0" FirstLineIndent="0" SpaceBefore="0" SpaceAfter="0" KerningMethod="$ID/Metrics" '
            f'MinimumWordSpacing="80" DesiredWordSpacing="100" MaximumWordSpacing="400">'
            f'<Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor>'
            f'<AppliedFont type="string">Cambria</AppliedFont><Leading type="unit">{fnum(s["lead"])}</Leading></Properties></ParagraphStyle>')

# ===================================================================== истории шаблона (PDF стр. 3 и 7)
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
            wg = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "Bold Italic": "BoldItalic"}[fs]
            tr = float(csr.get("Tracking") or 0); caps = csr.get("Capitalization") == "AllCaps"
            for ch in csr:
                if ch.tag == "Content":
                    t = ch.text or ""
                    cur["runs"].append(dict(t=t.upper() if caps else t, wg=wg, size=sz, tr=tr, ul=False))
                elif ch.tag == "Br":
                    cur["end_size"] = sz; cur = newp()
    if paras and not paras[-1]["runs"]: paras.pop()   # пустой хвост после последнего Br
    return paras

TOL = 1.0   # pt: строки подчёркиваний шаблона длиннее фрейма на ≤0,74 pt по метрикам reportlab — не переносим (см. отчёт)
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
            w = run_w(tk)
            if cur and tk["t"] != " " and x + w > width + TOL:
                lines.append(cur); cur, x = [], 0.0
            cur.append(dict(tk)); x += w
        lines.append(cur)
        out.append((p, lines))
    return out

# ===================================================================== сборка IDML
def load_spec(path):
    spec = importlib.util.spec_from_file_location(os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def main(test=False):
    global PW, PH
    z = zipfile.ZipFile(TPL); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    assert order[0] == "mimetype"
    styles_root = xparse(files["Resources/Styles.xml"])
    pref = xparse(files["Resources/Preferences.xml"]).find("DocumentPreference")
    PW, PH = float(pref.get("PageWidth")), float(pref.get("PageHeight"))
    dm = files["designmap.xml"].decode("utf-8")
    spread_files = re.findall(r'<idPkg:Spread src="([^"]+)"', dm)
    spreads = {f: xparse(files[f]) for f in spread_files}
    pages = [TPage(pe, spreads[f].find("Spread")) for f in spread_files for pe in spreads[f].find("Spread").findall("Page")]
    assert [p.name for p in pages] == [str(i) for i in range(1, 9)], [p.name for p in pages]
    for p in pages: assert abs(p.w - PW) < 0.01 and abs(p.h - PH) < 0.01

    # ---- удаление story u35a и её фреймов
    nrem = 0
    for sp in spreads.values():
        for tf in list(sp.iter("TextFrame")):
            if tf.get("ParentStory") == "u35a": tf.getparent().remove(tf); nrem += 1
    del files["Stories/Story_u35a.xml"]; order.remove("Stories/Story_u35a.xml")
    dm = dm.replace('\t<idPkg:Story src="Stories/Story_u35a.xml" />\n', "")
    assert "Story_u35a" not in dm and nrem == 2
    # ---- перенос «прошнуровано» + PDF-вставки со стр. 6 на стр. 7
    p6, p7 = pages[5], pages[6]
    assert p6.spread is p7.spread
    dx = p7.x0 - p6.x0; moved = []
    for el in list(p6.spread):
        if el.get("Self") in ("u197", "u18d"):
            m = mat(el.get("ItemTransform")); m[4] += dx; el.set("ItemTransform", " ".join(repr(v) for v in m)); moved.append(el.get("Self"))
    assert sorted(moved) == ["u18d", "u197"], moved

    # ---- spec -> модель
    if test:
        T = load_spec(os.path.join(TMP, "spec_test_page.py"))
        model = {1: spec_items(T), 2: spec_items(T), 4: spec_items(T), 5: spec_items(T), 6: spec_items(T)}
    else:
        model = {1: cover_items(load_spec(os.path.join(HERE, "spec_cover.py"))),
                 2: pamyatka_items(load_spec(os.path.join(HERE, "spec_pamyatka.py"))),
                 4: spec_items(load_spec(os.path.join(HERE, "spec_svedeniya.py"))),
                 5: spec_items(load_spec(os.path.join(HERE, "spec_akt.py"))),
                 6: spec_items(load_spec(os.path.join(HERE, "spec_akt.py")))}
    for k in (3, 7, 8): model.setdefault(k, [])

    new_stories = []
    for pno in range(1, 9):
        pg = pages[pno - 1]; xml = ""
        for it in model[pno]:
            if it["k"] == "text" and it.get("reuse"):
                sid, fid = it["reuse"]
                files[f"Stories/Story_{sid}.xml"] = story_file(sid, it)
                tf = next(el for el in pg.spread.iter("TextFrame") if el.get("Self") == fid)
                tf.set("ItemTransform", "1 0 0 1 0 0")
                x1, y1, x2, y2 = it["box"]
                pp = tf.find("Properties"); tf.replace(pp, etree.fromstring(path_xml([pg.S(x1, y1), pg.S(x1, y2), pg.S(x2, y2), pg.S(x2, y1)])))
                old = tf.find("TextFramePreference"); new = etree.fromstring(tfp_xml(it))
                for a in ("TextColumnFixedWidth",): new.set(a, fnum(x2 - x1))
                tf.replace(old, new)
                it["sid"], it["fid"] = sid, fid
            elif it["k"] == "text": xml += text_xml(it, pg, files, new_stories)
            elif it["k"] == "line": xml += line_xml(it, pg)
            elif it["k"] == "rect": xml += rect_xml(it, pg)
        if xml:
            frag = etree.fromstring(f'<x>{xml}</x>')
            for ch in list(frag): pg.spread.append(ch)
    for f, r in spreads.items(): files[f] = xdump(r)
    order += [f"Stories/Story_{s}.xml" for s in new_stories]

    # ---- designmap
    m = re.search(r'StoryList="([^"]*)"', dm); sl = [s for s in m.group(1).split() if s != "u35a"]
    back = [s for s in sl if s == "uaa"]; sl = [s for s in sl if s != "uaa"] + new_stories + back
    dm = dm[:m.start()] + f'StoryList="{" ".join(sl)}"' + dm[m.end():]
    refs = "".join(f'\t<idPkg:Story src="Stories/Story_{s}.xml" />\n' for s in new_stories)
    k = dm.index("\t<IndexingSortOption"); dm = dm[:k] + refs + dm[k:]
    sec = re.search(r"<Section [^>]*>", dm).group(0)
    assert f'Length="{len(pages)}"' in sec and f'PageStart="{pages[0].self}"' in sec, sec
    assert re.search(r'<Section [^>]*>\s*<Properties>\s*<PageNumberStyle type="enumeration">Arabic</PageNumberStyle>', dm)
    assert dm.splitlines()[1].startswith('<?aid style="50" type="document"')
    files["designmap.xml"] = dm.encode("utf-8")

    # ---- стили
    rg = styles_root.find("RootParagraphStyleGroup")
    have = {el.get("Self") for el in rg.iter("ParagraphStyle")}
    for nm in sorted(STYLES):
        if f"ParagraphStyle/{nm}" not in have: rg.append(etree.fromstring(style_xml(nm)))
    files["Resources/Styles.xml"] = xdump(styles_root)

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, NAME + ("_test" if test else "") + ".idml")
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 23, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)
    print("IDML:", out, "| удалено фреймов u35a:", nrem, "| перенесены на стр. 7:", moved, "| новых историй:", len(new_stories),
          "| новых стилей:", len(STYLES))

    # ---- фреймы шаблона стр. 3 и 7 (для PDF)
    tplf = {}
    for pno in (3, 7):
        pg = pages[pno - 1]
        for el in pg.spread:
            if el.tag not in ("TextFrame", "Rectangle") or (el.get("Self") or "").startswith("ubj"): continue
            m_ = mat(el.get("ItemTransform"))
            pts = [pg.P(*apply(m_, *map(float, pp.get("Anchor").split()))) for pp in el.find("Properties").iter("PathPointType")]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if not (-1 < (min(xs) + max(xs)) / 2 < PW): continue
            box = (min(xs), min(ys), max(xs), max(ys))
            if el.tag == "TextFrame":
                tplf.setdefault(pno, []).append(dict(sid=el.get("ParentStory"), box=box,
                                                     paras=tpl_story(files[f"Stories/Story_{el.get('ParentStory')}.xml"], styles_root)))
            elif pno == 7: tplf["rect7"] = box
    return out, model, tplf

# ===================================================================== PDF
def draw_run(c, x, b, r, extra=0.0):
    t = r["t"]
    to = c.beginText(x, b); to.setFont(font(r["wg"]), r["size"])
    to.setCharSpace(r.get("tr", 0) / 1000 * r["size"]); to.setWordSpace(extra)
    to.textOut(t); c.drawText(to)
    w = run_w(r) + extra * t.count(" ")
    if r.get("ul"):
        c.setLineWidth(0.05 * r["size"]); c.line(x, b - 0.1 * r["size"], x + w, b - 0.1 * r["size"])
    return w

def build_pdf(model, tplf, path):
    c = canvas.Canvas(path, pagesize=(PW, PH), initialFontName=font("Regular"), initialFontSize=9); c.setTitle("Бортовой журнал автомобиля"); c.setAuthor(""); c.setCreator("")
    Y = lambda y: PH - y
    rep = []
    for pno in range(1, 9):
        c.setFillColorCMYK(0, 0, 0, 1); c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineCap(0)
        for it in model[pno]:
            if it["k"] == "line":
                x1, y1, x2, y2 = it["p"]; c.setLineWidth(it["w"]); c.line(x1, Y(y1), x2, Y(y2))
            elif it["k"] == "rect":
                x1, y1, x2, y2 = it["p"]; c.setLineWidth(it["w"]); c.rect(x1, Y(y2), x2 - x1, y2 - y1)
            elif it["k"] == "text":
                for ln in layout(it):
                    x = ln["x0"]
                    for r in ln["runs"]:
                        if r.get("tab"):
                            nxt = [t for t in ln["P"]["tabs"] if t > x - ln["x1"] + 1e-6]; x = ln["x1"] + nxt[0]; continue
                        x += draw_run(c, x, Y(ln["b"]), r, ln["extra"])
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
                        segs.append((xpos, r)); xpos += run_w(r)
                    while segs and segs[-1][1]["t"] == " ": segs.pop()
                    end = segs[-1][0] + run_w(segs[-1][1]) if segs else ind
                    maxw = max(maxw, end)
                    shift = {"CenterAlign": ((x2 - x1) + ind) / 2 - (ind + end) / 2,
                             "RightAlign": (x2 - x1) - end}.get(p["al"], 0.0)
                    for xx, r in segs: draw_run(c, x1 + xx + shift, Y(b), r)
                    lastb = b; lastsize = smax
            rep.append(dict(page=pno, story=fr["sid"], last_base=lastb, desc_bottom=lastb + DESC * lastsize, frame_bottom=y2,
                            max_line=maxw, frame_w=x2 - x1))
        c.showPage()
    c.save()
    return rep

# PDF-вставка: нижний блок стр. 4 blok.pdf вместо «Реклама для журналов.pdf» (вектор, Form XObject с BBox)
BLOK_BOX = (169.0, 632.5, 468.0, 791.0)    # x1, top, x2, bottom, pt исходной страницы (top/bottom — от верха листа)
BLOK_TEXT_LEFT = 172.7                     # левый край текста блока в исходнике
BLOK_SCALE = 9.397591077295685 / 11.1      # кегль «прошнуровано» шаблона / кегль текста блока исходника
def insert_blok(pdf_path, rect, text_left):
    import pikepdf
    src = pikepdf.open(BLOK); dst = pikepdf.open(pdf_path, allow_overwriting_input=True)
    sp = src.pages[3]; H0 = float(sp.mediabox[3])
    fx = pikepdf.Page(sp).as_form_xobject()
    x1, top, x2, bot = BLOK_BOX
    fx.BBox = pikepdf.Array([x1, H0 - bot, x2, H0 - top])
    fx = dst.copy_foreign(fx)
    pg = pikepdf.Page(dst.pages[6])
    name = pg.add_resource(fx, pikepdf.Name.XObject, prefix="Blok")
    s = BLOK_SCALE; rx1, ry1, rx2, ry2 = rect
    tx = text_left - BLOK_TEXT_LEFT * s
    ty = (PH - ry2) - (H0 - bot) * s
    placed = (x1 * s + tx, PH - ((H0 - top) * s + ty), x2 * s + tx, PH - ((H0 - bot) * s + ty))
    assert placed[0] >= rx1 - 0.01 and placed[2] <= rx2 + 0.01 and placed[1] >= ry1 - 0.01 and placed[3] <= ry2 + 0.01, (placed, rect)
    pg.contents_add(pikepdf.Stream(dst, f"q {s:.6f} 0 0 {s:.6f} {tx:.4f} {ty:.4f} cm {name} Do Q\n".encode()), prepend=False)
    dst.save(pdf_path)
    return placed, s

if __name__ == "__main__":
    test = "--test" in sys.argv
    idml, model, tplf = main(test)
    pdf = idml[:-5] + ".pdf"
    rep = build_pdf(model, tplf, pdf)
    for r in rep:
        print("шаблонный фрейм стр.%(page)s %(story)s: посл. базовая %(last_base).1f, низ выносных %(desc_bottom).1f, низ фрейма "
              "%(frame_bottom).1f pt; самая длинная строка %(max_line).2f при ширине %(frame_w).2f pt" % r)
    for w in WARN: print("  !", w)
    tl = min(fr["box"][0] for fr in tplf[7])
    placed, s = insert_blok(pdf, tplf["rect7"], tl)
    print("блок blok.pdf стр.4 -> стр.7: масштаб %.3f, рамка %s pt, прямоугольник шаблона %s pt" %
          (s, tuple(round(v, 1) for v in placed), tuple(round(v, 1) for v in tplf["rect7"])))
    json.dump(dict(model=model, styles=STYLES, tpl={str(k): v for k, v in tplf.items() if k != "rect7"}, rect7=tplf.get("rect7"),
                   PW=PW, PH=PH, placed=placed),
              open(os.path.join(TMP, "model%s.json" % ("_test" if test else "")), "w", encoding="utf-8"), ensure_ascii=False, default=str)

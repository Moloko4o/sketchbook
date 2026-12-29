# -*- coding: utf-8 -*-
"""Движок «одной истории»: абзацы + таблицы + встроенные векторные рисунки в ОДНОЙ цепочке связанных фреймов.
Одна разметка -> IDML (на базе родного файла InDesign 18.4) и контрольный PDF (reportlab). Размеры — pt."""
import os, re, zipfile, base64
from lxml import etree
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pyphen

HERE = os.path.dirname(os.path.abspath(__file__))
MM = 72 / 25.4
LS = "\u2028"
FD = "/home/claude/kf/fonts"
WGS = ("Regular", "Bold", "Italic", "BoldItalic")
IDSTYLE = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}
for w in WGS: pdfmetrics.registerFont(TTFont("Cambria-" + w, f"{FD}/Cambria-{w}.ttf"))
DESC = 0.2222; CAP = 0.6665
SUP_SIZE, SUP_POS, SUB_POS = 0.583, 0.333, 0.333     # умолчания InDesign (Advanced Type)
HYPH = pyphen.Pyphen(lang="ru_RU", left=2, right=2)
SAFE = 1.025                                          # запас ширины строк на расхождение метрик

def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
def f4(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s

# ------------------------------------------------------------------ стили абзацев
STYLES = {}
def style(name, size, wg="Regular", al="L", lead=None, li=0.0, fli=0.0, sb=0.0, hyph=False, keep=False):
    STYLES[name] = dict(size=float(size), wg=wg, al=al, lead=float(lead or round(size * 1.172, 2)), li=float(li),
                        fli=float(fli), sb=float(sb), hyph=hyph, keep=keep)
    return name
HJ = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign", "J": "LeftJustified"}
VJ = {"T": "TopAlign", "C": "CenterAlign", "B": "BottomAlign"}

# ------------------------------------------------------------------ прогоны
def R(t, wg="Regular", pos=None, tr=0.0):
    """прогон: текст, начертание, pos=None|'sup'|'sub', tr — трекинг (1/1000 кегля)"""
    return dict(t=t, wg=wg, pos=pos, tr=float(tr))
def rsize(r, size): return size * (SUP_SIZE if r["pos"] else 1.0)
SHY = "\u00ad"
def rw(r, size):
    t = r["t"].replace(SHY, "")
    return (pdfmetrics.stringWidth(t, "Cambria-" + r["wg"], rsize(r, size)) + len(t) * r["tr"] / 1000 * size)
def runs_w(runs, size): return sum(rw(r, size) for r in runs)
def same(a, b): return all(a[k] == b[k] for k in ("wg", "pos", "tr"))
def merge(runs):
    m = []
    for t in runs:
        if not t["t"]: continue
        if m and same(m[-1], t): m[-1] = dict(m[-1], t=m[-1]["t"] + t["t"])
        else: m.append(dict(t))
    return m

def wrap(runs, width, size, first_indent=0.0, hyph=False):
    """жадная разбивка по пробелам (однострочный компоновщик InDesign, без сжатия пробелов);
    hyph=True — перенос слова по слогам, если оно не входит (как InDesign с зоной переноса 0)"""
    words = [[]]                    # слово = список кусков-прогонов без пробелов
    for r in runs:
        for part in re.split(r"( +)", r["t"]):
            if part.startswith(" "):
                if len(part) > 1:                   # лишние пробелы (как набрано в Word) — хвостом к слову
                    if words[-1]: words[-1].append(dict(r, t=part[1:]))
                    else: words[-1].append(dict(r, t=part[1:]))
                words.append([])
            elif part: words[-1].append(dict(r, t=part))
    words = [w for w in words if w]
    lines = [[]]; x = first_indent; spw = rw(dict(runs[0], t=" ", pos=None, tr=0), size) if runs else 0
    def fits(x_, w_): return (x_ + w_) * SAFE <= width
    i = 0
    while i < len(words):
        w = words[i]; ww = runs_w(w, size)
        gap = spw if lines[-1] else 0.0
        if fits(x + gap, ww) or (not lines[-1] and SHY not in "".join(r_["t"] for r_ in w)):
            if lines[-1]: lines[-1].append(R(" ", lines[-1][-1]["wg"]))
            lines[-1] += w; x += gap + ww; i += 1; continue
        # не входит: перенос
        done = False
        if len(w) == 1 and SHY in w[0]["t"]:           # мягкий перенос (как InDesign: только где он стоит)
            txt = w[0]["t"]
            pos = [m_.start() for m_ in re.finditer(SHY, txt)]
            for p in sorted(pos, reverse=True):
                head = dict(w[0], t=txt[:p].replace(SHY, "") + "-"); tail = dict(w[0], t=txt[p + 1:])
                if fits(x + gap, rw(head, size)):
                    if lines[-1]: lines[-1].append(R(" ", head["wg"]))
                    lines[-1].append(head); lines.append([]); x = 0.0
                    words[i] = [tail]; done = True; break
        if done: continue
        if not lines[-1]:            # слово длиннее строки — оставляем как есть (InDesign тоже)
            lines[-1] += w; x += ww; i += 1; continue
        lines.append([]); x = 0.0
    return [merge(ln) for ln in lines]

# ------------------------------------------------------------------ элементы истории
class Para:
    """абзац; obj=dict(pdf=путь, w, h) — абзац со встроенным рисунком (интерлиньяж = высоте рисунка)"""
    def __init__(self, st, runs=None, tabs=None, obj=None, **kw):
        self.st = st; self.runs = merge(runs or []); self.tabs = tabs or []; self.obj = obj; self.kw = kw
    def s(self, k): return self.kw.get(k, STYLES[self.st][k])

class Cell:
    def __init__(self, c, r, cs=1, rs=1, paras=None, st=None, al="L", va="C", edges=None):
        self.c, self.r, self.cs, self.rs = c, r, cs, rs
        self.paras = paras or []      # абзацы ячейки: [run...] или dict(obj=…) (встроенный рисунок)
        self.st, self.al, self.va = st, al, va
        self.edges = edges or {}      # t/l/b/r -> pt

class Table:
    def __init__(self, cols, cells, row_min=None, ins=(1.0, 2.8, 1.0, 2.8)):
        self.cols = [float(c) for c in cols]; self.cells = cells; self.ins = ins
        self.nr = max(c.r + c.rs for c in cells); self.nc = len(cols)
        self.row_min = row_min or {}
        # шапка (строки до первой пустой) держится со следующей строкой — не остаётся одна внизу полосы
        self.keep = 0
        for r in range(self.nr):
            if any(any(p for p in d.paras) for d in cells if d.r == r): self.keep = r + 1
            else: break
        self.keep = min(self.keep, self.nr - 1)
        self.xs = [0.0]
        for w in self.cols: self.xs.append(self.xs[-1] + w)
        self.own = {}
        for d in cells:
            for r in range(d.r, d.r + d.rs):
                for c in range(d.c, d.c + d.cs):
                    assert (r, c) not in self.own, ("перекрытие ячеек", r, c)
                    self.own[(r, c)] = d
        for r in range(self.nr):
            for c in range(self.nc): assert (r, c) in self.own, ("дыра в сетке", r, c)
    def cell_lines(self, d):
        s = STYLES[d.st]; w = self.xs[d.c + d.cs] - self.xs[d.c] - self.ins[1] - self.ins[3]
        out = []
        for pi, p in enumerate(d.paras):
            if isinstance(p, dict):
                out.append(("obj", p, pi)); continue
            for ln in (wrap(p, w, s["size"], hyph=s["hyph"]) if p else [[]]): out.append(("ln", ln, pi))
        return out
    def content_h(self, d):
        s = STYLES[d.st]; h = 0.0; first = True
        for kind, v, pi in self.cell_lines(d):
            if kind == "obj": h += v["h"]; first = False; continue
            h += (CAP * s["size"]) if first else s["lead"]; first = False
        return h + DESC * s["size"]
    def layout_rows(self):
        rows = [float(self.row_min.get(r, 0.0)) for r in range(self.nr)]
        for d in sorted(self.cells, key=lambda d: d.rs):
            need = self.content_h(d) + self.ins[0] + self.ins[2] + 1.0
            have = sum(rows[d.r:d.r + d.rs])
            if need > have: rows[d.r + d.rs - 1] += need - have
        self.rows = rows
        return rows
    def hw(self, i, c):
        a = self.own.get((i - 1, c)); b = self.own.get((i, c))
        if a is b: return None
        v = ([a.edges.get("b", 0.0)] if a else []) + ([b.edges.get("t", 0.0)] if b else [])
        return max(v) if v else 0.0
    def vw(self, j, r):
        a = self.own.get((r, j - 1)); b = self.own.get((r, j))
        if a is b: return None
        return max(([a.edges.get("r", 0.0)] if a else []) + ([b.edges.get("l", 0.0)] if b else []))

# ------------------------------------------------------------------ вёрстка по страницам (как поток InDesign)
class Layout:
    def __init__(self, items, PW, PH, M):
        self.items = items; self.PW, self.PH, self.M = PW, PH, M
        self.FW = PW - M["l"] - M["r"]; self.FH = PH - M["t"] - M["b"]
        self.pages = [[]]; self.y = 0.0; self.fresh = True
        for k, it in enumerate(items):
            if isinstance(it, Para) and it.s("keep") and not self.fresh:
                need = 0.0; j = k
                while j < len(items) and isinstance(items[j], Para) and items[j].s("keep"):
                    need += self.para_h(items[j]); j += 1
                if j < len(items): need += self.first_unit(items[j])
                if self.y + need > self.FH + 0.01: self.newpage()
            self.place(it)
    def first_unit(self, it):
        if isinstance(it, Para): return it.s("sb") + (it.obj["h"] if it.obj else it.s("lead"))
        it.layout_rows(); return sum(it.rows[:it.keep + 1])
    def newpage(self):
        self.pages.append([]); self.y = 0.0; self.fresh = True
    def para_lines(self, it):
        s = STYLES[it.st]
        if it.obj: return [None]
        if it.tabs or not it.runs: return [it.runs]
        return wrap(it.runs, self.FW - it.s("li"), s["size"], first_indent=it.s("fli"), hyph=s["hyph"])
    def para_h(self, it):
        lead = it.obj["h"] if it.obj else it.s("lead")
        return it.s("sb") + lead * len(self.para_lines(it))
    def place(self, it, idx=None):
        if isinstance(it, Para):
            if it.kw.get("pbb") and not self.fresh: self.newpage()
            lines = self.para_lines(it); lead = it.obj["h"] if it.obj else it.s("lead")
            sb = it.s("sb")
            for i, ln in enumerate(lines):
                if self.y + sb + lead > self.FH + 0.01: self.newpage()
                self.y += sb + lead; sb = 0.0
                self.pages[-1].append(("line", it, i, ln, self.y, len(lines)))
                self.fresh = False
        else:
            T = it; T.layout_rows(); self.y += getattr(T, "sb", 0.0); r = 0; start = 0; ytop = self.y
            while r < T.nr:
                g = r + 1 if r >= T.keep else T.keep + 1
                for d in T.cells:
                    if d.r <= r < d.r + d.rs: g = max(g, d.r + d.rs)
                gh = sum(T.rows[r:g])
                if self.y + gh > self.FH + 0.01 and r > start:
                    self.pages[-1].append(("table", T, start, r, ytop)); self.newpage(); start = r; ytop = 0.0
                self.y += gh; r = g
            self.pages[-1].append(("table", T, start, T.nr, ytop)); self.fresh = False

# ------------------------------------------------------------------ PDF
def draw_runs(c, x, base, runs, size):
    for r in runs:
        s = rsize(r, size); dy = {"sup": SUP_POS * size, "sub": -SUB_POS * size}.get(r["pos"], 0.0)
        t = c.beginText(); t.setFont("Cambria-" + r["wg"], s); t.setTextOrigin(x, base + dy)
        t.setCharSpace(r["tr"] / 1000 * size)          # Tc сохраняется между BT/ET — задаём всегда
        t.textOut(r["t"].replace(SHY, "")); c.drawText(t)
        x += rw(r, size)
    return x

_FORMS = {}
def draw_obj(c, o, x, y_bottom):
    from pdfrw import PdfReader
    from pdfrw.buildxobj import pagexobj
    from pdfrw.toreportlab import makerl
    if o["pdf"] not in _FORMS: _FORMS[o["pdf"]] = pagexobj(PdfReader(o["pdf"]).pages[0])
    xo = _FORMS[o["pdf"]]
    bx = [float(v) for v in xo.BBox]
    c.saveState(); c.translate(x, y_bottom)
    c.scale(o["w"] / (bx[2] - bx[0]), o["h"] / (bx[3] - bx[1])); c.translate(-bx[0], -bx[1])
    c.doForm(makerl(c, xo)); c.restoreState()

def tab_segments(it, ln, size, x0):
    chunks = [[]]
    for r in ln:
        for k, p in enumerate(r["t"].split("\t")):
            if k: chunks.append([])
            if p: chunks[-1].append(dict(r, t=p))
    segs = [(x0, chunks[0])]; x = x0 + runs_w(chunks[0], size); leaders = []
    for k, ch in enumerate(chunks[1:]):
        pos, al, lead = it.tabs[k]
        w = runs_w(ch, size); nx = {"L": pos, "C": pos - w / 2, "R": pos - w}[al]
        if lead: leaders.append((x, nx, lead))
        segs.append((nx, ch)); x = nx + w
    return segs, leaders

def build_pdf(L, path, title=""):
    c = canvas.Canvas(path, pagesize=(L.PW, L.PH), initialFontName="Cambria-Regular", initialFontSize=10)
    c.setTitle(title); c.setAuthor(""); c.setCreator("")
    Y = lambda y: L.PH - y
    X0, Y0 = L.M["l"], L.M["t"]
    for pg in L.pages:
        c.setFillColorCMYK(0, 0, 0, 1); c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineCap(2)
        for e in pg:
            if e[0] == "line":
                _, it, i, ln, y, n = e
                size = STYLES[it.st]["size"]; al = it.s("al")
                x0 = it.s("li") + (it.s("fli") if i == 0 else 0.0); avail = L.FW - x0
                if it.obj:
                    o = it.obj; xl = {"L": x0, "C": x0 + (avail - o["w"]) / 2, "R": L.FW - o["w"]}[al]
                    draw_obj(c, o, X0 + xl, Y(Y0 + y)); continue
                if it.tabs:
                    segs, leaders = tab_segments(it, ln, size, x0)
                    for xa, xb, lead in leaders:
                        uw = pdfmetrics.stringWidth(lead, "Cambria-Regular", size); k = int((xb - xa) / uw)
                        if k > 0: draw_runs(c, X0 + xb - k * uw, Y(Y0 + y), [R(lead * k)], size)
                    for x, runs in segs: draw_runs(c, X0 + x, Y(Y0 + y), runs, size)
                    continue
                w = runs_w(ln, size)
                if al == "J" and i < n - 1:
                    nsp = sum(r["t"].count(" ") for r in ln); add = (avail - w) / nsp if nsp else 0.0
                    x = X0 + x0
                    for r in ln:
                        for k, part in enumerate(r["t"].split(" ")):
                            if k: x += rw(dict(r, t=" "), size) + add
                            if part: x = draw_runs(c, x, Y(Y0 + y), [dict(r, t=part)], size)
                    continue
                xl = {"L": x0, "J": x0, "C": x0 + (avail - w) / 2, "R": L.FW - w}[al]
                draw_runs(c, X0 + xl, Y(Y0 + y), ln, size)
            else:
                _, T, r0, r1, ytop = e
                ox, oy = X0, Y0 + ytop
                ys = {r0: 0.0}
                for r in range(r0, r1): ys[r + 1] = ys[r] + T.rows[r]
                for i in range(r0, r1 + 1):
                    for cc in range(T.nc):
                        if i == r0 and r0 > 0:
                            d = T.own[(i, cc)]; w = d.edges.get("t", 0.0) if d.r == i else T.hw(i, cc) or 0.0
                            if d.r < i: w = max(d.edges.get("t", 0.0), 0.0)   # разрыв объединения: InDesign рисует верх
                        elif i == r1 and r1 < T.nr:
                            d = T.own[(i - 1, cc)]; w = d.edges.get("b", 0.0)
                        else: w = T.hw(i, cc)
                        if w: c.setLineWidth(w); c.line(ox + T.xs[cc], Y(oy + ys[i]), ox + T.xs[cc + 1], Y(oy + ys[i]))
                for j in range(T.nc + 1):
                    for r in range(r0, r1):
                        w = T.vw(j, r)
                        if w: c.setLineWidth(w); c.line(ox + T.xs[j], Y(oy + ys[r]), ox + T.xs[j], Y(oy + ys[r + 1]))
                for d in T.cells:
                    if not (r0 <= d.r < r1): continue
                    s = STYLES[d.st]; size = s["size"]
                    x1 = ox + T.xs[d.c] + T.ins[1]; x2 = ox + T.xs[d.c + d.cs] - T.ins[3]
                    top = oy + ys[d.r]; bot = oy + ys[min(d.r + d.rs, r1)]
                    avail = (bot - top) - T.ins[0] - T.ins[2]; content = T.content_h(d)
                    b = top + T.ins[0] + {"T": 0.0, "C": (avail - content) / 2, "B": avail - content}[d.va]
                    first = True
                    for kind, v, pi in T.cell_lines(d):
                        if kind == "obj":
                            b += v["h"]; first = False
                            draw_obj(c, v, (x1 + x2) / 2 - v["w"] / 2, Y(b)); continue
                        b += (CAP * size) if first else s["lead"]; first = False
                        w = runs_w(v, size)
                        xl = {"L": x1, "C": (x1 + x2) / 2 - w / 2, "R": x2 - w}[d.al]
                        draw_runs(c, xl, Y(b), v, size)
        c.showPage()
    c.save()

# ------------------------------------------------------------------ IDML
def csr(runs, st, extra_end=""):
    """прогоны -> CharacterStyleRange'ы (переопределения начертания/положения/трекинга)"""
    s = STYLES[st]; out = ""
    runs = merge(runs)
    for k, r in enumerate(runs):
        a = ""
        if r["wg"] != s["wg"]: a += f' FontStyle="{IDSTYLE[r["wg"]]}"'
        if r["pos"]: a += f' Position="{"Superscript" if r["pos"] == "sup" else "Subscript"}"'
        if r["tr"]: a += f' Tracking="{f4(r["tr"])}"'
        body = esc(r["t"]).replace("\t", "&#x9;")
        out += f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{a}><Content>{body}</Content>' \
               + (extra_end if k == len(runs) - 1 else "") + '</CharacterStyleRange>'
    if not runs:
        out = f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{extra_end}</CharacterStyleRange>'
    return out

def tablist(tabs):
    if not tabs: return ""
    AL = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign"}
    items = "".join(f'<ListItem type="record"><Alignment type="enumeration">{AL[al]}</Alignment>'
                    f'<AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string">{esc(lead or "")}</Leader>'
                    f'<Position type="unit">{f4(pos)}</Position></ListItem>' for pos, al, lead in tabs)
    return f'<Properties><TabList type="list">{items}</TabList></Properties>'

def xmlb(root):
    """сериализация как у InDesign: объявление XML в двойных кавычках (одинарные роняли InDesign 18.4)"""
    return b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + etree.tostring(root, encoding="UTF-8")

class Ids:
    def __init__(self, pfx): self.pfx = pfx; self.n = 0
    def __call__(self, kind=""): self.n += 1; return f"{self.pfx}{kind}{self.n}"

def obj_xml(o, ids):
    """встроенный (inline) прямоугольник с внедрённым векторным PDF — как экспортирует InDesign"""
    w, h = o["w"], o["h"]
    data = base64.b64encode(open(o["pdf"], "rb").read()).decode()
    data = "\n".join(data[i:i + 76] for i in range(0, len(data), 76))
    from pdfrw import PdfReader
    mb = [float(v) for v in PdfReader(o["pdf"]).pages[0].MediaBox]
    pw, ph = mb[2] - mb[0], mb[3] - mb[1]
    sx, sy = w / pw, h / ph
    rid, pid, lid = ids("R"), ids("P"), ids("L")
    hw, hh = w / 2, h / 2
    pts = [(-hw, -hh), (-hw, hh), (hw, hh), (hw, -hh)]
    pp = "".join(f'<PathPointType Anchor="{f4(x)} {f4(y)}" LeftDirection="{f4(x)} {f4(y)}" RightDirection="{f4(x)} {f4(y)}"/>' for x, y in pts)
    name = os.path.basename(o["pdf"])
    return (f'<Rectangle Self="{rid}" ContentType="GraphicType" StoryTitle="$ID/" AppliedObjectStyle="ObjectStyle/$ID/[None]" '
            f'Visible="true" Name="{esc(name)}" Locked="false" ItemTransform="1 0 0 1 {f4(hw)} {f4(-hh)}">'
            f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray>'
            f'</GeometryPathType></PathGeometry></Properties>'
            f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
            f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference>'
            f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            f'<PDF Self="{pid}" GrayVectorPolicy="IgnoreAll" RGBVectorPolicy="HonorAllProfiles" CMYKVectorPolicy="IgnoreAll" '
            f'LocalDisplaySetting="Default" ImageTypeName="$ID/Adobe Portable Document Format (PDF)" '
            f'AppliedObjectStyle="ObjectStyle/$ID/[None]" ItemTransform="{f4(sx)} 0 0 {f4(sy)} {f4(-hw)} {f4(-hh)}" Visible="true" Name="$ID/">'
            f'<Properties><Contents><![CDATA[{data}]]></Contents>'
            f'<GraphicBounds Left="0" Top="0" Right="{f4(pw)}" Bottom="{f4(ph)}"/></Properties>'
            f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
            f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference>'
            f'<PDFAttribute PageNumber="1" PDFCrop="CropMedia" TransparentBackground="true"/>'
            f'<Link Self="{lid}" AssetURL="$ID/" AssetID="$ID/" LinkResourceURI="file:{esc(name)}" '
            f'LinkResourceFormat="$ID/Adobe Portable Document Format (PDF)" StoredState="Embedded" LinkClassID="35906" LinkClientID="257" '
            f'LinkResourceModified="false" LinkObjectModified="false" ShowInUI="true" CanEmbed="true" CanUnembed="true" CanPackage="true" '
            f'ImportPolicy="NoAutoImport" ExportPolicy="NoAutoExport" LinkImportStamp="file 0 0" LinkResourceSize="0~0"/>'
            f'<ClippingPathSettings ClippingType="None" InvertPath="false" IncludeInsideEdges="false" RestrictToFrame="false" '
            f'UseHighResolutionImage="true" Threshold="25" Tolerance="2" InsetFrame="0" AppliedPathName="$ID/" Index="-1"/>'
            f'</PDF></Rectangle>')

def table_xml(T, tid, ids):
    nc, nr = T.nc, T.nr; SOL = "StrokeStyle/$ID/Solid"
    ti, li, bi, ri = T.ins
    x = (f'<Table Self="{tid}" HeaderRowCount="0" FooterRowCount="0" BodyRowCount="{nr}" ColumnCount="{nc}" '
         f'AppliedTableStyle="TableStyle/$ID/[Basic Table]" TableDirection="LeftToRightDirection" SpaceBefore="{f4(getattr(T, "sb", 0.0))}" SpaceAfter="0">')
    for r, h in enumerate(T.rows):
        kn = ' KeepWithNextRow="true"' if r < T.keep else ""
        x += f'<Row Self="{tid}Row{r}" Name="{r}" SingleRowHeight="{f4(h)}" MinimumHeight="{f4(h)}" AutoGrow="true"{kn}/>'
    for c, w in enumerate(T.cols):
        x += f'<Column Self="{tid}Column{c}" Name="{c}" SingleColumnWidth="{f4(w)}"/>'
    for d in sorted(T.cells, key=lambda d: (d.r, d.c)):
        e = ""
        for nm, key in (("Top", "t"), ("Left", "l"), ("Bottom", "b"), ("Right", "r")):
            w = d.edges.get(key, 0.0)
            e += (f' {nm}EdgeStrokeWeight="{f4(w)}" {nm}EdgeStrokeColor="{"Color/Black" if w else "Swatch/None"}" '
                  f'{nm}EdgeStrokeType="{SOL}" {nm}EdgeStrokeTint="100"')
        s = STYLES[d.st]
        pa = "" if HJ[d.al] == HJ[s["al"]] else f' Justification="{HJ[d.al]}"'
        body = ""
        for pi, p in enumerate(d.paras):
            br = "<Br/>" if pi < len(d.paras) - 1 else ""
            if isinstance(p, dict):
                body += (f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(d.st)}" Justification="CenterAlign">'
                         f'<Properties><Leading type="unit">{f4(p["h"])}</Leading></Properties>'
                         f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                         f'{obj_xml(p, ids)}{br}</CharacterStyleRange></ParagraphStyleRange>')
            else:
                body += f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(d.st)}"{pa}>{csr(p, d.st, br)}</ParagraphStyleRange>'
        if not d.paras:
            body = f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(d.st)}"{pa}>{csr([], d.st)}</ParagraphStyleRange>'
        x += (f'<Cell Self="{tid}i{d.c}i{d.r}" Name="{d.c}:{d.r}" RowSpan="{d.rs}" ColumnSpan="{d.cs}" CellType="TextTypeCell" '
              f'AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" VerticalJustification="{VJ[d.va]}" '
              f'FirstBaselineOffset="CapHeight" ClipContentToTextCell="false" '
              f'TextTopInset="{f4(ti)}" TextLeftInset="{f4(li)}" TextBottomInset="{f4(bi)}" TextRightInset="{f4(ri)}"{e}>{body}</Cell>')
    return x + "</Table>"

def story_xml(sid, items, ids):
    body = ""
    for k, it in enumerate(items):
        last = k == len(items) - 1
        br = "" if last else "<Br/>"
        if isinstance(it, Para):
            s = STYLES[it.st]; a = ""
            for key, attr in (("al", "Justification"), ("li", "LeftIndent"), ("fli", "FirstLineIndent"), ("sb", "SpaceBefore")):
                if key in it.kw and it.kw[key] != s[key]:
                    a += f' {attr}="{HJ[it.kw[key]] if key == "al" else f4(it.kw[key])}"'
            if it.kw.get("keep"): a += ' KeepWithNext="1"'
            if it.kw.get("pbb"): a += ' StartParagraph="NextPage"'
            props = tablist(it.tabs)
            if it.obj:
                props = f'<Properties><Leading type="unit">{f4(it.obj["h"])}</Leading></Properties>'
                body += (f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(it.st)}"{a}>{props}'
                         f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                         f'{obj_xml(it.obj, ids)}{br}</CharacterStyleRange></ParagraphStyleRange>')
            else:
                body += f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(it.st)}"{a}>{props}{csr(it.runs, it.st, br)}</ParagraphStyleRange>'
        else:
            tid = ids("T")
            body += (f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(TABLE_PARA)}">'
                     f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                     f'{table_xml(it, tid, ids)}{br}</CharacterStyleRange></ParagraphStyleRange>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'
            f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
            '<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" '
            'StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            '<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            + body + '</Story></idPkg:Story>')

TABLE_PARA = None

def style_xml(name):
    s = STYLES[name]
    return (f'<ParagraphStyle Self="ParagraphStyle/{esc(name)}" Name="{esc(name)}" Imported="false" '
            f'NextStyle="ParagraphStyle/{esc(name)}" KeyboardShortcut="0 0" FontStyle="{IDSTYLE[s["wg"]]}" PointSize="{f4(s["size"])}" '
            f'Justification="{HJ[s["al"]]}" LeftIndent="{f4(s["li"])}" FirstLineIndent="{f4(s["fli"])}" RightIndent="0" '
            f'SpaceBefore="{f4(s["sb"])}" SpaceAfter="0" FillColor="Color/Black" Tracking="0" HorizontalScale="100" '
            f'Hyphenation="{"true" if s["hyph"] else "false"}" HyphenateWordsLongerThan="5" HyphenateAfterFirst="2" '
            f'HyphenateBeforeLast="2" HyphenateLadderLimit="0" HyphenationZone="0" HyphenateCapitalizedWords="true" '
            f'HyphenateLastWord="true" '
            f'MinimumWordSpacing="100" DesiredWordSpacing="100" MaximumWordSpacing="200" MinimumLetterSpacing="0" '
            f'DesiredLetterSpacing="0" MaximumLetterSpacing="0" MinimumGlyphScaling="100" DesiredGlyphScaling="100" MaximumGlyphScaling="100" '
            f'Composer="HL Single" KeepLinesTogether="false" KeepWithNext="{1 if s["keep"] else 0}" AppliedLanguage="$ID/Russian" '
            f'StartParagraph="Anywhere">'
            f'<Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor>'
            f'<AppliedFont type="string">Cambria</AppliedFont><Leading type="unit">{f4(s["lead"])}</Leading></Properties></ParagraphStyle>')

def build_idml(items, L, tpl, out, pfx="uak"):
    """на базе родного IDML InDesign 18.4: свои страницы A4, одна история, фреймы — цепочкой по всем страницам"""
    z = zipfile.ZipFile(tpl); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    assert order[0] == "mimetype"
    PW, PH, M = L.PW, L.PH, L.M
    npages = len(L.pages)
    if npages % 4: npages += 4 - npages % 4          # кратно 4 (пустые страницы в конце — фреймы цепочки тоже есть)
    dm = files["designmap.xml"].decode("utf-8")
    old_sp = re.findall(r'<idPkg:Spread src="([^"]+)" />\n?', dm)
    old_ms = re.findall(r'<idPkg:MasterSpread src="([^"]+)" />', dm)
    old_st = re.findall(r'<idPkg:Story src="([^"]+)" />', dm)
    # --- мастер A: одна страница A4 книжная
    ms_keep = "MasterSpreads/MasterSpread_ucf.xml"; assert ms_keep in old_ms
    msx = etree.fromstring(files[ms_keep]); mse = msx.find("MasterSpread")
    pages_m = mse.findall("Page")
    for p in pages_m[1:]: mse.remove(p)
    for el in list(mse):
        if el.tag not in ("Properties", "Page"): mse.remove(el)
    mse.set("PageCount", "1")
    pm = pages_m[0]
    pm.set("GeometricBounds", f"0 0 {f4(PH)} {f4(PW)}"); pm.set("ItemTransform", f"1 0 0 1 0 {f4(-PH / 2)}")
    mp = pm.find("MarginPreference")
    for k, v in (("Top", M["t"]), ("Bottom", M["b"]), ("Left", M["l"]), ("Right", M["r"])): mp.set(k, f4(v))
    mp.set("ColumnsPositions", f"0 {f4(PW - M['l'] - M['r'])}")
    files[ms_keep] = xmlb(msx)
    # --- страницы и фреймы
    mpe = re.sub(r' xmlns:\w+="[^"]*"', "", etree.tostring(mp).decode())
    sid = f"{pfx}Story"; ids = Ids(pfx)
    new_sp = []
    fids = [f"{pfx}F{i}" for i in range(1, npages + 1)]
    layer = re.search(r'<Layer Self="([^"]+)"', dm).group(1)
    for i in range(npages):
        x1, y1, x2, y2 = M["l"], M["t"] - PH / 2, PW - M["r"], PH - M["b"] - PH / 2
        pts = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
        pp = "".join(f'<PathPointType Anchor="{f4(x)} {f4(y)}" LeftDirection="{f4(x)} {f4(y)}" RightDirection="{f4(x)} {f4(y)}"/>' for x, y in pts)
        fr = (f'<TextFrame Self="{fids[i]}" ParentStory="{sid}" PreviousTextFrame="{fids[i - 1] if i else "n"}" '
              f'NextTextFrame="{fids[i + 1] if i + 1 < npages else "n"}" ContentType="TextType" ItemLayer="{layer}" Locked="false" '
              f'Visible="true" Name="$ID/" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
              f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
              f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray>'
              f'</GeometryPathType></PathGeometry></Properties>'
              f'<TextFramePreference TextColumnCount="1" TextColumnFixedWidth="{f4(x2 - x1)}" FirstBaselineOffset="LeadingOffset" '
              f'VerticalJustification="TopAlign" AutoSizingType="Off" IgnoreWrap="false"><Properties><InsetSpacing type="list">'
              f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
              f'<ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference>'
              f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
              f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference></TextFrame>')
        spid = f"{pfx}Sp{i + 1}"; pgid = f"{pfx}Pg{i + 1}"
        files[f"Spreads/Spread_{spid}.xml"] = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<idPkg:Spread xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'
            f'<Spread Self="{spid}" PageTransitionType="None" PageTransitionDirection="NotApplicable" PageTransitionDuration="Medium" '
            f'ShowMasterItems="true" PageCount="1" BindingLocation="0" SpreadHidden="false" AllowPageShuffle="true" '
            f'ItemTransform="1 0 0 1 0 {f4(i * (PH + 25))}" FlattenerOverride="Default">'
            f'<FlattenerPreference LineArtAndTextResolution="300" GradientAndMeshResolution="150" ClipComplexRegions="false" '
            f'ConvertAllStrokesToOutlines="false" ConvertAllTextToOutlines="false"><Properties><RasterVectorBalance type="double">50</RasterVectorBalance>'
            f'</Properties></FlattenerPreference>'
            f'<Page Self="{pgid}" AppliedAlternateLayout="n" LayoutRule="Off" SnapshotBlendingMode="IgnoreLayoutSnapshots" OptionalPage="false" '
            f'GeometricBounds="0 0 {f4(PH)} {f4(PW)}" ItemTransform="1 0 0 1 0 {f4(-PH / 2)}" Name="{i + 1}" '
            f'AppliedTrapPreset="TrapPreset/$ID/kDefaultTrapStyleName" OverrideList="" AppliedMaster="ucf" MasterPageTransform="1 0 0 1 0 0" '
            f'TabOrder="" GridStartingPoint="TopOutside" UseMasterGrid="true">{mpe}</Page>'
            + fr.replace(f'ItemTransform="1 0 0 1 0 0" AppliedObjectStyle', f'ItemTransform="1 0 0 1 0 0" AppliedObjectStyle')
            + '</Spread></idPkg:Spread>').encode("utf-8")
        new_sp.append(f"Spreads/Spread_{spid}.xml")
    global TABLE_PARA
    files[f"Stories/Story_{sid}.xml"] = story_xml(sid, items, ids).encode("utf-8")
    # --- стили
    sx = etree.fromstring(files["Resources/Styles.xml"]); rg = sx.find("RootParagraphStyleGroup")
    have = {el.get("Self") for el in rg.iter("ParagraphStyle")}
    for nm in STYLES:
        assert f"ParagraphStyle/{nm}" not in have, nm
        rg.append(etree.fromstring(style_xml(nm)))
    files["Resources/Styles.xml"] = xmlb(sx)
    # --- настройки документа
    px = etree.fromstring(files["Resources/Preferences.xml"])
    dp = px.find("DocumentPreference")
    dp.set("PageWidth", f4(PW)); dp.set("PageHeight", f4(PH)); dp.set("PagesPerDocument", str(npages))
    dp.set("FacingPages", "false"); dp.set("PageOrientation", "Portrait")
    ps = dp.find("Properties/PageSize")
    if ps is not None: ps.text = "A4" if abs(PW - 595.2756) < 1 and abs(PH - 841.8898) < 1 else "Custom"
    if PW > PH: dp.set("PageOrientation", "Landscape")
    mpp = px.find("MarginPreference")
    for k, v in (("Top", M["t"]), ("Bottom", M["b"]), ("Left", M["l"]), ("Right", M["r"])): mpp.set(k, f4(v))
    files["Resources/Preferences.xml"] = xmlb(px)
    # --- designmap
    for f in old_sp + [m for m in old_ms if m != ms_keep] + old_st:
        files.pop(f, None)
        if f in order: order.remove(f)
    dm = re.sub(r'\t<idPkg:Spread src="[^"]+" />\n', "", dm)
    dm = re.sub(r'\t<idPkg:Story src="[^"]+" />\n', "", dm)
    for m in old_ms:
        if m != ms_keep: dm = dm.replace(f'\t<idPkg:MasterSpread src="{m}" />\n', "")
    a = f'\t<idPkg:MasterSpread src="{ms_keep}" />\n'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Spread src="{f}" />\n' for f in new_sp))
    m = re.search(r'StoryList="([^"]*)"', dm); sl = m.group(1).split(); keep_st = [s_ for s_ in sl if s_ == "uaa"]
    dm = dm[:m.start()] + f'StoryList="{sid} {" ".join(keep_st)}"' + dm[m.end():]
    a = re.search(r'\t<idPkg:BackingStory src="[^"]+" />\n', dm).group(0)
    dm = dm.replace(a, a + f'\t<idPkg:Story src="Stories/Story_{sid}.xml" />\n')
    sec = re.search(r"<Section [^>]*>", dm).group(0)
    sec2 = re.sub(r' Length="\d+"', f' Length="{npages}"', sec)
    sec2 = re.sub(r'AlternateLayoutLength="\d+"', f'AlternateLayoutLength="{npages}"', sec2)
    sec2 = re.sub(r'PageStart="[^"]+"', f'PageStart="{pfx}Pg1"', sec2)
    dm = dm.replace(sec, sec2)
    assert re.search(r'<Section [^>]*>\s*<Properties>\s*<PageNumberStyle type="enumeration">Arabic</PageNumberStyle>', dm)
    files["designmap.xml"] = dm.encode("utf-8")
    order = [o for o in order if o in files]
    i0 = order.index(ms_keep)
    for j, f in enumerate(new_sp): order.insert(i0 + 1 + j, f)
    order.append(f"Stories/Story_{sid}.xml")
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 25, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)
    return npages

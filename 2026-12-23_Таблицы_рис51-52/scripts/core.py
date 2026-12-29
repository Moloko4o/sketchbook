# -*- coding: utf-8 -*-
"""Движок вёрстки (копия /home/claude/jr/core.py, доработанная): одна геометрия -> PDF (reportlab, шрифты встроены)
+ IDML (ручная сборка, проверенная структура: <?aid?>, mimetype первым без сжатия, секция нумерации).
Координаты — мм от левого верхнего угла СВОЕЙ страницы. y текста — БАЗОВАЯ линия.

Отличия от исходного движка:
  * формат и развороты — параметры: setup(W, H, facing=False, margins={top,bottom,left,right} | {top,bottom,inside,outside});
  * несколько семейств: "Arial" (PDF: Liberation Sans), "Times New Roman" (PDF: Liberation Serif), "Cambria";
    стиль абзаца знает семейство; в IDML — настоящие имена/PostScript-имена, Fonts.xml со всеми семействами;
  * цвета: color(name, cmyk=(c,m,y,k) | rgb="#1F3864") — образец Process/CMYK в Graphic.xml, FillColor в стилях/символах,
    тот же CMYK в PDF;
  * строки текста — из кусков (runs) с разным начертанием/цветом/кеглем/подчёркиванием (Underline="true");
  * таблицы: смешанные начертания в ячейке, заливка ячейки, вертикальная выключка T/C/B, произвольные грани
    (толщина 0 — нет линии) и цвет граней — одинаково в PDF и IDML.

API:
  setup(W=210, H=297, facing=False, margins=None)       — вызвать ДО создания страниц.
  color(name, cmyk=None, rgb=None)                       — регистрирует цвет (имя — русское имя образца).
  P = Page(name)
  P.style(name, size, weight="Regular", align="L", lead=None, tracking=0, family="Arial", color="Black")
      weight: Regular|Bold|Italic|BoldItalic; align: L|C|R|J. Одно имя = одни параметры во всём документе.
  Строка текста — str ИЛИ список кусков; кусок — str | (текст, начертание) | (текст, {опции}) | {"t": текст, опции};
      опции куска: wg (начертание), size, color, ul (подчёркивание), fam (семейство). Пустые опции = из стиля.
  P.T(x, base, line, st)                однострочный текст; x — левый край (L/J), центр (C) или правый край (R).
  P.PARA(x, base, width, lines, st, lead=None, justify=False, ...)  абзац из заданных строк (один фрейм,
      строки через принудительный перенос U+2028). Выключка строк — по стилю внутри [x, x+width].
  P.L/V/BOX/UL — линии (pt), опционально color.
  P.TABLE(...) — настоящая таблица InDesign, см. докстринг.
"""
import os, zipfile
from xml.sax.saxutils import escape as esc
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

MM = 72 / 25.4
LS = " "       # принудительный перенос строки InDesign
FBO = 1.00          # первая базовая текстового фрейма = верх + FBO*кегль (FixedHeight)
WEIGHTS = ("Regular", "Bold", "Italic", "BoldItalic")
IDSTYLE = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}

LIB = "/usr/share/fonts/truetype/liberation"
JRF = "/home/claude/jr/fonts"
# cap — высота прописных НАСТОЯЩЕГО шрифта (её использует InDesign для FirstBaselineOffset=CapHeight):
# Arial sCapHeight 1467/2048, Times New Roman 1356/2048, Cambria 1365/2048.
# ul — подчёркивание (центр под базовой, толщина) в долях кегля (post-таблицы Arial / Times New Roman).
FAMILIES = {
    "Arial": dict(files={w: f"{LIB}/LiberationSans-{w}.ttf" for w in WEIGHTS},
                  ps={"Regular": "ArialMT", "Bold": "Arial-BoldMT", "Italic": "Arial-ItalicMT", "BoldItalic": "Arial-BoldItalicMT"},
                  cap=1467 / 2048, ul=(0.1060 + 0.0366, 0.0732), ver="Version 7.00"),
    "Times New Roman": dict(files={w: f"{LIB}/LiberationSerif-{w}.ttf" for w in WEIGHTS},
                            ps={"Regular": "TimesNewRomanPSMT", "Bold": "TimesNewRomanPS-BoldMT",
                                "Italic": "TimesNewRomanPS-ItalicMT", "BoldItalic": "TimesNewRomanPS-BoldItalicMT"},
                            cap=1356 / 2048, ul=(0.1060 + 0.0244, 0.0488), ver="Version 7.00"),
    "Cambria": dict(files={w: f"{JRF}/Cambria-{w}.ttf" for w in WEIGHTS},
                    ps={"Regular": "Cambria", "Bold": "Cambria-Bold", "Italic": "Cambria-Italic", "BoldItalic": "Cambria-BoldItalic"},
                    cap=1365 / 2048, ul=(0.10, 0.05), ver="Version 6.99"),
}
def register_family(name, files, ps, cap=None, ul=None, ver="Version 1.00"):
    """добавляет семейство: files/ps — {Regular|Bold|Italic|BoldItalic: путь к TTF / PostScript-имя}.
    cap (доля кегля) и ul ((центр подчёркивания под базовой, толщина) в долях кегля) по умолчанию берутся из файла."""
    from fontTools.ttLib import TTFont as FT
    f = FT(files["Regular"]); upm = f["head"].unitsPerEm
    if cap is None:
        cap = getattr(f["OS/2"], "sCapHeight", 0) or f["glyf"]["H"].yMax if "glyf" in f else 0.7 * upm
        cap = cap / upm
    if ul is None:
        p = f["post"]; ul = ((-p.underlinePosition + p.underlineThickness / 2) / upm, p.underlineThickness / upm)
    FAMILIES[name] = dict(files=dict(files), ps=dict(ps), cap=cap, ul=ul, ver=ver)
    return name
_REG = set()
def rl(fam, wg):
    """имя шрифта reportlab (регистрация по требованию)"""
    n = f"{fam}-{wg}"
    if n not in _REG:
        pdfmetrics.registerFont(TTFont(n, FAMILIES[fam]["files"][wg])); _REG.add(n)
    return n

# ---------------- документ ----------------
W, H = 210.0, 297.0
FACING = False
MARGINS = {"top": 15.0, "bottom": 15.0, "left": 15.0, "right": 15.0}
def setup(W_=210.0, H_=297.0, facing=False, margins=None):
    global W, H, FACING, MARGINS
    W, H, FACING = float(W_), float(H_), bool(facing)
    if margins:
        m = dict(margins)
        if facing:
            m.setdefault("inside", m.get("left", 15.0)); m.setdefault("outside", m.get("right", 15.0))
        else:
            m.setdefault("left", m.get("inside", 15.0)); m.setdefault("right", m.get("outside", 15.0))
        MARGINS = m
def _lr():
    m = MARGINS
    return (m["inside"], m["outside"]) if FACING else (m["left"], m["right"])
def margin_box(pnum=1):
    """(x1, y1, x2, y2) полосы набора страницы с номером pnum (1…)"""
    m = MARGINS
    if FACING:
        left = pnum % 2 == 0
        a, b = (m["outside"], m["inside"]) if left else (m["inside"], m["outside"])
    else:
        a, b = m["left"], m["right"]
    return (a, m["top"], W - b, H - m["bottom"])

# ---------------- цвета ----------------
COLORS = {"Black": dict(self="Color/Black", cmyk=(0, 0, 0, 100))}
def color(name, cmyk=None, rgb=None):
    """регистрирует цвет. rgb — "#RRGGBB" или (r,g,b) 0…255 -> CMYK (наивное преобразование, тот же вид на экране)."""
    if cmyk is None:
        if isinstance(rgb, str): rgb = tuple(int(rgb.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        r, g, b = (v / 255 for v in rgb); k = 1 - max(r, g, b)
        cmyk = (0, 0, 0, 100) if k >= 1 else tuple(round(v * 100) for v in ((1 - r - k) / (1 - k), (1 - g - k) / (1 - k), (1 - b - k) / (1 - k), k))
    cmyk = tuple(round(float(v), 1) for v in cmyk)
    if name in COLORS and name != "Black" and COLORS[name]["cmyk"] != cmyk:
        raise ValueError(f"цвет «{name}» уже задан иначе")
    if name not in COLORS:
        COLORS[name] = dict(self=f"Color/uCol{len(COLORS)}", cmyk=cmyk)
    return name
def _cself(c): return COLORS[c]["self"]
def _pdfcol(c):
    v = COLORS[c]["cmyk"]; return tuple(x / 100 for x in v)

# ---------------- стили ----------------
STYLES = {}
ALIGN = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign", "J": "LeftJustified"}
def _reg(name, size, weight="Regular", align="L", lead=None, tracking=0, family="Arial", color="Black"):
    if weight not in WEIGHTS: raise ValueError(weight)
    if family not in FAMILIES: raise ValueError(f"нет семейства {family}")
    if color not in COLORS: raise ValueError(f"нет цвета «{color}»")
    v = dict(size=float(size), wg=weight, al=ALIGN[align], lead=float(lead) if lead else round(size * 1.2, 2),
             tr=tracking, fam=family, col=color)
    if name in STYLES and STYLES[name] != v:
        raise ValueError(f"стиль «{name}» уже задан иначе: {STYLES[name]} != {v}")
    STYLES[name] = v

def norm_line(line):
    """строка -> список кусков dict(t, wg, size, col, ul, fam) (None = из стиля)"""
    if line is None: return []
    if isinstance(line, (str, dict)) or (isinstance(line, tuple) and len(line) == 2 and isinstance(line[0], str)
                                         and (line[1] is None or isinstance(line[1], (str, dict)))):
        line = [line]
    out = []
    for r in line:
        if isinstance(r, str): d = {"t": r}
        elif isinstance(r, dict): d = dict(r)
        else:
            d = {"t": r[0]}
            if isinstance(r[1], str): d["wg"] = r[1]
            elif isinstance(r[1], dict): d.update(r[1])
        for k in ("wg", "size", "col", "ul", "fam"): d.setdefault(k, None)
        if "color" in d: d["col"] = d.pop("color")
        if d["wg"] and d["wg"] not in WEIGHTS: raise ValueError(d["wg"])
        if d["col"] and d["col"] not in COLORS: raise ValueError(f"нет цвета «{d['col']}»")
        if d["t"]: out.append(d)
    return out

def eff(r, st):
    """фактические (семейство, начертание, кегль, цвет, подчёркивание) куска"""
    s = STYLES[st]
    return (r["fam"] or s["fam"], r["wg"] or s["wg"], float(r["size"] or s["size"]), r["col"] or s["col"], bool(r["ul"]))

def run_w(r, st):
    fam, wg, sz, _, _ = eff(r, st)
    return (pdfmetrics.stringWidth(r["t"], rl(fam, wg), sz) + STYLES[st]["tr"] / 1000 * sz * len(r["t"])) / MM
def line_w(runs, st): return sum(run_w(r, st) for r in runs)
def line_cap(runs, st):
    """высота прописных строки, мм (максимум по кускам)"""
    return max(FAMILIES[eff(r, st)[0]]["cap"] * eff(r, st)[2] for r in runs) / MM if runs else 0.0
def line_size(runs, st): return max((eff(r, st)[2] for r in runs), default=STYLES[st]["size"])
def plain(runs): return "".join(r["t"] for r in runs)

class Page:
    def __init__(self, name=""):
        self.items = []; self.name = name
    style = staticmethod(_reg)
    def tw(self, line, st): return line_w(norm_line(line), st)
    def T(self, x, base, line, st):
        if st not in STYLES: raise KeyError(f"нет стиля «{st}»")
        runs = norm_line(line); w = line_w(runs, st); al = STYLES[st]["al"]
        l = {"LeftAlign": x, "LeftJustified": x, "RightAlign": x - w, "CenterAlign": x - w / 2}[al]
        self.items.append(dict(k="text", x=l, base=base, lines=[runs], st=st, xr=l + w, justify=False,
                               lead=STYLES[st]["lead"], single=True))
        return l + w, l
    R = T
    def PARA(self, x, base, width, lines, st, lead=None, justify=False, justify_last=False):
        if st not in STYLES: raise KeyError(f"нет стиля «{st}»")
        lead = lead or STYLES[st]["lead"]
        if justify and justify_last: justify = "all"
        L = [norm_line(t) for t in lines]
        for runs in L:
            w = line_w(runs, st)
            if w > width + 1e-6: raise ValueError(f"строка «{plain(runs)}» шире абзаца ({w:.2f} > {width:.2f} мм)")
            if justify and len(runs) > 1: raise ValueError("выключка по формату только для строк из одного куска")
        self.items.append(dict(k="text", x=x, base=base, lines=L, st=st, xr=x + width, justify=justify, lead=lead,
                               single=False))
        return base + (len(lines) - 1) * lead / MM
    def L(self, x1, y, x2, w=0.5, color="Black"): self.items.append(dict(k="line", p=(x1, y, x2, y), w=w, col=color))
    def V(self, x, y1, y2, w=0.5, color="Black"): self.items.append(dict(k="line", p=(x, y1, x, y2), w=w, col=color))
    def BOX(self, x1, y1, x2, y2, w=0.75, color="Black"): self.items.append(dict(k="rect", p=(x1, y1, x2, y2), w=w, col=color))
    def UL(self, x1, base, x2, w=0.5): self.L(x1, base + 0.6, x2, w)

    def TABLE(self, x, y, cols, rows, cells, header_rows=0, outer=1.0, inner=0.5, hw=None, vw=None,
              inset=0.5, empty_style=None, stroke_color="Black"):
        """Настоящая таблица InDesign: ОДИН текстовый фрейм (нулевые отступы) ровно по сетке, в нём ОДНА Table.
        x, y   — левый верхний угол сетки (мм). cols — ширины колонок, rows — высоты строк, мм (строки фиксированной
                 высоты: MinimumHeight = SingleRowHeight, AutoGrow=false; Σ = размер фрейма, overset невозможен).
        cells  — (кол, стр, текст, стиль[, опции]) или dict c/r/text/st/...; текст — список строк (строка = str или
                 список кусков, см. norm_line), одна строка-str или None/[] — пустая ячейка. В IDML строки
                 соединяются принудительным переносом U+2028, куски — CharacterStyleRange (FontStyle/FillColor/Underline).
                 Опции: cs/rs — объединение; h — "L"|"C"|"R" (по умолч. — по стилю); v — "T"|"C"|"B" (по умолч. "C";
                 первая базовая = высота прописных, низ блока = последняя базовая — как в InDesign);
                 ins — отступы (верх, лево, низ, право) мм или число; lead — интерлиньяж pt (по умолч. стиля);
                 fill — цвет заливки ячейки или (цвет, тон %);
                 e — грани ячейки {"t"|"l"|"b"|"r": толщина pt | (толщина, цвет)}; 0 — нет линии. Задаёт ВСЕ отрезки
                 сетки вдоль этой стороны ячейки (перекрывает outer/inner/hw/vw); если соседняя ячейка явно задаёт ту же
                 грань иначе — ошибка.
        header_rows — HeaderRowCount.
        Грани по умолчанию (pt): внешняя outer, внутренние inner; hw — {номер горизонтали: pt} или функция (i, кол);
                 vw — {номер вертикали: pt} или функция (j, стр). Цвет — stroke_color. Внутри объединений граней нет.
                 У одной стороны одной ячейки — одна толщина/цвет (иначе ошибка: InDesign так не умеет).
        Возвращает {"xs": [...], "ys": [...]}."""
        nc, nr = len(cols), len(rows)
        cols = [round(c * MM, 4) / MM for c in cols]; rows = [round(r * MM, 4) / MM for r in rows]
        xs = [x]; ys = [y]
        for c in cols: xs.append(xs[-1] + c)
        for r in rows: ys.append(ys[-1] + r)
        own = [[None] * nc for _ in range(nr)]
        out = []
        def ins4(v):
            return (float(v),) * 4 if isinstance(v, (int, float)) else tuple(float(t) for t in v)
        for cl in cells:
            if isinstance(cl, dict): d = dict(cl)
            else:
                d = {"c": cl[0], "r": cl[1], "text": cl[2], "st": cl[3]}
                if len(cl) > 4: d.update(cl[4])
            d.setdefault("cs", 1); d.setdefault("rs", 1); d.setdefault("v", "C")
            t = d.get("text")
            t = [] if not t else ([t] if isinstance(t, str) else list(t))
            d["text"] = [norm_line(l) for l in t]
            if d["st"] not in STYLES: raise KeyError(f"нет стиля «{d['st']}»")
            d.setdefault("h", {"LeftAlign": "L", "LeftJustified": "L", "CenterAlign": "C", "RightAlign": "R"}[STYLES[d["st"]]["al"]])
            d.setdefault("lead", STYLES[d["st"]]["lead"])
            d["ins"] = ins4(d.get("ins", inset))
            f = d.get("fill")
            if f is not None:
                f = (f, 100) if isinstance(f, str) else tuple(f)
                if f[0] not in COLORS: raise ValueError(f"нет цвета «{f[0]}»")
            d["fill"] = f
            if not (0 <= d["c"] and d["c"] + d["cs"] <= nc and 0 <= d["r"] and d["r"] + d["rs"] <= nr):
                raise ValueError(f"ячейка {d['c']}:{d['r']} ({d['cs']}×{d['rs']}) вне сетки {nc}×{nr}")
            for r in range(d["r"], d["r"] + d["rs"]):
                for c in range(d["c"], d["c"] + d["cs"]):
                    if own[r][c] is not None: raise ValueError(f"ячейка {c}:{r} занята дважды")
                    own[r][c] = len(out)
            out.append(d)
        est = empty_style or (out[0]["st"] if out else next(iter(STYLES)))
        for r in range(nr):
            for c in range(nc):
                if own[r][c] is None:
                    own[r][c] = len(out)
                    out.append({"c": c, "r": r, "cs": 1, "rs": 1, "text": [], "st": est, "h": "C", "v": "C",
                                "ins": ins4(inset), "fill": None, "lead": STYLES[est]["lead"]})
        def wfun(spec, n):
            if callable(spec): return spec
            spec = spec or {}
            return lambda i, k: spec.get(i, outer if i in (0, n) else inner)
        fh, fv = wfun(hw, nr), wfun(vw, nc)
        def ev(v):
            if v is None: return None
            if isinstance(v, (int, float)): v = (float(v), stroke_color)
            w, col = float(v[0]), v[1]
            if col not in COLORS: raise ValueError(f"нет цвета «{col}»")
            return (w, col) if w > 0 else (0.0, None)
        # грань существует только на границе ячеек (внутри объединения — None)
        Hg = [[(ev(fh(i, c)) if (i in (0, nr) or own[i - 1][c] != own[i][c]) else None) for c in range(nc)] for i in range(nr + 1)]
        Vg = [[(ev(fv(j, r)) if (j in (0, nc) or own[r][j - 1] != own[r][j]) else None) for r in range(nr)] for j in range(nc + 1)]
        # явные грани ячеек
        setby = {}
        def put(arr, kind, i, k, v, who):
            key = (kind, i, k)
            if key in setby and arr[i][k] != v:
                raise ValueError(f"грань {kind}{i}/{k}: ячейки {setby[key]} и {who} задают её по-разному ({arr[i][k]} / {v})")
            arr[i][k] = v; setby[key] = who
        for d in out:
            e = d.get("e") or {}
            c, r, cs, rs = d["c"], d["r"], d["cs"], d["rs"]; who = f"{c}:{r}"
            for side, v in e.items():
                v = ev(v)
                if side == "t": [put(Hg, "H", r, k, v, who) for k in range(c, c + cs)]
                elif side == "b": [put(Hg, "H", r + rs, k, v, who) for k in range(c, c + cs)]
                elif side == "l": [put(Vg, "V", c, k, v, who) for k in range(r, r + rs)]
                elif side == "r": [put(Vg, "V", c + cs, k, v, who) for k in range(r, r + rs)]
                else: raise ValueError(f"грань «{side}»")
        for d in out:   # у одной стороны ячейки — одна толщина
            c, r, cs, rs = d["c"], d["r"], d["cs"], d["rs"]
            for nm, seg in (("верх", [Hg[r][k] for k in range(c, c + cs)]), ("низ", [Hg[r + rs][k] for k in range(c, c + cs)]),
                            ("лево", [Vg[c][k] for k in range(r, r + rs)]), ("право", [Vg[c + cs][k] for k in range(r, r + rs)])):
                if len(set(seg)) != 1: raise ValueError(f"ячейка {c}:{r}: грань «{nm}» разной толщины {seg}")
            d["edges"] = (Hg[r][c], Vg[c][r], Hg[r + rs][c], Vg[c + cs][r])   # верх, лево, низ, право
        it = dict(k="table", x=x, y=y, cols=cols, rows=rows, cells=out, Hg=Hg, Vg=Vg, hdr=header_rows, est=est, xs=xs, ys=ys)
        for d, lines in table_layout(it):   # строки должны помещаться в ячейку (иначе InDesign перенесёт иначе)
            x1, y1, x2, y2 = cell_box(it, d)
            for runs, xl, b, w in lines:
                if w > x2 - x1 + 1e-6: raise ValueError(f"ячейка {d['c']}:{d['r']}: «{plain(runs)}» шире ячейки ({w:.2f} > {x2 - x1:.2f} мм)")
            if lines and (lines[0][2] - line_cap(lines[0][0], d["st"]) < y1 - 1e-6 or lines[-1][2] > y2 + 1e-6):
                raise ValueError(f"ячейка {d['c']}:{d['r']}: текст не помещается по высоте")
        self.items.append(it)
        return {"xs": xs, "ys": ys}

# ---------------- геометрия строк текстовых фреймов (общая для PDF и проверок) ----------------
def line_layout(it):
    """-> [(base, [(кусок, x, ширина)])] с учётом выключки"""
    st = it["st"]; s = STYLES[st]; lead = it["lead"] / MM; al = s["al"]
    x0, xr = it["x"], it["xr"]; width = xr - x0
    out = []
    for i, runs in enumerate(it["lines"]):
        b = it["base"] + i * lead
        last = i == len(it["lines"]) - 1
        j = it["justify"]
        if j and (not last or j == "all") and len(runs) == 1 and " " in runs[0]["t"].strip():
            r0 = runs[0]; words = r0["t"].split(" ")
            ww = [run_w(dict(r0, t=w_), st) for w_ in words]
            gap = (width - sum(ww)) / (len(words) - 1)
            pos, cx = [], x0
            for w_, wl in zip(words, ww): pos.append((dict(r0, t=w_), cx, wl)); cx += wl + gap
            out.append((b, pos)); continue
        w = line_w(runs, st)
        cx = {"LeftAlign": x0, "LeftJustified": x0, "CenterAlign": (x0 + xr) / 2 - w / 2, "RightAlign": xr - w}[al]
        pos = []
        for r in runs:
            rw = run_w(r, st); pos.append((r, cx, rw)); cx += rw
        out.append((b, pos))
    return out

# ---------------- таблицы: геометрия ячеек, строк и линий ----------------
def cell_box(it, d):
    """область текста ячейки (с учётом отступов), мм"""
    xs, ys = it["xs"], it["ys"]; t, l, b, r = d["ins"]
    return (xs[d["c"]] + l, ys[d["r"]] + t, xs[d["c"] + d["cs"]] - r, ys[d["r"] + d["rs"]] - b)

def table_layout(it):
    """-> [(ячейка, [(куски, x_левый, базовая, ширина)])]"""
    res = []
    for d in it["cells"]:
        if not d["text"]: res.append((d, [])); continue
        st = d["st"]
        x1, y1, x2, y2 = cell_box(it, d)
        cap = line_cap(d["text"][0], st) if d["text"][0] else FAMILIES[STYLES[st]["fam"]]["cap"] * STYLES[st]["size"] / MM
        lead = d["lead"] / MM
        blk = cap + (len(d["text"]) - 1) * lead
        top = {"T": y1, "C": (y1 + y2) / 2 - blk / 2, "B": y2 - blk}[d["v"]]
        lines = []
        for i, runs in enumerate(d["text"]):
            w = line_w(runs, st)
            xl = {"L": x1, "C": (x1 + x2) / 2 - w / 2, "R": x2 - w}[d["h"]]
            lines.append((runs, xl, top + cap + i * lead, w))
        res.append((d, lines))
    return res

def table_strokes(it):
    """линии таблицы: [(x1, y1, x2, y2, pt, цвет)]; концы выступают на полтолщины"""
    xs, ys, Hg, Vg = it["xs"], it["ys"], it["Hg"], it["Vg"]
    res = []
    def runs(seq):
        k = 0
        while k < len(seq):
            v = seq[k]; j = k
            while j + 1 < len(seq) and seq[j + 1] == v: j += 1
            if v and v[0] > 0: yield k, j + 1, v
            k = j + 1
    for i, seq in enumerate(Hg):
        for a, b, (w, col) in runs(seq):
            e = w / MM / 2; res.append((xs[a] - e, ys[i], xs[b] + e, ys[i], w, col))
    for j, seq in enumerate(Vg):
        for a, b, (w, col) in runs(seq):
            e = w / MM / 2; res.append((xs[j], ys[a] - e, xs[j], ys[b] + e, w, col))
    return res

def underline_geom(r, st, x, b, w):
    """(x1, y, x2, толщина pt, цвет) линии подчёркивания куска"""
    fam, wg, sz, col, ul = eff(r, st)
    off, th = FAMILIES[fam]["ul"]
    return (x, b + off * sz / MM, x + w, th * sz, col)

# ---------------- PDF ----------------
def build_pdf(pages, path, title):
    c = canvas.Canvas(path, pagesize=(W * MM, H * MM), initialFontName=rl("Arial", "Regular"), initialFontSize=10)
    c.setTitle(title)
    Y = lambda y: (H - y) * MM
    def draw_runs(pos, b, st):
        for r, xx, rw in pos:
            fam, wg, sz, col, ul = eff(r, st)
            c.setFillColorCMYK(*_pdfcol(col))
            tr = STYLES[st]["tr"]
            t = c.beginText(xx * MM, Y(b)); t.setFont(rl(fam, wg), sz)
            if tr: t.setCharSpace(tr / 1000 * sz)
            t.textOut(r["t"]); c.drawText(t)
            if ul:
                x1, yu, x2, th, ucol = underline_geom(r, st, xx, b, rw)
                c.setStrokeColorCMYK(*_pdfcol(ucol)); c.setLineWidth(th); c.setLineCap(0)
                c.line(x1 * MM, Y(yu), x2 * MM, Y(yu))
    for P in pages:
        for it in P.items:
            k = it["k"]
            if k == "table":
                xs, ys = it["xs"], it["ys"]
                for d in it["cells"]:
                    if d["fill"]:
                        col, tint = d["fill"]; cm = _pdfcol(col)
                        c.setFillColorCMYK(*(v * tint / 100 for v in cm))
                        c.rect(xs[d["c"]] * MM, Y(ys[d["r"] + d["rs"]]), (xs[d["c"] + d["cs"]] - xs[d["c"]]) * MM,
                               (ys[d["r"] + d["rs"]] - ys[d["r"]]) * MM, stroke=0, fill=1)
                for d, lines in table_layout(it):
                    for runs, xl, b, w in lines:
                        pos = []; cx = xl
                        for r in runs:
                            rw = run_w(r, d["st"]); pos.append((r, cx, rw)); cx += rw
                        draw_runs(pos, b, d["st"])
                c.setLineCap(0)
                for x1, y1, x2, y2, w, col in table_strokes(it):
                    c.setStrokeColorCMYK(*_pdfcol(col)); c.setLineWidth(w); c.line(x1 * MM, Y(y1), x2 * MM, Y(y2))
            elif k == "line":
                x1, y1, x2, y2 = it["p"]
                c.setStrokeColorCMYK(*_pdfcol(it["col"])); c.setLineWidth(it["w"]); c.setLineCap(2)
                c.line(x1 * MM, Y(y1), x2 * MM, Y(y2))
            elif k == "rect":
                x1, y1, x2, y2 = it["p"]
                c.setStrokeColorCMYK(*_pdfcol(it["col"])); c.setLineWidth(it["w"]); c.setLineJoin(0)
                c.rect(x1 * MM, Y(y2), (x2 - x1) * MM, (y2 - y1) * MM, stroke=1, fill=0)
            elif k == "text":
                for b, pos in line_layout(it): draw_runs(pos, b, it["st"])
        c.showPage()
    c.save()

# ---------------- IDML ----------------
def spreads_of(n):
    if not FACING: return [[p] for p in range(1, n + 1)]
    sp = [[1]]; p = 2
    while p <= n:
        sp.append([p, p + 1] if p + 1 <= n else [p]); p += 2
    return sp

def csr_xml(lines, st):
    """строки (списки кусков) -> CharacterStyleRange'ы; переносы строк U+2028; одинаковые соседние куски сливаются"""
    s = STYLES[st]; seq = []
    for i, runs in enumerate(lines):
        for j, r in enumerate(runs):
            fam, wg, sz, col, ul = eff(r, st)
            key = (fam, wg, sz, col, ul)
            t = r["t"] + (LS if j == len(runs) - 1 and i < len(lines) - 1 else "")
            if seq and seq[-1][0] == key: seq[-1][1] += t
            else: seq.append([key, t])
        if not runs and i < len(lines) - 1:
            key = (s["fam"], s["wg"], s["size"], s["col"], False)
            if seq and seq[-1][0] == key: seq[-1][1] += LS
            else: seq.append([key, LS])
    xml = ""
    for (fam, wg, sz, col, ul), t in seq:
        a = ""
        if wg != s["wg"]: a += f' FontStyle="{IDSTYLE[wg]}"'
        if sz != s["size"]: a += f' PointSize="{sz:g}"'
        if col != s["col"]: a += f' FillColor="{_cself(col)}"'
        if ul: a += ' Underline="true"'
        props = f'<Properties><AppliedFont type="string">{esc(fam)}</AppliedFont></Properties>' if fam != s["fam"] else ""
        cont = esc(t).replace(LS, "&#x2028;")
        xml += f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{a}>{props}<Content>{cont}</Content></CharacterStyleRange>'
    return xml or '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"/>'

def _idml_table(it, tid):
    """<Table>: Row/Column, затем Cell (Name="кол:стр"; позиции, накрытые объединением, не пишутся)."""
    cols, rows, cells, Hg, Vg, hdr = it["cols"], it["rows"], it["cells"], it["Hg"], it["Vg"], it["hdr"]
    nc, nr = len(cols), len(rows)
    SOL = "StrokeStyle/$ID/Solid"
    def border(name, seq):
        s = set(seq)
        if len(s) != 1 or None in s: return ""
        w, col = s.pop()
        return (f' {name}BorderStrokeWeight="{w:g}" {name}BorderStrokeColor="{_cself(col) if w else "Swatch/None"}" '
                f'{name}BorderStrokeType="{SOL}" {name}BorderStrokeTint="100"')
    t = (f'<Table Self="{tid}" HeaderRowCount="{hdr}" FooterRowCount="0" BodyRowCount="{nr - hdr}" ColumnCount="{nc}" '
         f'AppliedTableStyle="TableStyle/$ID/[Basic Table]" TableDirection="LeftToRightDirection" SpaceBefore="0" SpaceAfter="0"'
         + border("Top", Hg[0]) + border("Bottom", Hg[-1]) + border("Left", Vg[0]) + border("Right", Vg[-1]) + '>')
    for r, h in enumerate(rows):
        hp = f"{h * MM:.4f}"
        t += f'<Row Self="{tid}Row{r}" Name="{r}" SingleRowHeight="{hp}" MinimumHeight="{hp}" AutoGrow="false"/>'
    for c, w in enumerate(cols):
        t += f'<Column Self="{tid}Column{c}" Name="{c}" SingleColumnWidth="{w * MM:.4f}"/>'
    VJ = {"T": "TopAlign", "C": "CenterAlign", "B": "BottomAlign"}
    HJ = {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign"}
    for d in sorted(cells, key=lambda d: (d["r"], d["c"])):
        ti, li, bi, ri = (v * MM for v in d["ins"])
        e = ""
        for nm, v in zip(("Top", "Left", "Bottom", "Right"), d["edges"]):
            w, col = v if v else (0.0, None)
            e += (f' {nm}EdgeStrokeWeight="{w:g}" {nm}EdgeStrokeColor="{_cself(col) if w else "Swatch/None"}" '
                  f'{nm}EdgeStrokeType="{SOL}" {nm}EdgeStrokeTint="100"')
        if d["fill"]:
            e += f' FillColor="{_cself(d["fill"][0])}" FillTint="{d["fill"][1]:g}"'
        st = d["st"]; s = STYLES[st]
        pa = "" if HJ[d["h"]] == s["al"] else f' Justification="{HJ[d["h"]]}"'
        if d["lead"] != s["lead"]: pa += f' Leading="{d["lead"]:g}"'
        t += (f'<Cell Self="{tid}i{d["c"]}i{d["r"]}" Name="{d["c"]}:{d["r"]}" RowSpan="{d["rs"]}" ColumnSpan="{d["cs"]}" '
              f'AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" VerticalJustification="{VJ[d["v"]]}" '
              f'FirstBaselineOffset="CapHeight" ClipContentToCell="false" '
              f'TextTopInset="{ti:.4f}" TextLeftInset="{li:.4f}" TextBottomInset="{bi:.4f}" TextRightInset="{ri:.4f}"{e}>'
              f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(st)}"{pa}>'
              f'{csr_xml(d["text"], st)}</ParagraphStyleRange></Cell>')
    return t + '</Table>'

def text_frame_box(it):
    """прямоугольник текстового фрейма IDML (x1, y1, x2, y2), мм"""
    st = it["st"]; s = STYLES[st]; al = s["al"]
    s1 = line_size(it["lines"][0], st)
    smax = max(line_size(l, st) for l in it["lines"])
    l, xr = it["x"], it["xr"]
    if it["single"]:
        w = line_w(it["lines"][0], st)
        if al == "CenterAlign": cx = l + w / 2; l, xr = cx - w / 2 - 1.5, cx + w / 2 + 1.5
        elif al == "RightAlign": l, xr = l - 2.0, l + w
        else: xr = l + w + 2.0
    top = it["base"] - FBO * s1 / MM
    bot = it["base"] + (len(it["lines"]) - 1) * it["lead"] / MM + smax * 0.6 / MM
    return (l, top, xr, bot)

def build_idml(pages, path):
    used = {it["st"] for P in pages for it in P.items if it["k"] == "text"}
    used |= {d["st"] for P in pages for it in P.items if it["k"] == "table" for d in it["cells"]}
    used = sorted(used)
    files, stories, n = {}, [], 0
    LG, LT = "uLayerGraphic", "uLayerText"
    PTW, PTH = W * MM, H * MM
    HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    PKG = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="8.0"'
    m = MARGINS; ml, mr = _lr()   # Left/Right: для разворотов — внутреннее/наружное, иначе — левое/правое
    MARG = (f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{m["top"]*MM:.4f}" Bottom="{m["bottom"]*MM:.4f}" '
            f'Left="{ml*MM:.4f}" Right="{mr*MM:.4f}" ColumnDirection="Horizontal" '
            f'ColumnsPositions="0 {(W - ml - mr)*MM:.4f}"/>')
    GB = f"0 0 {PTH:.4f} {PTW:.4f}"
    def page_xml(self_id, name, left, master):
        tx = -PTW if left else 0.0
        return (f'<Page Self="{self_id}" Name="{name}" AppliedMaster="{master}" OverrideList="" TabOrder="" '
                f'GeometricBounds="{GB}" ItemTransform="1 0 0 1 {tx:.4f} {-PTH/2:.4f}" MasterPageTransform="1 0 0 1 0 0">{MARG}</Page>')
    def story(sid, inner, pattrs=""):
        stories.append(sid)
        files[f"Stories/Story_{sid}.xml"] = (
            HDR + f'<idPkg:Story {PKG}><Story Self="{sid}" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
            f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>' + inner + '</Story></idPkg:Story>')
    ZERO = ('<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
            '<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties>')
    for si, spr in enumerate(spreads_of(len(pages)), 1):
        body, pxml = [], []
        for pnum in spr:
            left = FACING and pnum % 2 == 0
            dx = -W if left else 0.0
            S = lambda x, y: f"{(x + dx) * MM:.4f} {y * MM - PTH / 2:.4f}"
            def ppa(points, closed=True):
                s = "".join(f'<PathPointType Anchor="{S(*p)}" LeftDirection="{S(*p)}" RightDirection="{S(*p)}"/>' for p in points)
                return (f'<Properties><PathGeometry><GeometryPathType PathOpen="{"false" if closed else "true"}">'
                        f'<PathPointArray>{s}</PathPointArray></GeometryPathType></PathGeometry></Properties>')
            pxml.append(page_xml(f"uPage{pnum}", str(pnum), left, "uMasterA"))
            for it in pages[pnum - 1].items:
                n += 1; k = it["k"]
                if k == "table":
                    sid, fid, tid = f"uStory{n}", f"uTF{n}", f"uTable{n}"
                    xs, ys = it["xs"], it["ys"]
                    body.append(
                        f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                        f'ItemLayer="{LT}" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                        f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                        f'{ppa([(xs[0], ys[0]), (xs[0], ys[-1]), (xs[-1], ys[-1]), (xs[-1], ys[0])])}'
                        f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="AscentOffset" '
                        f'VerticalJustification="TopAlign" AutoSizingType="Off">{ZERO}</TextFramePreference></TextFrame>')
                    story(sid, f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle">'
                               f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{_idml_table(it, tid)}'
                               f'</CharacterStyleRange></ParagraphStyleRange>')
                elif k == "line":
                    x1, y1, x2, y2 = it["p"]
                    body.append(f'<GraphicLine Self="uLine{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" '
                                f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="{_cself(it["col"])}" '
                                f'StrokeWeight="{it["w"]}" StrokeType="StrokeStyle/$ID/Solid" EndCap="ProjectingEndCap">'
                                f'{ppa([(x1, y1), (x2, y2)], closed=False)}</GraphicLine>')
                elif k == "rect":
                    x1, y1, x2, y2 = it["p"]
                    body.append(f'<Rectangle Self="uRect{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" ContentType="Unassigned" '
                                f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="{_cself(it["col"])}" '
                                f'StrokeWeight="{it["w"]}" StrokeType="StrokeStyle/$ID/Solid">'
                                f'{ppa([(x1, y1), (x1, y2), (x2, y2), (x2, y1)])}</Rectangle>')
                elif k == "text":
                    st = it["st"]; s = STYLES[st]
                    l, top, xr, bot = text_frame_box(it)
                    s1 = line_size(it["lines"][0], st)
                    sid, fid = f"uStory{n}", f"uTF{n}"
                    body.append(
                        f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                        f'ItemLayer="{LT}" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                        f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                        f'{ppa([(l, top), (l, bot), (xr, bot), (xr, top)])}'
                        f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="FixedHeight" MinimumFirstBaselineOffset="{FBO * s1:.3f}" '
                        f'VerticalJustification="TopAlign" AutoSizingType="Off">{ZERO}</TextFramePreference></TextFrame>')
                    pa = ""
                    if it["justify"]:
                        pa += f' Justification="{"FullyJustified" if it["justify"] == "all" else "LeftJustified"}"'
                    elif s["al"] == "LeftJustified":
                        pa += ' Justification="LeftAlign"'
                    if it["lead"] != s["lead"]: pa += f' Leading="{it["lead"]:g}"'
                    story(sid, f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(st)}"{pa}>'
                               f'{csr_xml(it["lines"], st)}</ParagraphStyleRange>')
        files[f"Spreads/Spread_uSpread{si}.xml"] = (
            HDR + f'<idPkg:Spread {PKG}><Spread Self="uSpread{si}" PageCount="{len(spr)}" BindingLocation="{1 if (FACING and spr[0] % 2 == 0) else 0}" '
            f'AllowPageShuffle="true" ItemTransform="1 0 0 1 0 0" ShowMasterItems="true" FlattenerOverride="Default">'
            + "".join(pxml) + "".join(body) + '</Spread></idPkg:Spread>')

    mpages = (page_xml("uMasterPageL", "A", True, "n") + page_xml("uMasterPageR", "A", False, "n")) if FACING else page_xml("uMasterPageR", "A", False, "n")
    files["MasterSpreads/MasterSpread_uMasterA.xml"] = (
        HDR + f'<idPkg:MasterSpread {PKG}><MasterSpread Self="uMasterA" Name="A-Шаблон" NamePrefix="A" BaseName="Шаблон" '
        f'ShowMasterItems="true" PageCount="{2 if FACING else 1}" OverriddenPageItemProps="" PrimaryTextFrame="n" ItemTransform="1 0 0 1 0 0">'
        + mpages + '</MasterSpread></idPkg:MasterSpread>')
    ucol = "".join(
        f'<Color Self="{v["self"]}" Model="Process" Space="CMYK" ColorValue="{" ".join(f"{c:g}" for c in v["cmyk"])}" '
        f'ColorOverride="Normal" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="{esc(nm)}" '
        f'ColorEditable="true" ColorRemovable="true" Visible="true" SwatchCreatorID="7937"/>\n'
        for nm, v in COLORS.items() if nm != "Black")
    files["Resources/Graphic.xml"] = HDR + f'''<idPkg:Graphic {PKG}>
<Color Self="Color/Black" Model="Process" Space="CMYK" ColorValue="0 0 0 100" ColorOverride="Specialblack" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Black" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Color Self="Color/Paper" Model="Process" Space="CMYK" ColorValue="0 0 0 0" ColorOverride="Specialpaper" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Paper" ColorEditable="true" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Color Self="Color/Registration" Model="Registration" Space="CMYK" ColorValue="100 100 100 100" ColorOverride="Specialregistration" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Registration" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
{ucol}<Swatch Self="Swatch/None" Name="None" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<StrokeStyle Self="StrokeStyle/$ID/Solid" Name="$ID/Solid"/>
</idPkg:Graphic>'''
    used_fams = sorted({STYLES[u]["fam"] for u in used} | {"Arial"} |
                       {eff(r, it["st"])[0] for P in pages for it in P.items if it["k"] == "text" for l in it["lines"] for r in l} |
                       {eff(r, d["st"])[0] for P in pages for it in P.items if it["k"] == "table" for d in it["cells"] for l in d["text"] for r in l})
    fx = ""
    for fi, fam in enumerate(used_fams):
        F = FAMILIES[fam]; fs = ""
        for wg in WEIGHTS:
            fs += (f'<Font Self="uFont{fi}_{wg}" FontFamily="{esc(fam)}" Name="{esc(fam)} {IDSTYLE[wg]}" PostScriptName="{F["ps"][wg]}" Status="Installed" '
                   f'FontStyleName="{IDSTYLE[wg]}" FontType="OpenTypeTrueType" WritingScript="0" FullName="{esc(fam)} {IDSTYLE[wg]}" '
                   f'FullNameNative="{esc(fam)} {IDSTYLE[wg]}" FontStyleNameNative="{IDSTYLE[wg]}" PlatformName="$ID/" Version="{F["ver"]}"/>')
        fx += f'<FontFamily Self="uFontFamily{fi}" Name="{esc(fam)}">{fs}</FontFamily>'
    files["Resources/Fonts.xml"] = HDR + f'<idPkg:Fonts {PKG}>{fx}</idPkg:Fonts>'
    ps = ""
    for name in used:
        s = STYLES[name]
        ps += (f'<ParagraphStyle Self="ParagraphStyle/{esc(name)}" Name="{esc(name)}" Imported="false" NextStyle="ParagraphStyle/{esc(name)}" '
               f'KeyboardShortcut="0 0" FontStyle="{IDSTYLE[s["wg"]]}" PointSize="{s["size"]:g}" Justification="{s["al"]}" FillColor="{_cself(s["col"])}" '
               f'Tracking="{s["tr"]}" Hyphenation="false" AppliedLanguage="$ID/Russian" MinimumWordSpacing="50" DesiredWordSpacing="100" MaximumWordSpacing="400" '
               f'LeftIndent="0" RightIndent="0" FirstLineIndent="0" SpaceBefore="0" SpaceAfter="0">'
               f'<Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn>'
               f'<PreviewColor type="enumeration">Nothing</PreviewColor><AppliedFont type="string">{esc(s["fam"])}</AppliedFont>'
               f'<Leading type="unit">{s["lead"]:g}</Leading></Properties></ParagraphStyle>')
    files["Resources/Styles.xml"] = HDR + f'''<idPkg:Styles {PKG}>
<RootCharacterStyleGroup Self="uCharGroup"><CharacterStyle Self="CharacterStyle/$ID/[No character style]" Imported="false" Name="$ID/[No character style]"/></RootCharacterStyleGroup>
<RootParagraphStyleGroup Self="uParaGroup">
<ParagraphStyle Self="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[No paragraph style]" Imported="false" NextStyle="ParagraphStyle/$ID/[No paragraph style]" KeyboardShortcut="0 0" FontStyle="Regular" PointSize="12" FillColor="Color/Black" AppliedLanguage="$ID/Russian"><Properties><AppliedFont type="string">Arial</AppliedFont><Leading type="enumeration">Auto</Leading></Properties></ParagraphStyle>
<ParagraphStyle Self="ParagraphStyle/$ID/NormalParagraphStyle" Name="$ID/NormalParagraphStyle" Imported="false" NextStyle="ParagraphStyle/$ID/NormalParagraphStyle" KeyboardShortcut="0 0"><Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor></Properties></ParagraphStyle>
{ps}
</RootParagraphStyleGroup>
<RootCellStyleGroup Self="uCellGroup"><CellStyle Self="CellStyle/$ID/[None]" AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[None]"/></RootCellStyleGroup>
<RootTableStyleGroup Self="uTableGroup"><TableStyle Self="TableStyle/$ID/[No table style]" Name="$ID/[No table style]"/><TableStyle Self="TableStyle/$ID/[Basic Table]" Name="$ID/[Basic Table]"><Properties><BasedOn type="string">$ID/[No table style]</BasedOn></Properties></TableStyle></RootTableStyleGroup>
<RootObjectStyleGroup Self="uObjGroup">
<ObjectStyle Self="ObjectStyle/$ID/[None]" Name="$ID/[None]" AppliedParagraphStyle="ParagraphStyle/$ID/[No paragraph style]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0"/>
<ObjectStyle Self="ObjectStyle/$ID/[Normal Graphics Frame]" Name="$ID/[Normal Graphics Frame]" AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0"><Properties><BasedOn type="object">ObjectStyle/$ID/[None]</BasedOn></Properties></ObjectStyle>
<ObjectStyle Self="ObjectStyle/$ID/[Normal Text Frame]" Name="$ID/[Normal Text Frame]" AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0"><Properties><BasedOn type="object">ObjectStyle/$ID/[None]</BasedOn></Properties></ObjectStyle>
</RootObjectStyleGroup>
</idPkg:Styles>'''
    psize = {(210.0, 297.0): "A4", (148.0, 210.0): "A5"}.get((W, H), "Custom")
    files["Resources/Preferences.xml"] = HDR + f'''<idPkg:Preferences {PKG}>
<DocumentPreference PageHeight="{PTH:.4f}" PageWidth="{PTW:.4f}" PagesPerDocument="{len(pages)}" FacingPages="{"true" if FACING else "false"}" DocumentBleedTopOffset="0" DocumentBleedBottomOffset="0" DocumentBleedInsideOrLeftOffset="0" DocumentBleedOutsideOrRightOffset="0" DocumentBleedUniformSize="true" AllowPageShuffle="true" OverprintBlack="true" PageBinding="LeftToRight" ColumnDirection="Horizontal" Intent="PrintIntent" PageOrientation="{"Portrait" if H >= W else "Landscape"}"><Properties><PageSize type="string">{psize}</PageSize></Properties></DocumentPreference>
{MARG}
<ViewPreference HorizontalMeasurementUnits="Millimeters" VerticalMeasurementUnits="Millimeters" RulerOrigin="{"SpineOrigin" if FACING else "PageOrigin"}" ShowRulers="true" ShowFrameEdges="true" CursorKeyIncrement="0.7087" GuideSnaptoZone="4" StrokeMeasurementUnits="Points" TypographicMeasurementUnits="Points" TextSizeMeasurementUnits="Points" PrintDialogMeasurementUnits="Millimeters" LineMeasurementUnits="Points" PointsPerInch="72"/>
<TextDefault FontStyle="Regular" PointSize="10" AppliedLanguage="$ID/Russian"><Properties><AppliedFont type="string">Arial</AppliedFont></Properties></TextDefault>
</idPkg:Preferences>'''
    files["XML/Tags.xml"] = HDR + f'<idPkg:Tags {PKG}><XMLTag Self="XMLTag/Root" Name="Root"><Properties><TagColor type="enumeration">LightBlue</TagColor></Properties></XMLTag></idPkg:Tags>'
    files["XML/BackingStory.xml"] = HDR + f'<idPkg:BackingStory {PKG}><XmlStory Self="uBackingStory" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n"><XMLElement Self="uRootXML" MarkupTag="XMLTag/Root"/><ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle"><CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"/></ParagraphStyleRange></XmlStory></idPkg:BackingStory>'
    files["META-INF/container.xml"] = HDR + '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="designmap.xml" media-type="text/xml"/></rootfiles></container>'
    srefs = "".join(f'<idPkg:Story src="Stories/Story_{s}.xml"/>' for s in stories)
    nsp = len(spreads_of(len(pages)))
    spreads = "".join(f'<idPkg:Spread src="Spreads/Spread_uSpread{i}.xml"/>' for i in range(1, nsp + 1))
    files["designmap.xml"] = HDR + '<?aid style="50" type="document" readerVersion="6.0" featureSet="257" product="8.0(370)" ?>\n' + (
        f'<Document xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="8.0" Self="d" '
        f'StoryList="{" ".join(stories)} uBackingStory" ZeroPoint="0 0" ActiveLayer="{LT}" '
        f'CMYKProfile="Coated FOGRA39 (ISO 12647-2:2004)" RGBProfile="sRGB IEC61966-2.1" SolidColorIntent="UseColorSettings" '
        f'AfterBlendingIntent="UseColorSettings" DefaultImageIntent="UseColorSettings" RGBPolicy="PreserveEmbeddedProfiles" '
        f'CMYKPolicy="CombinationOfPreserveAndSafeCmyk" AccurateLABSpots="false">'
        f'<idPkg:Graphic src="Resources/Graphic.xml"/><idPkg:Fonts src="Resources/Fonts.xml"/>'
        f'<idPkg:Styles src="Resources/Styles.xml"/><idPkg:Preferences src="Resources/Preferences.xml"/><idPkg:Tags src="XML/Tags.xml"/>'
        f'<Layer Self="{LG}" Name="Линии и рамки" Visible="true" Locked="false" IgnoreWrap="false" ShowGuides="true" LockGuides="false" UI="true" Expendable="true" Printable="true"><Properties><LayerColor type="enumeration">LightBlue</LayerColor></Properties></Layer>'
        f'<Layer Self="{LT}" Name="Текст" Visible="true" Locked="false" IgnoreWrap="false" ShowGuides="true" LockGuides="false" UI="true" Expendable="true" Printable="true"><Properties><LayerColor type="enumeration">Red</LayerColor></Properties></Layer>'
        f'<idPkg:MasterSpread src="MasterSpreads/MasterSpread_uMasterA.xml"/>{spreads}'
        f'<Section Self="uSection1" Length="{len(pages)}" Name="" ContinueNumbering="false" IncludeSectionPrefix="false" '
        f'PageNumberStyle="Arabic" PageStart="uPage1" SectionPrefix="" Marker="" PageNumberStart="1"/>'
        f'<idPkg:BackingStory src="XML/BackingStory.xml"/>{srefs}</Document>')
    if os.path.exists(path): os.remove(path)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/vnd.adobe.indesign-idml-package", compress_type=zipfile.ZIP_STORED)
        for name, data in files.items():
            z.writestr(name, data.encode("utf-8"), compress_type=zipfile.ZIP_DEFLATED)

# -*- coding: utf-8 -*-
"""Движок вёрстки журнала A5 (148×210), документ с разворотами (FacingPages).
Одна геометрия -> PDF (reportlab, Cambria встроена) + IDML (ручная сборка, проверенная структура).
Координаты — мм от левого верхнего угла СВОЕЙ страницы. y текста — БАЗОВАЯ линия.

API модуля страницы: функция build(P), где P — объект Page:
  P.style(name, size, weight="Regular"|"Bold"|"Italic"|"BoldItalic", align="L"|"C"|"R"|"J", lead=None, tracking=0)
      регистрирует абзацный стиль (одно имя = одни параметры во всём документе; повтор с другими значениями — ошибка).
      Готовые стили: "Текст" (10 Regular L), "Текст Ж" (10 Bold L), "Шапка" (8 Regular C), "Шапка Ж" (8 Bold C).
  P.T(x, base, text, st, size=None)   однострочный текст. x — левый край (L), центр (C) или правый край (R).
      Возвращает (x_правый, x_левый) реального текста.
  P.PARA(x, base, width, lines, st, lead=None, justify=True, bullet=None, indent=0.0)
      абзац из заданных строк (разбивка как в оригинале). В IDML это ОДИН текстовый фрейм с принудительными
      переносами строк; при justify=True все строки, кроме последней, растягиваются на ширину width.
      justify_last=True — растянуть и последнюю строку (IDML: FullyJustified), если в ней есть пробелы.
      bullet — символ маркера (например "*"), висит на x, текст строк начинается с x+indent.
      Возвращает базовую линию последней строки.
  P.CT(cx, y_top, y_bot, lines, st, lead=None)  несколько коротких строк по центру ячейки (каждая — отдельный фрейм).
  P.L(x1, y, x2, w=0.5) / P.V(x, y1, y2, w=0.5) / P.BOX(x1, y1, x2, y2, w=0.75) / P.UL(x1, base, x2, w=0.5)
  P.tw(text, st, size=None) — ширина текста в мм.
  P.TABLE(...) — настоящая таблица InDesign (один текстовый фрейм + одна Table), см. докстринг Page.TABLE.
  MARGINS / margin_box(left) — поля мастер-страницы (мм) и прямоугольник полосы набора левой/правой страницы.
"""
import os, zipfile
from xml.sax.saxutils import escape as esc
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
WEIGHTS = ("Regular", "Bold", "Italic", "BoldItalic")
FAMILY = "Cambria"
IDSTYLE = {"Regular": "Regular", "Bold": "Bold", "Italic": "Italic", "BoldItalic": "Bold Italic"}
PSNAME = {"Regular": "Cambria", "Bold": "Cambria-Bold", "Italic": "Cambria-Italic", "BoldItalic": "Cambria-BoldItalic"}
for wgt in WEIGHTS:
    pdfmetrics.registerFont(TTFont("C-" + wgt, f"{FD}/Cambria-{wgt}.ttf"))

MM = 72 / 25.4
W, H = 148.0, 210.0
FBO = 1.00          # первая базовая линия = верх фрейма + FBO*кегль (FixedHeight — не зависит от метрик шрифта)
LS = " "       # принудительный перенос строки InDesign

# Поля мастер-страницы (мм). Сняты со скана журнала (верх таблицы 17.3, низ 196.5, наружные края 14.0–14.3)
# и согласованы с остальными страницами: наружное 14.0 — титульные линии 14…134; внутреннее 12.0 — «Правила».
MARGINS = {"top": 17.3, "bottom": 13.5, "inside": 12.0, "outside": 14.0}
def margin_box(left):
    """(x1, y1, x2, y2) полосы набора: left=True — левая (чётная) страница, наружное поле слева."""
    m = MARGINS
    a, b = (m["outside"], m["inside"]) if left else (m["inside"], m["outside"])
    return (a, m["top"], W - b, H - m["bottom"])
CAP = 1365 / 2048   # высота прописных Cambria (OS/2 sCapHeight = yMax «H») в долях кегля

STYLES = {}
def _reg(name, size, weight, align, lead=None, tracking=0):
    v = (float(size), weight, {"L": "LeftAlign", "C": "CenterAlign", "R": "RightAlign", "J": "LeftJustified"}[align],
         float(lead) if lead else round(size * 1.2, 2), tracking)
    if weight not in WEIGHTS: raise ValueError(weight)
    if name in STYLES and STYLES[name] != v:
        raise ValueError(f"стиль «{name}» уже задан иначе: {STYLES[name]} != {v}")
    STYLES[name] = v
_reg("Текст", 10, "Regular", "L"); _reg("Текст Ж", 10, "Bold", "L")
_reg("Шапка", 8, "Regular", "C"); _reg("Шапка Ж", 8, "Bold", "C")

def _w(text, st, size=None):
    s, wg, _, _, tr = STYLES[st]; s = size or s
    return (pdfmetrics.stringWidth(text, "C-" + wg, s) + tr / 1000 * s * len(text)) / MM

def _rw(r, st):
    t, wg, sz, sh = r; s0, w0, _, _, tr = STYLES[st]
    return pdfmetrics.stringWidth(t, "C-" + (wg or w0), sz or s0) / MM

class Page:
    def __init__(self, name=""):
        self.items = []; self.name = name
    style = staticmethod(lambda name, size, weight="Regular", align="L", lead=None, tracking=0: _reg(name, size, weight, align, lead, tracking))
    def tw(self, text, st, size=None): return _w(text, st, size)
    def T(self, x, base, text, st, size=None):
        if st not in STYLES: raise KeyError(f"нет стиля «{st}»")
        al = STYLES[st][2]; w = _w(text, st, size)
        l = {"LeftAlign": x, "LeftJustified": x, "RightAlign": x - w, "CenterAlign": x - w / 2}[al]
        self.items.append(("text", l, base, [text], st, size, l + w + 2.0, False, None, 0.0, None))
        return l + w, l
    def PARA(self, x, base, width, lines, st, lead=None, justify=True, bullet=None, indent=0.0, justify_last=False):
        s = STYLES[st][0]; lead = lead or STYLES[st][3]
        if justify and justify_last: justify = "all"      # в кортеже: True | "all" | False (формат элемента не меняется)
        self.items.append(("text", x, base, list(lines), st, None, x + width, justify, bullet, indent, lead))
        return base + (len(lines) - 1) * lead / MM
    def CT(self, cx, y1, y2, lines, st, lead=None, size=None):
        s = size or STYLES[st][0]; lead = (lead or s * 1.15) / MM
        cap = 0.66 * s / MM
        b = (y1 + y2) / 2 - (lead * (len(lines) - 1) + cap) / 2 + cap
        for i, t in enumerate(lines): self.T(cx, b + i * lead, t, st, size)
    def R(self, x, base, runs, st):
        """Одна строка из кусков с разным начертанием/кеглем/смещением базовой (индексы):
        runs = [(текст, начертание|None, кегль|None, сдвиг_мм|None), ...]; сдвиг >0 — вверх (верхний индекс), <0 — вниз.
        Выключка — по стилю st (x — левый край / центр / правый край). Возвращает (x_правый, x_левый)."""
        if st not in STYLES: raise KeyError(f"нет стиля «{st}»")
        runs = [tuple(r) + (None,) * (4 - len(r)) for r in runs]
        w = sum(_rw(r, st) for r in runs); al = STYLES[st][2]
        l = {"LeftAlign": x, "LeftJustified": x, "RightAlign": x - w, "CenterAlign": x - w / 2}[al]
        self.items.append(("runs", l, base, runs, st, w))
        return l + w, l
    def TV(self, cx, cy, text, st, size=None):
        """Однострочный текст, повёрнутый на 90° (читается снизу вверх), центр строки в (cx, cy).
        В IDML — один повёрнутый текстовый фрейм."""
        if st not in STYLES: raise KeyError(f"нет стиля «{st}»")
        self.items.append(("rtext", cx, cy, text, st, size))
    def OVAL(self, cx, cy, rx, ry=None, w=0.5, fill=None, stroke=True):
        """Эллипс/круг. fill — доля чёрного 0…1 (0.3 = серый 30 %) или None."""
        self.items.append(("oval", cx, cy, rx, ry or rx, w, fill, stroke))
    def POLY(self, points, w=0.5, fill=None, closed=True, stroke=True):
        """Многоугольник/ломаная по точкам [(x,y),...]. fill — доля чёрного 0…1 или None."""
        self.items.append(("poly", [tuple(p) for p in points], w, fill, closed, stroke))
    def L(self, x1, y, x2, w=0.5): self.items.append(("line", x1, y, x2, y, w))
    def V(self, x, y1, y2, w=0.5): self.items.append(("line", x, y1, x, y2, w))
    def BOX(self, x1, y1, x2, y2, w=0.75): self.items.append(("rect", x1, y1, x2, y2, w))
    def UL(self, x1, base, x2, w=0.5): self.L(x1, base + 0.6, x2, w)
    def TABLE(self, x, y, cols, rows, cells, header_rows=0, outer=1.0, inner=0.5, hw=None, vw=None,
              inset=0.5, empty_style=None):
        """Настоящая таблица InDesign: ОДИН текстовый фрейм (нулевые отступы) ровно по сетке, в нём ОДНА Table.
        x, y      — левый верхний угол сетки (мм, координаты СВОЕЙ страницы). Таблица на разворот кладётся на
                    ЛЕВУЮ страницу, x+ширина может быть > 148: в IDML фрейм пересечёт корешок, в PDF таблица
                    рисуется на левой странице и со сдвигом −148 мм на следующей (правой), с обрезкой по краю листа.
        cols      — ширины колонок, мм (сумма = ширина фрейма); rows — высоты строк, мм (фиксированные:
                    MinimumHeight = SingleRowHeight, AutoGrow=false; сумма = высота фрейма, overset невозможен).
        cells     — ячейки: (кол, стр, текст, стиль[, опции]) или dict c/r/text/st/...; текст — список строк
                    (в IDML соединяются принудительным переносом U+2028), строка или None/[] — пустая ячейка.
                    Опции: cs/rs — ColumnSpan/RowSpan; h — выключка "C"|"L"|"R" (по умолч. — по стилю);
                    v — по вертикали "C"|"T"|"B" (по умолч. "C"; первая базовая = высота прописных, CapHeight,
                    низ блока = последняя базовая — как в InDesign); ins — отступы ячейки (верх, лево, низ, право) мм
                    или одно число (по умолч. inset). Незаданные позиции сетки — пустые ячейки стиля empty_style.
        header_rows — HeaderRowCount (первые строки — строки заголовка, повторяются при разрыве таблицы).
        Толщины граней (pt): внешняя рамка outer, внутренние inner; hw — {номер горизонтали: pt} или
                    функция (i, кол) -> pt для горизонтали i (0 — верх, len(rows) — низ) над колонкой «кол»;
                    vw — {номер вертикали: pt} или функция (j, стр) -> pt. 0 — без линии. Внутри объединённых
                    ячеек граней нет. Возвращает {"xs": [...], "ys": [...]} — координаты линий сетки, мм."""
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
            t = d.get("text"); d["text"] = [] if not t else ([t] if isinstance(t, str) else list(t))
            if d["st"] not in STYLES: raise KeyError(f"нет стиля «{d['st']}»")
            d.setdefault("h", {"LeftAlign": "L", "LeftJustified": "L", "CenterAlign": "C", "RightAlign": "R"}[STYLES[d["st"]][2]])
            d["ins"] = ins4(d.get("ins", inset))
            for r in range(d["r"], d["r"] + d["rs"]):
                for c in range(d["c"], d["c"] + d["cs"]):
                    if own[r][c] is not None: raise ValueError(f"ячейка {c}:{r} занята дважды")
                    own[r][c] = len(out)
            out.append(d)
        est = empty_style or "$ID/NormalParagraphStyle"
        for r in range(nr):
            for c in range(nc):
                if own[r][c] is None:
                    own[r][c] = len(out)
                    out.append({"c": c, "r": r, "cs": 1, "rs": 1, "text": [], "st": est, "h": "C", "v": "C", "ins": ins4(inset)})
        def wfun(spec, n):
            if callable(spec): return spec
            spec = spec or {}
            return lambda i, k: spec.get(i, outer if i in (0, n) else inner)
        fh, fv = wfun(hw, nr), wfun(vw, nc)
        # грань существует только на границе ячеек (внутри объединения — None)
        Hg = [[(fh(i, c) if (i in (0, nr) or own[i - 1][c] != own[i][c]) else None) for c in range(nc)] for i in range(nr + 1)]
        Vg = [[(fv(j, r) if (j in (0, nc) or own[r][j - 1] != own[r][j]) else None) for r in range(nr)] for j in range(nc + 1)]
        for d in out:   # у одной ячейки грань одной толщины
            c, r, cs, rs = d["c"], d["r"], d["cs"], d["rs"]
            for nm, seg in (("верх", [Hg[r][k] for k in range(c, c + cs)]), ("низ", [Hg[r + rs][k] for k in range(c, c + cs)]),
                            ("лево", [Vg[c][k] for k in range(r, r + rs)]), ("право", [Vg[c + cs][k] for k in range(r, r + rs)])):
                if len(set(seg)) != 1: raise ValueError(f"ячейка {c}:{r}: грань «{nm}» разной толщины {seg}")
            d["edges"] = (Hg[r][c], Vg[c][r], Hg[r + rs][c], Vg[c + cs][r])   # верх, лево, низ, право
        it = ("table", x, y, cols, rows, out, Hg, Vg, header_rows, est, xs, ys)
        for d, lines in table_layout(it):   # строки должны помещаться в ячейку (иначе InDesign перенесёт иначе)
            x1, y1, x2, y2 = _cell_box(it, d)
            for t, xl, b, st in lines:
                w = _w(t, st)
                if w > x2 - x1 + 1e-6: raise ValueError(f"ячейка {d['c']}:{d['r']}: «{t}» шире ячейки ({w:.2f} > {x2 - x1:.2f} мм)")
            if lines and (lines[0][2] - CAP * STYLES[lines[0][3]][0] / MM < y1 - 1e-6 or lines[-1][2] > y2 + 1e-6):
                raise ValueError(f"ячейка {d['c']}:{d['r']}: текст не помещается по высоте")
        self.items.append(it)
        return {"xs": xs, "ys": ys}

# ---------------- геометрия строк (общая для PDF и проверок) ----------------
def line_layout(it):
    """-> список (x_start, base, [(слово/текст, x)]) с учётом выключки и маркера."""
    _, x, base, lines, st, size, xr, justify, bullet, indent, lead = it
    s, wg, al, ld, tr = STYLES[st]; s = size or s; lead = (lead or ld) / MM
    fn = "C-" + wg
    out = []
    x0 = x + indent
    width = xr - x0
    for i, t in enumerate(lines):
        b = base + i * lead
        last = i == len(lines) - 1
        if justify and (not last or justify == "all") and " " in t.strip():
            words = t.split(" ")
            ww = [pdfmetrics.stringWidth(w_, fn, s) / MM for w_ in words]
            gap = (width - sum(ww)) / (len(words) - 1)
            pos, cx = [], x0
            for w_, wl in zip(words, ww): pos.append((w_, cx)); cx += wl + gap
            out.append((b, pos))
        else:
            if al == "CenterAlign": pass
            out.append((b, [(t, x0)]))
    return out

# ---------------- таблицы: геометрия ячеек, строк и линий (общая для PDF и проверок) ----------------
def _cell_box(it, d):
    """область текста ячейки (с учётом отступов), мм"""
    xs, ys = it[10], it[11]; t, l, b, r = d["ins"]
    return (xs[d["c"]] + l, ys[d["r"]] + t, xs[d["c"] + d["cs"]] - r, ys[d["r"] + d["rs"]] - b)

def table_layout(it):
    """-> [(ячейка, [(строка, x_левый, базовая, стиль)])]. По вертикали: блок от высоты прописных первой строки
    до базовой последней (FirstBaselineOffset=CapHeight), выключка T/C/B внутри области ячейки."""
    res = []
    for d in it[5]:
        if not d["text"]: res.append((d, [])); continue
        st = d["st"]; s, wg, al, ld, tr = STYLES[st]
        x1, y1, x2, y2 = _cell_box(it, d)
        cap = CAP * s / MM; lead = ld / MM
        blk = cap + (len(d["text"]) - 1) * lead
        top = {"T": y1, "C": (y1 + y2) / 2 - blk / 2, "B": y2 - blk}[d["v"]]
        lines = []
        for i, t in enumerate(d["text"]):
            w = _w(t, st)
            xl = {"L": x1, "C": (x1 + x2) / 2 - w / 2, "R": x2 - w}[d["h"]]
            lines.append((t, xl, top + cap + i * lead, st))
        res.append((d, lines))
    return res

def table_strokes(it, dx=0.0):
    """линии таблицы на листе со сдвигом dx (мм): [(x1, y1, x2, y2, pt)]; концы выступают на полтолщины
    (как скошенные/квадратные концы), но по краю листа (корешок) обрезаются ровно по 0 / W."""
    _, x, y, cols, rows, cells, Hg, Vg = it[:8]; xs, ys = it[10], it[11]
    res = []
    def runs(seq):
        k = 0
        while k < len(seq):
            w = seq[k]; j = k
            while j + 1 < len(seq) and seq[j + 1] == w: j += 1
            if w: yield k, j + 1, w
            k = j + 1
    for i, seq in enumerate(Hg):
        for a, b, w in runs(seq):
            e = w / MM / 2; x1, x2 = xs[a] + dx - e, xs[b] + dx + e
            x1, x2 = max(x1, 0.0), min(x2, W)
            if x2 > x1 + 1e-6: res.append((x1, ys[i], x2, ys[i], w))
    for j, seq in enumerate(Vg):
        xv = xs[j] + dx
        for a, b, w in runs(seq):
            e = w / MM / 2
            if -e < xv < W + e: res.append((xv, ys[a] - e, xv, ys[b] + e, w))
    return res

def _table_spill(pages, i):
    """таблицы предыдущей (левой) страницы, заходящие на страницу i (правую) через корешок"""
    if i == 0 or (i + 1) % 2 == 0: return []
    return [t for t in pages[i - 1].items if t[0] == "table" and t[10][-1] > W + 1e-6]

# ---------------- PDF ----------------
def build_pdf(pages, path, title):
    c = canvas.Canvas(path, pagesize=(W * MM, H * MM), initialFontName="C-Regular", initialFontSize=10)
    c.setTitle(title)
    Y = lambda y: (H - y) * MM
    def table(it, dx):
        c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineCap(0)
        for x1, y1, x2, y2, w in table_strokes(it, dx):
            c.setLineWidth(w); c.line(x1 * MM, Y(y1), x2 * MM, Y(y2))
        c.setFillColorCMYK(0, 0, 0, 1)
        for d, lines in table_layout(it):
            xs = it[10]
            if not lines or not (0 <= (xs[d["c"]] + xs[d["c"] + d["cs"]]) / 2 + dx <= W): continue
            for t, xl, b, st in lines:
                c.setFont("C-" + STYLES[st][1], STYLES[st][0]); c.drawString((xl + dx) * MM, Y(b), t)
    for pi, P in enumerate(pages):
        for it in _table_spill(pages, pi): table(it, -W)
        for it in P.items:
            k = it[0]
            if k == "table": table(it, 0.0)
            elif k == "line":
                c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineWidth(it[5]); c.setLineCap(2)
                c.line(it[1] * MM, Y(it[2]), it[3] * MM, Y(it[4]))
            elif k == "rect":
                c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineWidth(it[5]); c.setLineJoin(0)
                c.rect(it[1] * MM, Y(it[4]), (it[3] - it[1]) * MM, (it[4] - it[2]) * MM, stroke=1, fill=0)
            elif k == "runs":
                _, xx, b, runs, st, _w0 = it; s0, w0 = STYLES[st][0], STYLES[st][1]
                c.setFillColorCMYK(0, 0, 0, 1)
                for t, wg, sz, sh in runs:
                    c.setFont("C-" + (wg or w0), sz or s0); c.drawString(xx * MM, Y(b - (sh or 0)), t)
                    xx += _rw((t, wg, sz, sh), st)
            elif k == "rtext":
                _, cx, cy, t, st, size = it; s0, wg = STYLES[st][0], STYLES[st][1]; s0 = size or s0
                wt = pdfmetrics.stringWidth(t, "C-" + wg, s0); cap = 0.66 * s0
                c.saveState(); c.translate(cx * MM, Y(cy)); c.rotate(90)
                c.setFillColorCMYK(0, 0, 0, 1); c.setFont("C-" + wg, s0); c.drawString(-wt / 2, -cap / 2, t)
                c.restoreState()
            elif k == "oval":
                _, cx, cy, rx, ry, w, fill, stroke = it
                c.setLineWidth(w); c.setStrokeColorCMYK(0, 0, 0, 1)
                if fill is not None: c.setFillColorCMYK(0, 0, 0, fill)
                c.ellipse((cx - rx) * MM, Y(cy + ry), (cx + rx) * MM, Y(cy - ry), stroke=1 if stroke else 0, fill=1 if fill is not None else 0)
            elif k == "poly":
                _, pts, w, fill, closed, stroke = it
                c.setLineWidth(w); c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineJoin(0)
                if fill is not None: c.setFillColorCMYK(0, 0, 0, fill)
                p = c.beginPath(); p.moveTo(pts[0][0] * MM, Y(pts[0][1]))
                for x_, y_ in pts[1:]: p.lineTo(x_ * MM, Y(y_))
                if closed: p.close()
                c.drawPath(p, stroke=1 if stroke else 0, fill=1 if (fill is not None and closed) else 0)
            elif k == "text":
                st, size = it[4], it[5]; s, wg, al, ld, tr = STYLES[st]; s = size or s
                c.setFillColorCMYK(0, 0, 0, 1); c.setFont("C-" + wg, s)
                if it[8]:
                    c.drawString(it[1] * MM, Y(it[2]), it[8])
                for b, words in line_layout(it):
                    for w_, xx in words:
                        if tr:
                            t = c.beginText(xx * MM, Y(b)); t.setFont("C-" + wg, s); t.setCharSpace(tr / 1000 * s); t.textOut(w_); c.drawText(t)
                        else:
                            c.drawString(xx * MM, Y(b), w_)
        c.showPage()
    c.save()

# ---------------- IDML ----------------
PTW, PTH = W * MM, H * MM
def spreads_of(n):
    sp = [[1]]; p = 2
    while p <= n:
        sp.append([p, p + 1] if p + 1 <= n else [p]); p += 2
    return sp

def _idml_table(it, tid):
    """<Table> по спецификации IDML: Row/Column, затем Cell (Name="кол:стр"; позиции, накрытые объединением, не пишутся)."""
    _, x, y, cols, rows, cells, Hg, Vg, hdr, est = it[:10]
    nc, nr = len(cols), len(rows)
    BL, SOL = "Color/Black", "StrokeStyle/$ID/Solid"
    def border(name, seq):
        s = set(seq)
        if len(s) != 1 or None in s: return ""
        w = s.pop()
        return f' {name}BorderStrokeWeight="{w}" {name}BorderStrokeColor="{BL if w else "Swatch/None"}" {name}BorderStrokeType="{SOL}" {name}BorderStrokeTint="100"'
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
        for nm, w in zip(("Top", "Left", "Bottom", "Right"), d["edges"]):
            w = w or 0
            e += (f' {nm}EdgeStrokeWeight="{w}" {nm}EdgeStrokeColor="{BL if w else "Swatch/None"}" '
                  f'{nm}EdgeStrokeType="{SOL}" {nm}EdgeStrokeTint="100"')
        st = d["st"]
        j = "" if st.startswith("$ID/") or HJ[d["h"]] == STYLES[st][2] else f' Justification="{HJ[d["h"]]}"'
        cont = f'<Content>{esc(LS.join(d["text"])).replace(LS, "&#x2028;")}</Content>' if d["text"] else ""
        t += (f'<Cell Self="{tid}i{d["c"]}i{d["r"]}" Name="{d["c"]}:{d["r"]}" RowSpan="{d["rs"]}" ColumnSpan="{d["cs"]}" '
              f'AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" VerticalJustification="{VJ[d["v"]]}" '
              f'FirstBaselineOffset="CapHeight" ClipContentToCell="false" '
              f'TextTopInset="{ti:.4f}" TextLeftInset="{li:.4f}" TextBottomInset="{bi:.4f}" TextRightInset="{ri:.4f}"{e}>'
              f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(st)}"{j}>'
              f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{cont}</CharacterStyleRange>'
              f'</ParagraphStyleRange></Cell>')
    return t + '</Table>'

def build_idml(pages, path):
    used = {it[4] for P in pages for it in P.items if it[0] in ("text", "runs", "rtext")}   # в IDML только реально применённые стили
    used |= {d["st"] for P in pages for it in P.items if it[0] == "table" for d in it[5]}
    used = sorted(u for u in used if not u.startswith("$ID/"))
    files, stories, n = {}, [], 0
    LG, LT = "uLayerGraphic", "uLayerText"
    HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    PKG = 'xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="8.0"'
    m = MARGINS   # Left = внутреннее, Right = наружное (документ с разворотами)
    MARG = (f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{m["top"]*MM:.4f}" Bottom="{m["bottom"]*MM:.4f}" '
            f'Left="{m["inside"]*MM:.4f}" Right="{m["outside"]*MM:.4f}" ColumnDirection="Horizontal" '
            f'ColumnsPositions="0 {(W - m["inside"] - m["outside"])*MM:.4f}"/>')
    GB = f"0 0 {PTH:.4f} {PTW:.4f}"
    def page_xml(self_id, name, left, master):
        tx = -PTW if left else 0.0
        return (f'<Page Self="{self_id}" Name="{name}" AppliedMaster="{master}" OverrideList="" TabOrder="" '
                f'GeometricBounds="{GB}" ItemTransform="1 0 0 1 {tx:.4f} {-PTH/2:.4f}" MasterPageTransform="1 0 0 1 0 0">{MARG}</Page>')
    for si, spr in enumerate(spreads_of(len(pages)), 1):
        body, pxml = [], []
        for pnum in spr:
            left = pnum % 2 == 0
            dx = -W if left else 0.0
            S = lambda x, y: f"{(x + dx) * MM:.4f} {y * MM - PTH / 2:.4f}"
            def ppa(points, closed=True):
                s = "".join(f'<PathPointType Anchor="{S(*p)}" LeftDirection="{S(*p)}" RightDirection="{S(*p)}"/>' for p in points)
                return (f'<Properties><PathGeometry><GeometryPathType PathOpen="{"false" if closed else "true"}">'
                        f'<PathPointArray>{s}</PathPointArray></GeometryPathType></PathGeometry></Properties>')
            pxml.append(page_xml(f"uPage{pnum}", str(pnum), left, "uMasterA"))
            for it in pages[pnum - 1].items:
                n += 1; k = it[0]
                if k == "table":
                    sid, fid, tid = f"uStory{n}", f"uTF{n}", f"uTable{n}"
                    xs, ys = it[10], it[11]
                    body.append(
                        f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                        f'ItemLayer="{LT}" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                        f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                        f'{ppa([(xs[0], ys[0]), (xs[0], ys[-1]), (xs[-1], ys[-1]), (xs[-1], ys[0])])}'
                        f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="AscentOffset" '
                        f'VerticalJustification="TopAlign" AutoSizingType="Off">'
                        f'<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
                        f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference></TextFrame>')
                    stories.append(sid)
                    files[f"Stories/Story_{sid}.xml"] = (
                        HDR + f'<idPkg:Story {PKG}><Story Self="{sid}" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
                        f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
                        f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
                        f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/$ID/NormalParagraphStyle">'
                        f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{_idml_table(it, tid)}'
                        f'</CharacterStyleRange></ParagraphStyleRange></Story></idPkg:Story>')
                elif k == "line":
                    body.append(f'<GraphicLine Self="uLine{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" '
                                f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="Color/Black" '
                                f'StrokeWeight="{it[5]}" StrokeType="StrokeStyle/$ID/Solid" EndCap="ProjectingEndCap">'
                                f'{ppa([(it[1], it[2]), (it[3], it[4])], closed=False)}</GraphicLine>')
                elif k == "rect":
                    x1, y1, x2, y2 = it[1:5]
                    body.append(f'<Rectangle Self="uRect{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" ContentType="Unassigned" '
                                f'AppliedObjectStyle="ObjectStyle/$ID/[None]" FillColor="Swatch/None" StrokeColor="Color/Black" '
                                f'StrokeWeight="{it[5]}" StrokeType="StrokeStyle/$ID/Solid">'
                                f'{ppa([(x1, y1), (x1, y2), (x2, y2), (x2, y1)])}</Rectangle>')
                elif k == "rtext":
                    _, cx, cy, t, st, size = it; s0, wg, al = STYLES[st][0], STYLES[st][1], STYLES[st][2]; s0 = size or s0
                    wt = pdfmetrics.stringWidth(t, "C-" + wg, s0); cap = 0.66 * s0
                    # локальные координаты (pt): ось u — вдоль строки, v — вниз; базовая v = cap/2
                    u1, u2 = -wt / 2 - 1.5, wt / 2 + 1.5
                    v1, v2 = cap / 2 - FBO * s0, cap / 2 + 0.6 * s0
                    loc = [(u1, v1), (u1, v2), (u2, v2), (u2, v1)]
                    pp = "".join(f'<PathPointType Anchor="{u:.4f} {v:.4f}" LeftDirection="{u:.4f} {v:.4f}" RightDirection="{u:.4f} {v:.4f}"/>' for u, v in loc)
                    tx, ty = (cx + dx) * MM, cy * MM - PTH / 2
                    sid, fid = f"uStory{n}", f"uTF{n}"
                    body.append(
                        f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                        f'ItemLayer="{LT}" ItemTransform="0 -1 1 0 {tx:.4f} {ty:.4f}" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                        f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                        f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray></GeometryPathType></PathGeometry></Properties>'
                        f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="FixedHeight" MinimumFirstBaselineOffset="{FBO * s0:.3f}" '
                        f'VerticalJustification="TopAlign" AutoSizingType="Off">'
                        f'<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
                        f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference></TextFrame>')
                    cattr = f' PointSize="{size}"' if size else ""
                    stories.append(sid)
                    files[f"Stories/Story_{sid}.xml"] = (
                        HDR + f'<idPkg:Story {PKG}><Story Self="{sid}" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
                        f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
                        f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
                        f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{st}" Justification="CenterAlign">'
                        f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{cattr}><Content>{esc(t)}</Content>'
                        f'</CharacterStyleRange></ParagraphStyleRange></Story></idPkg:Story>')
                elif k in ("oval", "poly"):
                    if k == "oval":
                        _, cx, cy, rx, ry, w, fill, stroke = it
                        kk = 0.5522847
                        pts = [((cx - rx, cy), (cx - rx, cy + ry * kk), (cx - rx, cy - ry * kk)),
                               ((cx, cy - ry), (cx - rx * kk, cy - ry), (cx + rx * kk, cy - ry)),
                               ((cx + rx, cy), (cx + rx, cy - ry * kk), (cx + rx, cy + ry * kk)),
                               ((cx, cy + ry), (cx + rx * kk, cy + ry), (cx - rx * kk, cy + ry))]
                        geo = "".join(f'<PathPointType Anchor="{S(*a)}" LeftDirection="{S(*l_)}" RightDirection="{S(*r_)}"/>' for a, l_, r_ in pts)
                        props = f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{geo}</PathPointArray></GeometryPathType></PathGeometry></Properties>'
                        tag = "Oval"; closed = True
                    else:
                        _, ptsl, w, fill, closed, stroke = it
                        props = ppa(ptsl, closed=closed); tag = "Polygon" if closed else "GraphicLine"
                    fillattr = f'FillColor="Color/Black" FillTint="{round(fill * 100, 1)}"' if (fill is not None and closed) else 'FillColor="Swatch/None"'
                    strokeattr = f'StrokeColor="Color/Black" StrokeWeight="{w}" StrokeType="StrokeStyle/$ID/Solid"' if stroke else 'StrokeColor="Swatch/None" StrokeWeight="0"'
                    body.append(f'<{tag} Self="u{tag}{n}" ItemLayer="{LG}" ItemTransform="1 0 0 1 0 0" '
                                f'AppliedObjectStyle="ObjectStyle/$ID/[None]" {fillattr} {strokeattr}>{props}</{tag}>')
                elif k == "runs":
                    _, x, base, runs, st, wtot = it
                    s0, w0, al, ld, tr = STYLES[st]
                    smax = max((r[2] or s0) for r in runs)
                    up = max([0] + [(r[3] or 0) for r in runs]); dn = max([0] + [-(r[3] or 0) for r in runs])
                    l, xr = x - (1.0 if al != "LeftAlign" else 0), x + wtot + 2.0
                    top = base - FBO * smax / MM - up
                    bot = base + smax * 0.6 / MM + dn
                    sid, fid = f"uStory{n}", f"uTF{n}"
                    body.append(
                        f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                        f'ItemLayer="{LT}" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                        f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                        f'{ppa([(l, top), (l, bot), (xr, bot), (xr, top)])}'
                        f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="FixedHeight" MinimumFirstBaselineOffset="{(base - top) * MM:.3f}" '
                        f'VerticalJustification="TopAlign" AutoSizingType="Off">'
                        f'<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
                        f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference></TextFrame>')
                    csr = ""
                    for t, wg, sz, sh in runs:
                        a = (f' FontStyle="{IDSTYLE[wg]}"' if wg else "") + (f' PointSize="{sz}"' if sz else "") + (f' BaselineShift="{sh * MM:.3f}"' if sh else "")
                        csr += f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{a}><Content>{esc(t)}</Content></CharacterStyleRange>'
                    j = ' Justification="LeftAlign"' if al == "LeftJustified" else ""
                    stories.append(sid)
                    files[f"Stories/Story_{sid}.xml"] = (
                        HDR + f'<idPkg:Story {PKG}><Story Self="{sid}" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
                        f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
                        f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
                        f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{st}"{j}>{csr}</ParagraphStyleRange></Story></idPkg:Story>')
                elif k == "text":
                    _, x, base, lines, st, size, xr, justify, bullet, indent, lead = it
                    s, wg, al, ld, tr = STYLES[st]; s2 = size or s; lead = lead or ld
                    multi = len(lines) > 1 or bullet
                    l = x
                    if not multi and al == "CenterAlign":   # однострочный центр: фрейм симметричен вокруг центра
                        wtxt = _w(lines[0], st, size); cx = x + wtxt / 2; l, xr = cx - wtxt / 2 - 1.5, cx + wtxt / 2 + 1.5
                    elif not multi and al == "RightAlign":
                        wtxt = _w(lines[0], st, size); l, xr = x - 2.0, x + wtxt
                    elif not multi:
                        xr = x + _w(lines[0], st, size) + 2.0
                    top = base - FBO * s2 / MM
                    bot = base + (len(lines) - 1) * lead / MM + s2 * 0.6 / MM
                    sid, fid = f"uStory{n}", f"uTF{n}"
                    body.append(
                        f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
                        f'ItemLayer="{LT}" ItemTransform="1 0 0 1 0 0" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" '
                        f'FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
                        f'{ppa([(l, top), (l, bot), (xr, bot), (xr, top)])}'
                        f'<TextFramePreference TextColumnCount="1" FirstBaselineOffset="FixedHeight" MinimumFirstBaselineOffset="{FBO * s2:.3f}" '
                        f'VerticalJustification="TopAlign" AutoSizingType="Off">'
                        f'<Properties><InsetSpacing type="list"><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
                        f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference></TextFrame>')
                    para_attrs = ""
                    if multi:
                        j = "FullyJustified" if justify == "all" else "LeftJustified" if justify else ("LeftAlign" if al == "LeftJustified" else al)
                        para_attrs += f' Justification="{j}"'
                        if lead != ld: para_attrs += f' Leading="{lead}"'
                        if bullet or indent:
                            para_attrs += f' LeftIndent="{indent * MM:.3f}" FirstLineIndent="{-indent * MM:.3f}"'
                    elif al == "LeftJustified":
                        para_attrs += ' Justification="LeftAlign"'
                    content = LS.join(lines)
                    if bullet: content = bullet + "\t" + content
                    tabs = (f'<Properties><TabList type="list"><ListItem type="record"><Alignment type="enumeration">LeftAlign</Alignment>'
                            f'<AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string"></Leader>'
                            f'<Position type="unit">{indent * MM:.3f}</Position></ListItem></TabList></Properties>') if bullet else ""
                    cattr = f' PointSize="{size}"' if size else ""
                    stories.append(sid)
                    # Принудительный перенос строки InDesign — символ U+2028 внутри Content (<Br/> был бы концом абзаца)
                    cont = esc(content).replace(LS, "&#x2028;")
                    files[f"Stories/Story_{sid}.xml"] = (
                        HDR + f'<idPkg:Story {PKG}><Story Self="{sid}" AppliedTOCStyle="n" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
                        f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
                        f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
                        f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{st}"{para_attrs}>{tabs}'
                        f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{cattr}><Content>{cont}</Content>'
                        f'</CharacterStyleRange></ParagraphStyleRange></Story></idPkg:Story>')
        files[f"Spreads/Spread_uSpread{si}.xml"] = (
            HDR + f'<idPkg:Spread {PKG}><Spread Self="uSpread{si}" PageCount="{len(spr)}" BindingLocation="{1 if spr[0] % 2 == 0 else 0}" '
            f'AllowPageShuffle="true" ItemTransform="1 0 0 1 0 0" ShowMasterItems="true" FlattenerOverride="Default">'
            + "".join(pxml) + "".join(body) + '</Spread></idPkg:Spread>')

    files["MasterSpreads/MasterSpread_uMasterA.xml"] = (
        HDR + f'<idPkg:MasterSpread {PKG}><MasterSpread Self="uMasterA" Name="A-Шаблон" NamePrefix="A" BaseName="Шаблон" '
        f'ShowMasterItems="true" PageCount="2" OverriddenPageItemProps="" PrimaryTextFrame="n" ItemTransform="1 0 0 1 0 0">'
        + page_xml("uMasterPageL", "A", True, "n") + page_xml("uMasterPageR", "A", False, "n") +
        '</MasterSpread></idPkg:MasterSpread>')
    files["Resources/Graphic.xml"] = HDR + f'''<idPkg:Graphic {PKG}>
<Color Self="Color/Black" Model="Process" Space="CMYK" ColorValue="0 0 0 100" ColorOverride="Specialblack" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Black" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Color Self="Color/Paper" Model="Process" Space="CMYK" ColorValue="0 0 0 0" ColorOverride="Specialpaper" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Paper" ColorEditable="true" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Color Self="Color/Registration" Model="Registration" Space="CMYK" ColorValue="100 100 100 100" ColorOverride="Specialregistration" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="Registration" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<Swatch Self="Swatch/None" Name="None" ColorEditable="false" ColorRemovable="false" Visible="true" SwatchCreatorID="7937"/>
<StrokeStyle Self="StrokeStyle/$ID/Solid" Name="$ID/Solid"/>
</idPkg:Graphic>'''
    fonts = "".join(
        f'<Font Self="uFont_{wg}" FontFamily="{FAMILY}" Name="{FAMILY} {IDSTYLE[wg]}" PostScriptName="{PSNAME[wg]}" Status="Installed" '
        f'FontStyleName="{IDSTYLE[wg]}" FontType="OpenTypeTrueType" WritingScript="0" FullName="{FAMILY} {IDSTYLE[wg]}" '
        f'FullNameNative="{FAMILY} {IDSTYLE[wg]}" FontStyleNameNative="{IDSTYLE[wg]}" PlatformName="$ID/" Version="Version 6.99"/>'
        for wg in WEIGHTS)
    files["Resources/Fonts.xml"] = HDR + f'<idPkg:Fonts {PKG}><FontFamily Self="uFontFamily" Name="{FAMILY}">{fonts}</FontFamily></idPkg:Fonts>'
    ps = ""
    for name in used:
        size, wg, al, lead, tr = STYLES[name]
        ps += (f'<ParagraphStyle Self="ParagraphStyle/{esc(name)}" Name="{esc(name)}" Imported="false" NextStyle="ParagraphStyle/{esc(name)}" '
               f'KeyboardShortcut="0 0" FontStyle="{IDSTYLE[wg]}" PointSize="{size}" Justification="{al}" FillColor="Color/Black" '
               f'Tracking="{tr}" Hyphenation="false" AppliedLanguage="$ID/Russian" MinimumWordSpacing="50" DesiredWordSpacing="100" MaximumWordSpacing="400">'
               f'<Properties><BasedOn type="string">$ID/[No paragraph style]</BasedOn>'
               f'<PreviewColor type="enumeration">Nothing</PreviewColor><AppliedFont type="string">{FAMILY}</AppliedFont>'
               f'<Leading type="unit">{lead}</Leading></Properties></ParagraphStyle>')
    files["Resources/Styles.xml"] = HDR + f'''<idPkg:Styles {PKG}>
<RootCharacterStyleGroup Self="uCharGroup"><CharacterStyle Self="CharacterStyle/$ID/[No character style]" Imported="false" Name="$ID/[No character style]"/></RootCharacterStyleGroup>
<RootParagraphStyleGroup Self="uParaGroup">
<ParagraphStyle Self="ParagraphStyle/$ID/[No paragraph style]" Name="$ID/[No paragraph style]" Imported="false" NextStyle="ParagraphStyle/$ID/[No paragraph style]" KeyboardShortcut="0 0" FontStyle="Regular" PointSize="12" FillColor="Color/Black" AppliedLanguage="$ID/Russian"><Properties><AppliedFont type="string">{FAMILY}</AppliedFont><Leading type="enumeration">Auto</Leading></Properties></ParagraphStyle>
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
    files["Resources/Preferences.xml"] = HDR + f'''<idPkg:Preferences {PKG}>
<DocumentPreference PageHeight="{PTH:.4f}" PageWidth="{PTW:.4f}" PagesPerDocument="{len(pages)}" FacingPages="true" DocumentBleedTopOffset="0" DocumentBleedBottomOffset="0" DocumentBleedInsideOrLeftOffset="0" DocumentBleedOutsideOrRightOffset="0" DocumentBleedUniformSize="true" AllowPageShuffle="true" OverprintBlack="true" PageBinding="LeftToRight" ColumnDirection="Horizontal" Intent="PrintIntent" PageOrientation="Portrait"><Properties><PageSize type="string">A5</PageSize></Properties></DocumentPreference>
{MARG}
<ViewPreference HorizontalMeasurementUnits="Millimeters" VerticalMeasurementUnits="Millimeters" RulerOrigin="SpineOrigin" ShowRulers="true" ShowFrameEdges="true" CursorKeyIncrement="0.7087" GuideSnaptoZone="4" StrokeMeasurementUnits="Points" TypographicMeasurementUnits="Points" TextSizeMeasurementUnits="Points" PrintDialogMeasurementUnits="Millimeters" LineMeasurementUnits="Points" PointsPerInch="72"/>
<TextDefault FontStyle="Regular" PointSize="10" AppliedLanguage="$ID/Russian"><Properties><AppliedFont type="string">{FAMILY}</AppliedFont></Properties></TextDefault>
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

# -*- coding: utf-8 -*-
"""Сборка документа по спецификации: python3 -I build.py [spec|spec_test] -> out/<имя>.pdf, out/<имя>.idml, render/<имя>_pN.png

Формат spec-модуля (все размеры — мм, кегли — pt):
  NAME   = "Tablicy"                       — имя выходных файлов (по умолч.: Tablicy для spec, иначе имя модуля)
  TITLE  = "…"                             — заголовок PDF
  PAGE   = dict(W=210, H=297, facing=False, margins=dict(top=, bottom=, left=, right=))
  SCALE  = мм/px скриншота (справочно)
  COLORS = {"Синий заголовок": "#1F3864" | (c, m, y, k)}
  DEFAULT = dict(font="Arial", size=8, wg="Regular", color="Black", lead=None)   — умолчания для ячеек/абзацев
  ELEMENTS = [ ... сверху вниз ... ]; элемент:
    dict(kind="table", y=… | gap=…, x=None (= левое поле), cols=[…], rows=[…], cells=[…],
         outer=0.5, inner=0.5, hw=None, vw=None, inset=0.5 | (t,l,b,r), stroke_color="Black", header_rows=0, page=1)
       ячейка: dict(c, r, cs=1, rs=1, text=[строки], font, size, wg, color, h="C", v="C", ul=False, lead,
                    fill=None, e={"t"|"l"|"b"|"r": pt | (pt, цвет)}, ins=…)
       строка: str | [кусок, …]; кусок: str | (текст, wg) | {"t": текст, "wg":…, "color":…, "ul":True, "size":…}
    dict(kind="para", lines=[строки], top=… (верх прописных первой строки) | base=… | gap=…,
         x=None (= левое поле), width=None (= полоса набора), align="L"|"C"|"R", font, size, wg, color, lead, page=1)
  y — абсолютный (мм от верха листа); gap — отступ от низа предыдущего элемента (низ таблицы / последняя базовая
  абзаца + 0.25 кегля). Стили абзацев создаются автоматически по сочетаниям (семейство, кегль, начертание, выключка, цвет).
"""
import sys, os, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
import core

FAMS = {"arial": "Arial", "times": "Times New Roman", "times new roman": "Times New Roman", "tnr": "Times New Roman",
        "cambria": "Cambria"}
WG = {"regular": "Regular", "normal": "Regular", "r": "Regular", "bold": "Bold", "b": "Bold", "italic": "Italic", "i": "Italic",
      "bolditalic": "BoldItalic", "bi": "BoldItalic", "bold italic": "BoldItalic", "bold-italic": "BoldItalic"}
SHORT = {"Arial": "Arial", "Times New Roman": "Times", "Cambria": "Cambria"}
WRU = {"Regular": "", "Bold": " Ж", "Italic": " К", "BoldItalic": " ЖК"}
ARU = {"L": "влево", "C": "центр", "R": "вправо", "J": "формат"}

def fam(v): return FAMS.get(str(v).lower(), v) if v else None
def wg(v): return WG.get(str(v).lower().replace("_", ""), v) if v else None

def style_for(d, DEF, align, kind):
    f = fam(d.get("font") or DEF.get("font", "Arial")); s = float(d.get("size") or DEF.get("size", 8))
    w = wg(d.get("wg") or d.get("weight") or DEF.get("wg", "Regular")); col = d.get("color") or DEF.get("color", "Black")
    lead = d.get("lead") or DEF.get("lead") or round(s * 1.15, 2)
    name = f"{kind} {SHORT.get(f, f)} {s:g}{WRU[w]} {ARU[align]}" + ("" if col == "Black" else f" ({col})") + \
           ("" if abs(lead - s * 1.15) < 1e-6 else f" /{lead:g}")
    core._reg(name, s, w, align, lead=lead, family=f, color=col)
    return name

def conv_line(line):
    """приводит опции кусков к ключам движка (wg/color/ul/size/font->fam)"""
    if isinstance(line, (str, type(None))): return line
    if isinstance(line, dict): line = [line]
    if isinstance(line, tuple) and len(line) == 2 and isinstance(line[0], str): line = [line]
    out = []
    for r in line:
        if isinstance(r, dict):
            d = dict(r)
            if "text" in d: d["t"] = d.pop("text")
            if "weight" in d: d["wg"] = d.pop("weight")
            if "wg" in d: d["wg"] = wg(d["wg"])
            if "font" in d: d["fam"] = fam(d.pop("font"))
            if "underline" in d: d["ul"] = d.pop("underline")
            out.append(d)
        elif isinstance(r, tuple): out.append((r[0], wg(r[1]) if isinstance(r[1], str) else r[1]))
        else: out.append(r)
    return out

# ---- адаптер спецификации помощника (spec.py: элементы с 'type', координаты от левого верхнего угла таблицы 1)
DESC = 0.212   # глубина нижних выносных (р, у, д) в долях кегля, Arial/Liberation Sans
COLOR_RU = {"T1_text": "Тёмно-синий, табл. 1", "T2_T3_text": "Синий, табл. 2 и 3"}
class _Adapted: pass
def adapt(S, X0, Y0, margins, snap=0.3, header_rows=None):
    """переводит spec помощника в формат build(): X0, Y0 — положение начала координат spec на листе (мм)"""
    A = _Adapted()
    A.NAME, A.TITLE = "Tablicy", "Таблицы: режим работы на холоде, акклиматизация"
    A.PAGE = dict(W=210, H=297, facing=False, margins=margins)
    rgb2name = {}
    A.COLORS = {}
    for k, v in S.COLORS.items():
        if tuple(v) == (0, 0, 0): rgb2name[tuple(v)] = "Black"; continue
        nm = COLOR_RU.get(k, k); rgb2name[tuple(v)] = nm; A.COLORS[nm] = tuple(v)
    def cname(v):
        v = tuple(v)
        if v not in rgb2name:
            nm = "Цвет #%02X%02X%02X" % v; rgb2name[v] = nm; A.COLORS[nm] = v
        return rgb2name[v]
    A.DEFAULT = {}
    A.ELEMENTS = []
    header_rows = header_rows or {}
    for e in S.ELEMENTS:
        if e["type"] == "table":
            pad = e.get("cell_pad_lr_mm", 0.5); lead = e.get("leading_pt")
            nr, nc = len(e["row_heights_mm"]), len(e["col_widths_mm"])
            Hs = {i: [(a, b, w) for a, b, w in segs] for i, segs in e["horizontals"].items()}
            Vs = {j: [(a, b, w) for a, b, w in segs] for j, segs in e["verticals"].items()}
            def hw(i, c, Hs=Hs):
                return next((w for a, b, w in Hs.get(i, []) if a <= c < b), 0)
            def vw(j, r, Vs=Vs):
                return next((w for a, b, w in Vs.get(j, []) if a <= r < b), 0)
            cells = []
            F = family_of(FAMILY_TABLES.get(e.get("id"), dict(name="Arial")))
            line_targets(S)
            refit = refit_sizes(S, F, e["id"]) if F != SPEC_FONT else {}
            if refit: print(f"{e['id']}: шрифт {F}, кегли пересчитаны по ширинам строк: {refit}")
            for c in e["cells"]:
                f = F if fam(c["font"]) == SPEC_FONT else c["font"]
                sz = float(refit.get(f'{e["id"]} {c["col"]}:{c["row"]}', c["pt"]))
                d = dict(c=c["col"], r=c["row"], cs=c.get("colspan", 1), rs=c.get("rowspan", 1), text=[l for l in c["lines"]],
                         font=f, size=sz, wg=c.get("style", "Regular"), color=cname(c.get("color", (0, 0, 0))),
                         h=c.get("h", "C"), v=c.get("v", "C"), ul=bool(c.get("underline")))
                if lead: d["lead"] = float(lead)
                if c.get("fill"): d["fill"] = cname(c["fill"])
                top = 0.0
                if d["v"] == "T" and c.get("first_baseline_mm") is not None:
                    top = c["first_baseline_mm"] - core.FAMILIES[fam(f)]["cap"] * sz / core.MM
                bot = 0.0
                if d["v"] == "C" and d["text"]:
                    # центр по блоку «прописные…последняя базовая» (как InDesign): в низких строках выносные (р, у, д, скобки)
                    # садятся на линию — поднимаем текст нижним отступом так, чтобы до линии оставалось >= 0.15 мм
                    rh = sum(e["row_heights_mm"][d["r"]:d["r"] + d["rs"]])
                    capmm = core.FAMILIES[fam(f)]["cap"] * sz / core.MM; ld = (float(lead) if lead else sz * 1.15) / core.MM
                    last_base = rh / 2 + (capmm + (len(d["text"]) - 1) * ld) / 2
                    over = last_base + DESC * sz / core.MM - (rh - 0.09 - 0.15)
                    if over > 0: bot = round(2 * over, 3)
                d["ins"] = (round(top, 4), pad, bot, pad)
                cells.append(d)
            x = e["left_mm"] if abs(e["left_mm"]) > snap else 0.0
            A.ELEMENTS.append(dict(kind="table", id=e.get("id"), x=X0 + x, y=Y0 + e["top_mm"], cols=e["col_widths_mm"],
                                   rows=e["row_heights_mm"], cells=cells, hw=hw, vw=vw, header_rows=header_rows.get(e.get("id"), 0)))
        elif e["type"] == "para":
            lines = [[(t, w) for t, w in e["runs"]]]
            d = dict(kind="para", id=e.get("id"), lines=lines, font=e["font"], size=e["pt"], color=cname(e.get("color", (0, 0, 0))),
                     align=e.get("align", "L"), base=Y0 + e["baseline_mm"])
            if d["align"] == "C":
                tw = margins["W_text"]; cx = e["center_x_mm"]; half = min(cx, tw - cx)
                d["x"], d["width"] = X0 + cx - half, 2 * half
            else:
                d["x"] = X0
            A.ELEMENTS.append(d)
        else:
            raise ValueError(e["type"])
    return A

def build(specname, S=None):
    S = S or importlib.import_module(specname)
    PG = dict(W=210.0, H=297.0, facing=False, margins=None); PG.update(getattr(S, "PAGE", {}))
    core.setup(PG["W"], PG["H"], PG["facing"], {k: v for k, v in (PG["margins"] or {}).items() if k != "W_text"} or None)
    for nm, v in getattr(S, "COLORS", {}).items():
        if isinstance(v, (str,)) or (isinstance(v, tuple) and len(v) == 3): core.color(nm, rgb=v)
        else: core.color(nm, cmyk=v)
    DEF = getattr(S, "DEFAULT", {})
    npages = max([e.get("page", 1) for e in S.ELEMENTS] + [1])
    pages = [core.Page(f"p{i}") for i in range(1, npages + 1)]
    mb = core.margin_box(1)
    ycur = {}
    log = []
    for k, e in enumerate(S.ELEMENTS):
        pn = e.get("page", 1); P = pages[pn - 1]; mb = core.margin_box(pn)
        prev = ycur.get(pn, mb[1])
        if e["kind"] == "table":
            y = e["y"] if e.get("y") is not None else prev + e.get("gap", 0.0)
            x = e["x"] if e.get("x") is not None else mb[0]
            cells = []
            for c in e["cells"]:
                h = c.get("h", "C")
                st = style_for(c, {**DEF, **e.get("default", {})}, h, "Таблица " + str(e.get("id") or k))
                txt = c.get("text")
                if isinstance(txt, str): txt = [txt]
                txt = [conv_line(l) for l in (txt or [])]
                if c.get("ul"): txt = [[dict(t=r, ul=True) if isinstance(r, str) else r for r in ([l] if isinstance(l, str) else l)] for l in txt]
                d = dict(c=c["c"], r=c["r"], cs=c.get("cs", 1), rs=c.get("rs", 1), text=txt, st=st, h=h, v=c.get("v", "C"))
                for o in ("ins", "fill", "e"):
                    if c.get(o) is not None: d[o] = c[o]
                cells.append(d)
            g = P.TABLE(x, y, e["cols"], e["rows"], cells, header_rows=e.get("header_rows", 0),
                        outer=e.get("outer", 0.5), inner=e.get("inner", 0.5), hw=e.get("hw"), vw=e.get("vw"),
                        inset=e.get("inset", 0.5), stroke_color=e.get("stroke_color", "Black"))
            ycur[pn] = g["ys"][-1]
            log.append(f"таблица {k}: x {x:.2f}…{g['xs'][-1]:.2f}, y {y:.2f}…{g['ys'][-1]:.2f}, сетка {len(e['cols'])}×{len(e['rows'])}")
        elif e["kind"] == "para":
            al = e.get("align", "L")
            st = style_for(e, DEF, al, "Подпись")
            lines = [conv_line(l) for l in e["lines"]]
            x = e["x"] if e.get("x") is not None else mb[0]
            width = e["width"] if e.get("width") is not None else mb[2] - x
            sz = core.STYLES[st]["size"]
            if e.get("base") is not None: base = e["base"]
            elif e.get("top") is not None: base = e["top"] + core.FAMILIES[core.STYLES[st]["fam"]]["cap"] * sz / core.MM
            else: base = prev + e.get("gap", 0.0) + core.FAMILIES[core.STYLES[st]["fam"]]["cap"] * sz / core.MM
            last = P.PARA(x, base, width, lines, st, lead=e.get("lead"))
            ycur[pn] = last + 0.25 * sz / core.MM
            log.append(f"абзац {k}: x {x:.2f}…{x + width:.2f}, база {base:.2f}…{last:.2f} «{core.plain(core.norm_line(lines[0]))[:40]}»")
        else:
            raise ValueError(e["kind"])
    name = getattr(S, "NAME", "Tablicy" if specname == "spec" else specname)
    os.makedirs("out", exist_ok=True); os.makedirs("render", exist_ok=True)
    core.build_pdf(pages, f"out/{name}.pdf", getattr(S, "TITLE", name))
    core.build_idml(pages, f"out/{name}.idml")
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(f"out/{name}.pdf")
    for i in range(len(d)):
        d[i].render(scale=200 / 72).to_pil().convert("RGB").save(f"render/{name}_p{i+1}.png")
    print("\n".join(log))
    print("ok", name, "страниц", len(pages), "поля", core.MARGINS)
    return name, pages

# ---- семейства шрифтов таблиц (одна константа на таблицу). Встроенные: "Arial" (PDF — Liberation Sans),
# "Times New Roman" (Liberation Serif). Для другого шрифта — dict(name=…, files={начертание: путь к TTF}, ps={начертание:
# PostScript-имя}), например (когда заказчик пришлёт файлы):
#   VERDANA = dict(name="Verdana", files={w: f"/home/claude/tb/fonts/Verdana-{w}.ttf" for w in core.WEIGHTS},
#                  ps={"Regular": "Verdana", "Bold": "Verdana-Bold", "Italic": "Verdana-Italic", "BoldItalic": "Verdana-BoldItalic"})
#   CALIBRI = dict(name="Calibri", files={…}, ps={"Regular": "Calibri", "Bold": "Calibri-Bold", "Italic": "Calibri-Italic",
#                  "BoldItalic": "Calibri-BoldItalic"})
# При шрифте, отличном от того, под который в spec подобраны кегли (Arial), кегль каждой группы ячеек (таблица, начертание,
# кегль spec) пересчитывается так, чтобы ширины строк совпали с замеренными целевыми (line_widths_target.json);
# разбивка строк сохраняется.
FAMILY_T1 = dict(name="Arial")
FAMILY_T2 = dict(name="Arial")
FAMILY_T3 = dict(name="Arial")
FAMILY_TABLES = {"T1": FAMILY_T1, "T2": FAMILY_T2, "T3": FAMILY_T3}
TARGETS = os.path.join(HERE, "line_widths_target.json")
SPEC_FONT = "Arial"     # шрифт, под который в spec подобраны кегли (ширины строк spec в нём = замеренные)

def family_of(F):
    if F["name"] not in core.FAMILIES: core.register_family(F["name"], F["files"], F["ps"], F.get("cap"), F.get("ul"))
    return F["name"]

def line_targets(S):
    """целевые ширины строк ячеек (мм): создаются один раз из spec в шрифте SPEC_FONT и хранятся в JSON"""
    import json
    if os.path.exists(TARGETS): return json.load(open(TARGETS, encoding="utf-8"))
    T = {}
    for e in S.ELEMENTS:
        if e["type"] != "table": continue
        for c in e["cells"]:
            wgt = wg(c.get("style", "Regular"))
            T[f'{e["id"]} {c["col"]}:{c["row"]}'] = dict(pt=c["pt"], wg=wgt, lines=c["lines"], widths=[round(
                core.pdfmetrics.stringWidth(l, core.rl(fam(c["font"]), wgt), c["pt"]) / core.MM, 3) for l in c["lines"]])
    json.dump(dict(font=SPEC_FONT, note="ширины строк ячеек, мм (замер: кегли spec подобраны под Arial по ширине строк скриншота)",
                   cells=T), open(TARGETS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return json.load(open(TARGETS, encoding="utf-8"))

def refit_sizes(S, famname, tid):
    """{(начертание, кегль spec): новый кегль} для таблицы tid в семействе famname (медиана отношений ширин, шаг 0.1 pt)"""
    T = line_targets(S)["cells"]; groups = {}
    for key, v in T.items():
        if not key.startswith(tid + " "): continue
        for l, w in zip(v["lines"], v["widths"]):
            if len(l) < 3: continue
            wn = core.pdfmetrics.stringWidth(l, core.rl(famname, v["wg"]), v["pt"]) / core.MM
            groups.setdefault((v["wg"], v["pt"]), []).append(w / wn)
    out = {}
    for k, r in groups.items():
        r.sort(); out[k] = round(k[1] * r[len(r) // 2], 1)
    return {key: out[(v["wg"], v["pt"])] for key, v in T.items() if key.startswith(tid + " ") and (v["wg"], v["pt"]) in out}

# поля документа Tablicy: полоса набора 139.6 мм (≈ ширина таблиц 2 и 3 на скриншоте), по центру листа A4
MARG = dict(top=20.0, bottom=20.0, left=35.2, right=35.2)
MARG["W_text"] = 210 - MARG["left"] - MARG["right"]

if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "spec"
    S = importlib.import_module(name)
    if S.ELEMENTS and "type" in S.ELEMENTS[0]:
        S = adapt(S, MARG["left"], MARG["top"], MARG, header_rows={"T1": 2, "T3": 1})
    build(name, S)

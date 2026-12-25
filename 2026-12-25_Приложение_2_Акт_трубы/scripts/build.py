# -*- coding: utf-8 -*-
"""Приложение 2 «Акт обследования дымовой железобетонной (кирпичной) трубы» -> A4, Cambria, одна история.
python3 -I build.py -> out/Prilozhenie_2_Akt_obsledovaniya.(idml|pdf)"""
import os, sys, json, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import flow as F
from flow import R, Para, Cell, Table, style, MM

NAME = "Prilozhenie_2_Akt_obsledovaniya"
TPL = "/home/claude/pz/in/template.idml"          # родной IDML InDesign 18.4 заказчицы (ресурсы, шрифты, цвета)
PW, PH = 595.2755905512, 841.8897637795
M = dict(t=12.7 * MM, b=12.7 * MM, l=12.7 * MM, r=12.7 * MM)   # поля по 12,7 мм (просьба заказчицы)
FW = PW - M["l"] - M["r"]
RIGHT_END = FW - 60.8      # правая линейка «(город)» кончается, как в Word, за 2 см до поля

# ---- стили
T10 = style("АКТ текст", 10, al="J", fli=14.2)
TC = style("АКТ по центру", 10, al="C")
TR = style("АКТ вправо", 10, al="R")
HINT = style("АКТ подстрочная", 9, al="L")
CAPN = style("АКТ номер таблицы", 10, "Italic", al="R", keep=True)
TP = style("АКТ абзац таблицы", 10, al="L", lead=11.72)
C10 = style("АКТ таблица 10", 10, al="L", lead=11.0, hyph=False)
C8 = style("АКТ таблица 8", 8, al="L", lead=9.0, hyph=False)
F.TABLE_PARA = TP
STYLES_SIZE = {k: v["size"] for k, v in F.STYLES.items()}

m = json.load(open(os.path.join(HERE, "model.json")))["body"]
ART = os.path.join(HERE, "art")
def _art(n): p = os.path.join(ART, n + ".pdf"); return p if os.path.exists(p) else f"/tmp/stub_{n}.pdf"
OBJ = {"image5.png": dict(pdf=_art("chimney_defects"), w=226.05, h=320.5),
       "image6.png": dict(pdf=_art("scheme"), w=132.0, h=128.25)}

def formula(name, size):
    """MathType-формулы Word -> живой текст: Q/S, нижний индекс, верхний «р» над ним (трекинг индекса назад)"""
    base, sub, it = {"image1.wmf": ("Q", "н", True), "image2.wmf": ("Q", "п", True),
                     "image3.wmf": ("S", "к", False), "image4.wmf": ("S", "о", False)}[name]
    sw = F.rw(R(sub, pos="sub"), size)
    return [R(base, "Italic" if it else "Regular"), R(sub, pos="sub", tr=-sw / size * 1000), R("р", pos="sup")]

def conv_runs(runs, size, dash=True):
    out = []
    for r in runs:
        if r.get("obj"): out += formula(r["obj"].split("/")[-1], size); continue
        if r.get("img"): continue
        t = r["t"].replace("\n", "")
        if dash: t = t.replace(" — ", " – ").replace("—", "–")
        wg = "BoldItalic" if r["b"] and r["i"] else "Bold" if r["b"] else "Italic" if r["i"] else "Regular"
        pos = {"superscript": "sup", "subscript": "sub"}.get(r["va"])
        out.append(R(t, wg, pos))
    return F.merge(out)

def plain(runs): return "".join(r["t"] for r in runs)

def fill_to_edge(runs):
    """«текст ______» до конца строки -> «текст<tab>» с табулятором вправо на край полосы и заполнителем «_»"""
    t = plain(runs)
    mm_ = re.search(r"_{8,}\s*$", t)
    if not mm_: return runs, None
    keep = len(t[:mm_.start()].rstrip(" ")) if t[:mm_.start()].endswith(" ") else mm_.start()
    out = []; n = 0
    for r in runs:
        if n >= mm_.start(): break
        part = r["t"][:max(0, mm_.start() - n)]
        if part: out.append(dict(r, t=part))
        n += len(r["t"])
    out.append(R("\t")); return F.merge(out), [(FW, "R", "_")]

items = []
size_of = lambda tbl: 8 if any(r["sz"] == 8 for row in tbl["rows"] for c in row["cells"] for p in c["paras"] for r in p["runs"]) else 10

for i, el in enumerate(m):
    if el["k"] == "p":
        runs = el["runs"]
        imgs = [r for r in runs if r.get("img")]
        if imgs:
            items.append(Para(TC, obj=OBJ[imgs[0]["img"].split("/")[-1]], sb=0)); continue
        sz = 9 if any(r["sz"] == 9 for r in runs) else 10
        rr = conv_runs(runs, sz)
        t = plain(rr)
        ind = el.get("ind") or {}
        jc = el["jc"]
        if t.strip() == "":
            items.append(Para(T10, [], fli=0)); continue
        if t.startswith("Таблица"):
            items.append(Para(CAPN, rr, pbb=t.strip() == "Таблица 4")); continue
        if jc == "end":
            if t.strip() == "Приложение 2": rr = [dict(r, t=r["t"].upper()) for r in rr]   # в Word «все прописные»
            items.append(Para(TR, rr)); continue
        if jc == "center":
            items.append(Para(HINT if sz == 9 else TC, rr, al="C", fli=0)); continue
        if sz == 9:
            if "(дата)" in t:   # подписи под двумя линейками строки «__ (дата) … __ (город)»
                left_c = 14.2 + F.runs_w([R("_" * 17)], 10) / 2
                right_c = RIGHT_END - F.runs_w([R("_" * 14)], 10) / 2
                items.append(Para(HINT, [R("\t(дата)\t(город)")], tabs=[(left_c, "C", None), (right_c, "C", None)]))
            else:
                items.append(Para(HINT, rr, li=ind.get("firstLine", 0.0)))
            continue
        if ind.get("firstLine", 0) > 200:            # гриф «Утверждаю» и линейки под ним
            items.append(Para(T10, rr, al="L", li=FW - (467.72 - ind["firstLine"]), fli=0)); continue   # гриф — на том же расстоянии от правого поля
        if re.match(r"^_+\s{5,}_+$", t):              # две линейки (дата / город)
            a, b = re.findall(r"_+", t)
            items.append(Para(T10, [R(a + "\t" + b)], tabs=[(RIGHT_END, "R", None)], al="L")); continue
        r2, tabs = fill_to_edge(rr)
        if tabs and "\t" in plain(r2) and F.runs_w(r2, 10) + 14.2 < FW * 0.8:
            items.append(Para(T10, r2, tabs=tabs, al="L")); continue
        items.append(Para(T10, rr))
    else:
        sz = size_of(el); st = C8 if sz == 8 else C10
        cols = el["grid"]; k = FW / sum(cols); cols = [c * k for c in cols]     # T10 и схема: 163.3/161.7 мм -> на полосу
        cells = []
        for ri, row in enumerate(el["rows"]):
            for c in row["cells"]:
                if c.get("skip"): continue
                paras = []
                for p in c["paras"]:
                    imgs = [r for r in p["runs"] if r.get("img")]
                    if imgs: paras.append(dict(OBJ[imgs[0]["img"].split("/")[-1]])); continue
                    paras.append(conv_runs(p["runs"], sz))
                jc = next((p["jc"] for p in c["paras"] if p["jc"]), None)
                al = {"center": "C", "end": "R"}.get(jc, "L")
                bd = c["bd"]
                edges = {"t": bd.get("top", 0.0), "b": bd.get("bottom", 0.0), "l": bd.get("left", 0.0), "r": bd.get("right", 0.0)}
                cells.append(Cell(c["c"], ri, c["cs"], c.get("rs", 1), paras, st, al, "C" if c["va"] == "center" else "T", edges))
        row_min = {ri: row["h"][0] for ri, row in enumerate(el["rows"]) if row["h"]}
        T = Table(cols, cells, row_min)
        for d in T.cells:                 # слова шире графы — мягкие переносы (InDesign ломает только там)
            wcell = T.xs[d.c + d.cs] - T.xs[d.c] - T.ins[1] - T.ins[3]
            for p in d.paras:
                if isinstance(p, dict): continue
                for r in p:
                    def shy(mo, r=r):
                        wd = mo.group(0)
                        if F.rw(dict(r, t=wd), STYLES_SIZE[d.st]) * F.SAFE <= wcell: return wd
                        pos = [k for k in F.HYPH.positions(wd) if 2 <= k <= len(wd) - 2]
                        for k in sorted(pos, reverse=True): wd = wd[:k] + F.SHY + wd[k:]
                        return wd
                    r["t"] = re.sub(r"[А-Яа-яЁё]{5,}", shy, r["t"])
        items.append(T)

# Word: «Таблица N» + пустой абзац + таблица — держим вместе
for a, b in zip(items, items[1:]):
    if isinstance(a, Para) and a.st == CAPN: b.kw["keep"] = True

if __name__ == "__main__":
    L = F.Layout(items, PW, PH, M)
    print("страниц:", len(L.pages))
    for pi, pg in enumerate(L.pages, 1):
        last = pg[-1]
        print(f"  стр. {pi}: элементов {len(pg)}")
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    F.build_pdf(L, os.path.join(HERE, "out", NAME + ".pdf"), "Приложение 2. Акт обследования дымовой трубы")
    n = F.build_idml(items, L, TPL, os.path.join(HERE, "out", NAME + ".idml"))
    print("IDML страниц:", n)

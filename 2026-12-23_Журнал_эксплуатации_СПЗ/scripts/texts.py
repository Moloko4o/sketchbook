# -*- coding: utf-8 -*-
"""Тексты журнала (из векторного PDF; заглавные буквы восстановлены по изображению страниц — шрифт источника теряет их при извлечении)."""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
_d = json.load(open(os.path.join(HERE, "ext.json")))
SECS = [(6, 7), (8, 9), (10, 11), (12, 13), (14, 15), (16, 17), (18, 19), (20, 21), (22, 23), (24, 31), (32, 39), (40, 41), (42, 117), (118, 119), (120, 121)]
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV"]
def cap(s): return s[:1].upper() + s[1:]
def fixsp(s):
    s = re.sub(r"\s+([.,;:)])", r"\1", s)
    s = s.replace("№147 9", "№1479").replace("№14 79", "№1479").replace("пожар е", "пожаре").replace("учреждения х", "учреждениях")
    return re.sub(r"\s+", " ", s).strip()

SECTIONS = []
for (a, b), rn in zip(SECS, ROMAN):
    p = _d[str(a)]
    out = [l["text"] for l in p["outside"]]
    ref = out[-1]; body = " ".join(out[:-1])
    m = re.match(r"Раздел ([IVX]+)\.\s+(.*)$", body); assert m and m.group(1) == rn, body
    text = fixsp(m.group(2))
    # предложения внутри заголовка: после точки — с заглавной («…пожаротушения. Автоматическая установка…»)
    text = cap(re.sub(r"\. ([а-яё])", lambda mm: ". " + mm.group(1).upper(), text))
    xs = p["xs"]; cols = [b_ - a_ for a_, b_ in zip(xs, xs[1:])]
    hdr = []
    for c in p["cells"]:
        if c["r"] != 0: continue
        lines = [fixsp(l["text"]).replace("п/ п", "п/п") for l in c["lines"]]
        if lines[:2] == ["№", "п/", "п"][:2] and len(lines) == 3: lines = ["№", "п/п"]
        hdr.append(dict(c=c["c"], lines=lines))
    hdr.sort(key=lambda h: h["c"])
    SECTIONS.append(dict(roman=rn, pages=b - a + 1, text=text, ref=fixsp(ref), cols=cols, hdr=hdr,
                         fill=p["cells"][0]["fill"] is not None))

# ---- содержание (стр. 4 источника)
_c = _d["4"]
CONTENTS_COLS = [b_ - a_ for a_, b_ in zip(_c["xs"], _c["xs"][1:])]
CONTENTS_HDR = [[l["text"] for l in c["lines"]] for c in _c["cells"] if c["r"] == 0]
CONTENTS = []
for r in range(1, 16):
    cell = next(c for c in _c["cells"] if c["r"] == r and c["c"] == 1)
    lines = [fixsp(l["text"]) for l in cell["lines"]]
    ref = lines[-1]; desc = " ".join(lines[:-1])
    desc = cap(re.sub(r"\. ([а-яё])", lambda mm: ". " + mm.group(1).upper(), desc))
    # разбивка на предложения, как в источнике (каждое уточнение — с новой строки)
    parts = re.split(r"(?<=\.) (?=[А-ЯЁ])", desc)
    CONTENTS.append(dict(roman=ROMAN[r - 1], desc=parts, ref=ref))

# ---- периодичность (стр. 5 источника)
_p = _d["5"]["outside"]
def ltxt(l): return " ".join(r[0] for r in l["runs"])
PERIOD_TITLE = [ltxt(_p[0]), ltxt(_p[1])]
items = []
for l in _p[2:]:
    t = ltxt(l)
    m = re.match(r"(\d+)\.\s*(.*)", t)
    if m and l["x0"] < 55: items.append([m.group(1), m.group(2)])
    else: items[-1][1] += " " + t
FIX = [("правил", "Правил"), ("Аупс, аупт, соуэ", "АУПС, АУПТ, СОУЭ"), ("категорий а и Б", "категорий А и Б"),
       ("в1-в4", "В1-В4"), (". в случае", ". В случае")]
PERIOD = []
for n, t in items:
    t = fixsp(cap(t))
    for a_, b_ in FIX: t = t.replace(a_, b_)
    PERIOD.append((n + ".", t.replace(" - ", " – ")))
if __name__ == "__main__":
    for s in SECTIONS: print(s["roman"], s["pages"], "|", s["text"], "|", s["ref"], "|", [h["lines"] for h in s["hdr"]][:2])
    print(CONTENTS_HDR)
    for c in CONTENTS: print(c)
    print(PERIOD_TITLE)
    for p in PERIOD: print(p)

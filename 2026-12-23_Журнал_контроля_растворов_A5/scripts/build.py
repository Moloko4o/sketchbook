# -*- coding: utf-8 -*-
"""Сборка журнала: python3 -I build.py [title|rules|summary|log|all] -> out/, render/"""
import sys, os, importlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.chdir(HERE)
import core

def mk(mod):
    P = core.Page(mod)
    if mod != "blank":
        m = importlib.import_module(mod); m.build(P)
    return P

LOG_SPREADS = 9
def plan(what):
    if what == "title": return ["page_title"]
    if what == "rules": return ["page_rules"]
    if what == "summary": return ["page_summary"]
    if what == "formula1": return ["page_formula1"]
    if what == "formula2": return ["page_formula2"]
    if what == "log": return ["blank", "page_log_left", "page_log_right"]   # 1 пустая справа, чтобы лог встал разворотом 2–3
    return (["page_title", "page_rules", "page_formula1", "page_formula2", "page_summary"]
            + ["page_log_left", "page_log_right"] * LOG_SPREADS + ["blank"])

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs("out", exist_ok=True); os.makedirs("render", exist_ok=True)
    pages = [mk(m) for m in plan(what)]
    name = "Zhurnal_kontrolya_A5" if what == "all" else f"test_{what}"
    core.build_pdf(pages, f"out/{name}.pdf", "Журнал контроля концентраций рабочих растворов")
    core.build_idml(pages, f"out/{name}.idml")
    import pypdfium2 as pdfium
    from PIL import Image
    d = pdfium.PdfDocument(f"out/{name}.pdf")
    imgs = [d[i].render(scale=200 / 72).to_pil().convert("RGB") for i in range(len(d))]   # 200 dpi, как скан
    for i, im in enumerate(imgs): im.save(f"render/{name}_p{i+1}.png")
    # развороты как в скане: чётная слева, нечётная справа
    w, h = imgs[0].size
    for a in range(0, len(imgs), 2):
        pair = [None, imgs[0]] if a == 0 else imgs[a - 1:a + 1]
        if a == 0: pair = [None, imgs[0]]
    sp = [[None, 1]] + [[p, p + 1 if p + 1 <= len(imgs) else None] for p in range(2, len(imgs) + 1, 2)]
    for k, (l, r) in enumerate(sp, 1):
        s = Image.new("RGB", (w * 2, h), "white")
        if l: s.paste(imgs[l - 1], (0, 0))
        if r: s.paste(imgs[r - 1], (w, 0))
        s.save(f"render/{name}_spread{k}.png")
    print("ok", name, "страниц", len(pages))

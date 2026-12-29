# -*- coding: utf-8 -*-
"""Сборка: python3 build.py [front|back|all] -> out/*.pdf, out/*.idml, render/*.png"""
import sys, os, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core

def page(modname):
    P = core.Page()
    mod = importlib.import_module(modname); importlib.reload(mod)
    mod.build(P); return P

if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    os.makedirs("out", exist_ok=True); os.makedirs("render", exist_ok=True)
    mods = {"front": ["page_front"], "back": ["page_back"], "all": ["page_front", "page_back"]}[what]
    pages = [page(m) for m in mods]
    name = "Uchetnaya_kartochka_A4" if what == "all" else f"test_{what}"
    core.build_pdf(pages, f"out/{name}.pdf", "Учетная карточка к военному билету")
    core.build_idml(pages, f"out/{name}.idml")
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(f"out/{name}.pdf")
    for i in range(len(d)):
        d[i].render(scale=2.5).to_pil().save(f"render/{name}_{i+1}.png")
    print("ok", name, [len(p.items) for p in pages])

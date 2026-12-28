# -*- coding: utf-8 -*-
"""docx -> model.json: абзацы и таблицы (сетка, объединения, границы, прогоны с над/подстрочными), объекты."""
import sys, json, zipfile, re
from lxml import etree
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W, "v": "urn:schemas-microsoft-com:vml", "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
q = lambda t: "{%s}%s" % (W, t)
SYM = {"F0B0": "°", "F0B3": "≥", "F0A3": "≤", "F0B1": "±", "F0D7": "×", "F02D": "−", "F0BB": "≈", "F0A5": "∞", "F044": "Δ", "F0E6": "", "F0E7": "", "F0E8": "", "F0F6": "", "F0F7": "", "F0F8": ""}
def val(el, path, attr="val", default=None):
    x = el.find(path, NS)
    return x.get(q(attr), default) if x is not None else default
def onoff(el, path):
    x = el.find(path, NS)
    if x is None: return None
    v = x.get(q("val"))
    return v not in ("0", "false", "off")
def runs_of(p, rels, objs):
    out = []
    for r in p.iter(q("r")):
        if r.getparent().tag == q("p") or r.getparent().tag in (q("hyperlink"), q("smartTag")):
            rpr = r.find(q("rPr"))
            st = dict(b=bool(rpr is not None and onoff(rpr, "w:b")), i=bool(rpr is not None and onoff(rpr, "w:i")),
                      sz=int(val(rpr, "w:sz", default=0) or 0) / 2 if rpr is not None else 0,
                      va=val(rpr, "w:vertAlign") if rpr is not None else None,
                      u=val(rpr, "w:u") if rpr is not None else None,
                      font=val(rpr, "w:rFonts", "ascii") if rpr is not None else None)
            for ch in r:
                if ch.tag == q("t"): out.append(dict(t=ch.text or "", **st))
                elif ch.tag == q("tab"): out.append(dict(t="\t", **st))
                elif ch.tag == q("br"): out.append(dict(t="\n", **st))
                elif ch.tag == q("sym"):
                    c = ch.get(q("char")).upper(); out.append(dict(t=SYM.get(c, "?" + c), **st))
                elif ch.tag == q("object"):
                    im = ch.find(".//v:imagedata", NS); rid = im.get("{%s}id" % NS["r"]) if im is not None else None
                    out.append(dict(t="", obj=rels.get(rid), **st))
                elif ch.tag == q("drawing") or ch.tag == q("pict"):
                    blips = ch.xpath(".//*[local-name()='blip']/@*[local-name()='embed'] | .//*[local-name()='imagedata']/@*[local-name()='id']")
                    ext = ch.xpath(".//*[local-name()='extent']")
                    size = (int(ext[0].get("cx")) / 12700, int(ext[0].get("cy")) / 12700) if ext else None
                    out.append(dict(t="", img=rels.get(blips[0]) if blips else None, size=size, **st))
    return out
def para(p, rels, objs):
    ppr = p.find(q("pPr"))
    d = dict(k="p", jc=val(ppr, "w:jc") if ppr is not None else None, runs=runs_of(p, rels, objs))
    if ppr is not None:
        ind = ppr.find(q("ind"))
        if ind is not None: d["ind"] = {k.split("}")[1]: int(v) / 20 for k, v in ind.attrib.items() if v.lstrip("-").isdigit()}
        sp = ppr.find(q("spacing"))
        if sp is not None: d["sp"] = {k.split("}")[1]: v for k, v in sp.attrib.items()}
        tabs = ppr.find(q("tabs"))
        if tabs is not None: d["tabs"] = [(t.get(q("val")), int(t.get(q("pos"))) / 20, t.get(q("leader"))) for t in tabs]
        d["pstyle"] = val(ppr, "w:pStyle")
        if ppr.find(q("pageBreakBefore")) is not None: d["pbb"] = True
    rpr_def = ppr.find("w:rPr", NS) if ppr is not None else None
    return d
def borders(el):
    if el is None: return {}
    out = {}
    for side in ("top", "left", "bottom", "right", "start", "end", "insideH", "insideV"):
        b = el.find(q(side))
        if b is not None:
            v = b.get(q("val"))
            out[{"start": "left", "end": "right"}.get(side, side)] = 0 if v in ("nil", "none") else int(b.get(q("sz"), "4")) / 8
    return out
def table(t, rels, objs):
    grid = [int(g.get(q("w"))) / 20 for g in t.find(q("tblGrid"))]
    tpr = t.find(q("tblPr")); tb = borders(tpr.find(q("tblBorders")) if tpr is not None else None)
    rows = []; vm = {}
    for ri, tr in enumerate(t.findall(q("tr"))):
        trpr = tr.find(q("trPr")); h = None
        if trpr is not None and trpr.find(q("trHeight")) is not None:
            th = trpr.find(q("trHeight")); h = (int(th.get(q("val"))) / 20, th.get(q("hRule"), "atLeast"))
        cells = []; col = 0
        gb = trpr.find(q("gridBefore")) if trpr is not None else None
        if gb is not None: col += int(gb.get(q("val")))
        for tc in tr.findall(q("tc")):
            tcpr = tc.find(q("tcPr"))
            span = int(val(tcpr, "w:gridSpan", default=1) or 1) if tcpr is not None else 1
            vmerge = tcpr.find(q("vMerge")) if tcpr is not None else None
            vmv = None if vmerge is None else (vmerge.get(q("val")) or "continue")
            cells.append(dict(c=col, cs=span, vm=vmv, va=val(tcpr, "w:vAlign") if tcpr is not None else None,
                              bd=borders(tcpr.find(q("tcBorders")) if tcpr is not None else None),
                              shd=val(tcpr, "w:shd", "fill") if tcpr is not None else None,
                              paras=[para(p, rels, objs) for p in tc.findall(q("p"))],
                              nested=len(tc.findall(q("tbl")))))
            col += span
        rows.append(dict(h=h, cells=cells))
    # вертикальные объединения -> rs
    for ri, r in enumerate(rows):
        for c in r["cells"]:
            if c["vm"] == "restart":
                n = 1
                for r2 in rows[ri + 1:]:
                    m = [x for x in r2["cells"] if x["c"] == c["c"] and x["vm"] == "continue"]
                    if m: n += 1; m[0]["skip"] = True
                    else: break
                c["rs"] = n
    return dict(k="tbl", grid=grid, tb=tb, rows=rows,
                jc=val(tpr, "w:jc") if tpr is not None else None,
                ind=val(tpr, "w:tblInd", "w") if tpr is not None else None)
z = zipfile.ZipFile(sys.argv[1])
doc = etree.fromstring(z.read("word/document.xml"))
rels = {r.get("Id"): r.get("Target") for r in etree.fromstring(z.read("word/_rels/document.xml.rels"))}
body = doc.find(q("body")); out = []
for el in body:
    if el.tag == q("p"): out.append(para(el, rels, None))
    elif el.tag == q("tbl"): out.append(table(el, rels, None))
sect = body.find(q("sectPr"))
json.dump(dict(body=out), open(sys.argv[2], "w"), ensure_ascii=False, indent=1)

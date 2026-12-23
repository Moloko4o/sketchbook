# -*- coding: utf-8 -*-
"""«Журнал эксплуатации систем противопожарной защиты» в шаблоне заказчика (IDML InDesign 18, A4 альбомная, развороты).

python3 -I build.py  ->  out/Zhurnal_ekspluatacii_SPZ(.idml|.pdf)

Постранично как блок источника (стр. 3–122 PDF, без издательской обложки и пустых оборотов):
  стр. 1 — титул шаблона (story u161a, новое название), стр. 2 — содержание журнала, стр. 3 — периодичность проверок,
  стр. 4–119 — разделы I–XV (столько же страниц на раздел, как в источнике), стр. 120 — «прошнуровано» шаблона.
Каждый раздел — ОДНА таблица в ОДНОЙ истории, фреймы цепочкой по страницам раздела; шапка + строка номеров граф
повторяются (HeaderRowCount=2); строки записей 9 мм, таблица доходит до нижнего поля.
"""
import sys, os, re, zipfile, math, json, copy
from lxml import etree
from reportlab.pdfgen import canvas
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core as K
from core import (MM, LS, ASC, DESC, CAP, esc, fnum, xparse, xdump, mat, apply, sw, style, style_xml, STYLES, Table,
                  idml_table, table_story, tpl_story, compose, TPage, item_box, new_title, draw_run, font, IDSTYLE, HJ)
import texts as TX

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out"); NAME = K.NAME; PFX = K.PFX; LAYER = K.LAYER; SP_STEP = K.SP_STEP
ROW = 9 * MM                 # строка записи
NUM_H = 5 * MM               # строка номеров граф
RULE = 0.5                   # линии таблиц (как в источнике)
FILL = 5                     # заливка шапки, % чёрного (источник: серый 0,949)
INS = (0.5 * MM, 0.8 * MM, 0.5 * MM, 0.8 * MM)
SAFE = 1.03                  # запас ширины строк на расхождение метрик InDesign/reportlab
WARN = []

# ---------------------------------------------------------------- стили
st_hdr = style("ПЗ шапка", 9, "Bold", "C", 10.5)
st_num = style("ПЗ номера граф", 8, "Regular", "C", 8)
st_cell = style("ПЗ ячейка", 10, "Regular", "L", 12)
st_sec = style("ПЗ раздел", 12, "Regular", "C", 14.4)
st_ref = style("ПЗ ссылка", 10.5, "Italic", "C", 13)
st_ctitle = style("ПЗ заголовок", 14, "Bold", "C", 16.8)
st_chdr = style("ПЗ содержание шапка", 9, "Bold", "C", 10.5)
st_crom = style("ПЗ содержание номер", 10, "Bold", "C", 12)
st_ctext = style("ПЗ содержание текст", 8.5, "Regular", "L", 10.2)
st_ptitle = style("ПЗ периодичность заголовок", 11, "Bold", "C", 13.2)
PER_LI = 18.0
st_pitem = style("ПЗ периодичность пункт", 10.5, "Regular", "J", 13, li=PER_LI, fli=-PER_LI)

# ---------------------------------------------------------------- разбивка строк (принудительные переносы U+2028)
def words_of(runs):
    toks = []
    for t, wg in runs:
        for i, w in enumerate(t.split(" ")):
            if i: toks.append((" ", wg))
            if w: toks.append((w, wg))
    return toks

def wrap(runs, width, size):
    """жадная разбивка; -> [[(text, wg), ...], ...]; каждая строка шире не более width/SAFE"""
    toks = words_of(runs); lines = [[]]; x = 0.0; pend = []
    for t, wg in toks:
        if t == " ": pend.append((t, wg)); continue
        w = sw(t, wg, size); ws = sum(sw(a, b, size) for a, b in pend)
        if lines[-1] and x + ws + w > width / SAFE:
            lines.append([]); x = 0.0; pend = []
            ws = 0.0
        lines[-1] += pend + [(t, wg)]; x += ws + w; pend = []
    out = []
    for ln in lines:
        m = []
        for t, wg in ln:
            if m and m[-1][1] == wg: m[-1] = (m[-1][0] + t, wg)
            else: m.append((t, wg))
        out.append(m)
    for ln in out:
        assert sum(sw(t, wg, size) for t, wg in ln) * SAFE <= width + 1e-6, ln
    return out

def wrap_bal(runs, width, size):
    """как wrap, но с выровненными строками (без висячего последнего слова) — для центрированных заголовков"""
    k = len(wrap(runs, width, size)); lo, hi = width * 0.3, width
    for _ in range(40):
        mid = (lo + hi) / 2
        try: ok = len(wrap(runs, mid, size)) <= k
        except AssertionError: ok = False
        if ok: hi = mid
        else: lo = mid
    return wrap(runs, hi, size)

def wrap_text(t, wg, width, size): return ["".join(a for a, _ in ln) for ln in wrap([(t, wg)], width, size)]

# ---------------------------------------------------------------- текстовые истории
STORY_HDR = K.STORY_HDR
def text_story(sid, paras):
    """paras: [dict(st, lines=[[(t, wg)...]...], tab=bool)] -> XML истории (строки — через U+2028, абзацы — <Br/>)"""
    body = ""
    for pi, p in enumerate(paras):
        s = STYLES[p["st"]]; runs = []
        for li, ln in enumerate(p["lines"]):
            for ri, (t, wg) in enumerate(ln):
                runs.append([t, wg])
            if li < len(p["lines"]) - 1: runs[-1][0] += LS
        m = []
        for t, wg in runs:
            if m and m[-1][1] == wg: m[-1][0] += t
            else: m.append([t, wg])
        body += f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(p["st"])}">'
        for ri, (t, wg) in enumerate(m):
            fs = "" if wg == s["wg"] else f' FontStyle="{IDSTYLE[wg]}"'
            br = "<Br/>" if (ri == len(m) - 1 and pi < len(paras) - 1) else ""
            body += (f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{fs}>'
                     f'<Content>{esc(t).replace(LS, "&#x2028;")}</Content>{br}</CharacterStyleRange>')
        body += "</ParagraphStyleRange>"
    return (STORY_HDR + f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" '
            f'StoryTitle="$ID/" AppliedNamedGrid="n">'
            f'<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" '
            f'StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            f'<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            + body + '</Story></idPkg:Story>').encode("utf-8")

def para_height(p):
    s = STYLES[p["st"]]; return ASC * s["size"] + (len(p["lines"]) - 1) * s["lead"] + DESC * s["size"]

def frame_xml(fid, sid, x1, y1, x2, y2, prev="n", nxt="n", vj="TopAlign", name=""):
    pts = [(x1, y1), (x1, y2), (x2, y2), (x2, y1)]
    pp = "".join(f'<PathPointType Anchor="{fnum(x, 9)} {fnum(y, 9)}" LeftDirection="{fnum(x, 9)} {fnum(y, 9)}" '
                 f'RightDirection="{fnum(x, 9)} {fnum(y, 9)}"/>' for x, y in pts)
    return (f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="{prev}" NextTextFrame="{nxt}" ContentType="TextType" '
            f'ItemLayer="{LAYER}" Locked="false" Visible="true" Name="{esc(name)}" ItemTransform="1 0 0 1 0 0" '
            f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
            f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray>'
            f'</GeometryPathType></PathGeometry></Properties>'
            f'<TextFramePreference TextColumnCount="1" TextColumnFixedWidth="{fnum(x2 - x1, 9)}" FirstBaselineOffset="AscentOffset" '
            f'VerticalJustification="{vj}" AutoSizingType="Off" IgnoreWrap="false"><Properties><InsetSpacing type="list">'
            f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
            f'<ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference>'
            f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
            f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference></TextFrame>')

def scale_cols(src, FW):
    k = FW / sum(src); cols = [c * k for c in src]; cols[-1] += FW - sum(cols); return cols

def need_h(lines, st):
    s = STYLES[st]; return CAP * s["size"] + (len(lines) - 1) * s["lead"] + DESC * s["size"]

# ---------------------------------------------------------------- таблицы разделов
def section_table(sec, FW, FH, hb):
    """-> (Table, n_first, n_next, H)"""
    cols = scale_cols(sec["cols"], FW); nc = len(cols)
    hdr = []
    for h in sec["hdr"]:
        w = cols[h["c"]] - INS[1] - INS[3]
        lines = []
        for ln in h["lines"]:
            if sw(ln, "Bold", 9) * SAFE <= w: lines.append(ln)
            else: lines += wrap_text(ln, "Bold", w, 9); WARN.append(f"разд. {sec['roman']}: строка шапки «{ln}» перенесена")
        hdr.append(dict(c=h["c"], lines=lines))
    hmin = max(need_h(h["lines"], st_hdr) for h in hdr) + INS[0] + INS[2] + 2 * MM
    n_next = int((FH - NUM_H - hmin) // ROW)
    H = FH - NUM_H - n_next * ROW
    n_first = int((FH - hb - H - NUM_H) // ROW)
    N = n_first + n_next * (sec["pages"] - 1)
    rows = [H - 0.05, NUM_H] + [ROW] * N
    cells = [dict(c=h["c"], r=0, text=h["lines"], st=st_hdr, h="C", v="C", fill=FILL if sec["fill"] else None) for h in hdr]
    cells += [dict(c=c, r=1, text=[str(c + 1)], st=st_num, h="C", v="C", ins=(0, INS[1], 0, INS[3]),
                   fill=FILL if sec["fill"] else None) for c in range(nc)]
    T = Table(cols, rows, cells, 2, lambda i, c: RULE, lambda j, r: RULE, INS)
    T.empty_style = st_cell
    for d in T.cells:
        if d["st"] is None: d["st"] = st_cell
    T.check_fit()
    return T, n_first, n_next, H

def contents_table(FW, FH):
    cols = scale_cols(TX.CONTENTS_COLS, FW)
    w1 = cols[1] - INS[1] - INS[3]
    cells = [dict(c=c, r=0, text=t, st=st_chdr, h="C", v="C") for c, t in enumerate(TX.CONTENTS_HDR)]
    need = [need_h(TX.CONTENTS_HDR[0], st_chdr)]
    for r, it in enumerate(TX.CONTENTS, 1):
        lines, wgs = [], []
        for d in it["desc"]:
            for ln in wrap_text(d, "Regular", w1, 8.5): lines.append(ln); wgs.append("Regular")
        for ln in wrap_text(it["ref"], "Italic", w1, 8.5): lines.append(ln); wgs.append("Italic")
        cells.append(dict(c=0, r=r, text=[it["roman"]], st=st_crom, h="C", v="C"))
        cells.append(dict(c=1, r=r, text=lines, wgs=wgs, st=st_ctext, h="L", v="C"))
        need.append(need_h(lines, st_ctext))
    base = [n + INS[0] + INS[2] + 0.8 * MM for n in need]
    extra = FH - sum(base); assert extra >= 0, extra
    rows = [b + extra / len(base) for b in base]; rows[-1] -= 0.05
    T = Table(cols, rows, cells, 1, lambda i, c: RULE, lambda j, r: RULE, INS)
    T.empty_style = st_ctext
    for d in T.cells:
        if d["st"] is None: d["st"] = st_ctext
    T.check_fit()
    return T

# ---------------------------------------------------------------- сборка
def main():
    z = zipfile.ZipFile(K.TPL); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    assert order[0] == "mimetype"
    styles_root = xparse(files["Resources/Styles.xml"])
    pref = xparse(files["Resources/Preferences.xml"]).find("DocumentPreference")
    PW, PH = float(pref.get("PageWidth")), float(pref.get("PageHeight"))
    dm = files["designmap.xml"].decode("utf-8")
    assert dm.splitlines()[1].startswith('<?aid style="50" type="document"')
    sp_files = re.findall(r'<idPkg:Spread src="([^"]+)"', dm)
    assert sp_files == ["Spreads/Spread_u1611.xml", "Spreads/Spread_u984.xml", "Spreads/Spread_u167d.xml"], sp_files
    sp = {f: xparse(files[f]) for f in sp_files}
    files["Stories/Story_u161a.xml"] = new_title(files["Stories/Story_u161a.xml"])

    n_body = 2 + sum(s["pages"] for s in TX.SECTIONS)      # содержание + периодичность + разделы
    assert n_body % 2 == 0
    n_spreads = n_body // 2
    base = sp["Spreads/Spread_u984.xml"]; new_sp_files = []
    for k in range(2, n_spreads + 1):
        r = copy.deepcopy(base); s = r.find("Spread"); s.set("Self", f"{PFX}sp{k}")
        for el in list(s):
            if el.tag not in ("Page", "FlattenerPreference"): s.remove(el)
        for pg, lr in zip(s.findall("Page"), "LR"): pg.set("Self", f"{PFX}pg{k}{lr}")
        m = mat(s.get("ItemTransform")); m[5] = SP_STEP * k; s.set("ItemTransform", " ".join(fnum(v, 10) for v in m))
        fn = f"Spreads/Spread_{PFX}sp{k}.xml"; new_sp_files.append(fn); sp[fn] = r
    last = sp["Spreads/Spread_u167d.xml"].find("Spread")
    m = mat(last.get("ItemTransform")); m[5] = SP_STEP * (n_spreads + 1); last.set("ItemTransform", " ".join(fnum(v, 10) for v in m))
    all_sp = ["Spreads/Spread_u1611.xml", "Spreads/Spread_u984.xml"] + new_sp_files + ["Spreads/Spread_u167d.xml"]
    pages = [TPage(pe, sp[f].find("Spread")) for f in all_sp for pe in sp[f].find("Spread").findall("Page")]
    for i, p in enumerate(pages, 1):
        p.el.set("Name", str(i)); assert abs(p.w - PW) < 0.01 and abs(p.h - PH) < 0.01
    npages = len(pages); assert npages == n_body + 2
    mp = pages[1].el.find("MarginPreference")
    M_TOP, M_BOT, M_OUT, M_IN = (float(mp.get(a)) for a in ("Top", "Bottom", "Right", "Left"))
    FW = PW - M_OUT - M_IN; FH = PH - M_TOP - M_BOT
    def area(pno):             # поле набора страницы (координаты страницы)
        left = pno % 2 == 0
        x1 = M_OUT if left else M_IN
        return x1, M_TOP, x1 + FW, M_TOP + FH

    new_stories = []; frames_by_page = {}; pdf_items = {}
    def add_frame(pno, fid, sid, box, **kw):
        pg = pages[pno - 1]; X1, Y1 = pg.S(box[0], box[1]); X2, Y2 = pg.S(box[2], box[3])
        pg.spread.append(etree.fromstring(frame_xml(fid, sid, X1, Y1, X2, Y2, **kw)))

    # ---- стр. 2: содержание
    pno = 2; ax1, ay1, ax2, ay2 = area(pno)
    ptitle = [dict(st=st_ctitle, lines=[[("Содержание журнала", "Bold")]])]
    th = para_height(ptitle[0]) + 3 * MM
    sid = f"{PFX}Ct"; files[f"Stories/Story_{sid}.xml"] = text_story(sid, ptitle); new_stories.append(sid)
    add_frame(pno, f"{PFX}CtF", sid, (ax1, ay1, ax2, ay1 + th), name="Содержание – заголовок")
    pdf_items.setdefault(pno, []).append(("text", (ax1, ay1, ax2, ay1 + th), ptitle, "TopAlign"))
    TC = contents_table(FW, FH - th)
    sid = f"{PFX}Cs"; files[f"Stories/Story_{sid}.xml"] = table_story(sid, TC, f"{PFX}CsT"); new_stories.append(sid)
    add_frame(pno, f"{PFX}CsF", sid, (ax1, ay1 + th, ax2, ay2), name="Содержание – таблица")
    pdf_items[pno].append(("table", (ax1, ay1 + th), TC, list(range(len(TC.rows)))))

    # ---- стр. 3: периодичность
    pno = 3; ax1, ay1, ax2, ay2 = area(pno)
    paras = [dict(st=st_ptitle, lines=wrap_bal([(" ".join(TX.PERIOD_TITLE), "Bold")], FW, 11))]
    for n, t in TX.PERIOD:
        lines = wrap([(t, "Regular")], FW - PER_LI, 10.5)
        lines[0] = [(n + "\t", "Regular")] + lines[0]
        paras.append(dict(st=st_pitem, lines=lines, num=True))
    sid = f"{PFX}Pr"; files[f"Stories/Story_{sid}.xml"] = text_story(sid, paras); new_stories.append(sid)
    # отбивка после заголовка — через SpaceAfter стиля заголовка
    add_frame(pno, f"{PFX}PrF", sid, (ax1, ay1, ax2, ay2), name="Периодичность проверок")
    pdf_items.setdefault(pno, []).append(("text", (ax1, ay1, ax2, ay2), paras, "TopAlign"))

    # ---- разделы
    pno = 4; report = []
    for si, sec in enumerate(TX.SECTIONS, 1):
        ax1, ay1, ax2, ay2 = area(pno)
        hp = [dict(st=st_sec, lines=wrap_bal([(f"Раздел {sec['roman']}.", "Bold"), (" " + sec["text"], "Regular")], FW, 12)),
              dict(st=st_ref, lines=wrap_bal([(sec["ref"], "Italic")], FW, 10.5))]
        hb = sum(para_height(p) for p in hp) + (STYLES[st_ref]["lead"] - (ASC + DESC) * 10.5) + 4 * MM
        T, n1, nn, H = section_table(sec, FW, FH, hb)
        hid, tsid = f"{PFX}H{si}", f"{PFX}S{si}"
        files[f"Stories/Story_{hid}.xml"] = text_story(hid, hp); new_stories.append(hid)
        files[f"Stories/Story_{tsid}.xml"] = table_story(tsid, T, f"{PFX}T{si}"); new_stories.append(tsid)
        t_first = H + NUM_H + n1 * ROW
        ttop = ay2 - t_first
        add_frame(pno, f"{PFX}HF{si}", hid, (ax1, ay1, ax2, ttop - 1.5 * MM), vj="CenterAlign", name=f"Раздел {sec['roman']} – заголовок")
        pdf_items.setdefault(pno, []).append(("text", (ax1, ay1, ax2, ttop - 1.5 * MM), hp, "CenterAlign"))
        fids = [f"{PFX}TF{si}_{k}" for k in range(sec["pages"])]
        r0 = 2
        for k in range(sec["pages"]):
            p_ = pno + k; bx1, by1, bx2, by2 = area(p_)
            n = n1 if k == 0 else nn
            top = ttop if k == 0 else by1
            add_frame(p_, fids[k], tsid, (bx1, top, bx2, by2), prev=fids[k - 1] if k else "n",
                      nxt=fids[k + 1] if k + 1 < sec["pages"] else "n", name=f"Раздел {sec['roman']} – таблица")
            pdf_items.setdefault(p_, []).append(("table", (bx1, top), T, [0, 1] + list(range(r0, r0 + n))))
            r0 += n
        assert r0 == len(T.rows)
        report.append((sec["roman"], pno, pno + sec["pages"] - 1, sec["pages"], n1, nn, H / MM, (ttop - ay1) / MM))
        pno += sec["pages"]
    assert pno == npages

    for f in all_sp: files[f] = xdump(sp[f])
    # ---- designmap
    i0 = order.index("Spreads/Spread_u984.xml")
    for j, fn in enumerate(new_sp_files): order.insert(i0 + 1 + j, fn)
    for sid in new_stories: order.append(f"Stories/Story_{sid}.xml")
    a = '\t<idPkg:Spread src="Spreads/Spread_u984.xml" />\n'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Spread src="{fn}" />\n' for fn in new_sp_files))
    m = re.search(r'StoryList="([^"]*)"', dm); sl = m.group(1).split(); assert sl[-1] == "uaa"
    dm = dm[:m.start()] + f'StoryList="{" ".join(sl[:-1] + new_stories + ["uaa"])}"' + dm[m.end():]
    a = '\t<idPkg:Story src="Stories/Story_u9a9.xml" />\n'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Story src="Stories/Story_{sid}.xml" />\n' for sid in new_stories))
    sec = re.search(r"<Section [^>]*>", dm).group(0)
    assert 'PageStart="u1616"' in sec and pages[0].self == "u1616"
    sec2 = re.sub(r' Length="\d+"', f' Length="{npages}"', sec)
    sec2 = re.sub(r'AlternateLayoutLength="\d+"', f'AlternateLayoutLength="{npages}"', sec2)
    dm = dm.replace(sec, sec2)
    assert re.search(r'<Section [^>]*>\s*<Properties>\s*<PageNumberStyle type="enumeration">Arabic</PageNumberStyle>', dm)
    files["designmap.xml"] = dm.encode("utf-8")
    # ---- стили (заголовок периодичности — с отбивкой после)
    rg = styles_root.find("RootParagraphStyleGroup")
    have = {el.get("Self") for el in rg.iter("ParagraphStyle")}
    for nm in sorted(STYLES):
        assert f"ParagraphStyle/{nm}" not in have
        x = style_xml(nm)
        if nm == st_ptitle: x = x.replace('SpaceAfter="0"', f'SpaceAfter="{fnum(PER_SA)}"')
        rg.append(etree.fromstring(x))
    files["Resources/Styles.xml"] = xdump(styles_root)

    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, NAME + ".idml")
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 23, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)

    # шаблонные фреймы стр. 1 и последней (для PDF)
    tplf = {}
    for pno in (1, npages):
        pg = pages[pno - 1]
        for el in pg.spread:
            if el.tag not in ("TextFrame", "Rectangle") or (el.get("Self") or "").startswith(PFX): continue
            box = item_box(el, pg)
            if not (-1 < (box[0] + box[2]) / 2 < PW): continue
            if el.tag == "TextFrame":
                tplf.setdefault(pno, []).append(dict(sid=el.get("ParentStory"), box=box,
                                                     paras=tpl_story(files[f"Stories/Story_{el.get('ParentStory')}.xml"], styles_root)))
            else:
                link = el.find(".//Link")
                tplf.setdefault("rect", []).append(dict(pno=pno, box=box, uri=link.get("LinkResourceURI") if link is not None else ""))
    geo = dict(PW=PW, PH=PH, npages=npages, FW=FW, FH=FH)
    return out, pdf_items, tplf, geo, report

PER_SA = 10.0

# ---------------------------------------------------------------- PDF
def draw_table(c, Y, ox, oy, T, rows):
    ys = {}; y = 0.0
    for r in rows: ys[r] = y; y += T.rows[r]
    for d in T.cells:
        if d["r"] in ys and d.get("fill"):
            x1 = ox + T.xs[d["c"]]; x2 = ox + T.xs[d["c"] + d["cs"]]; y1 = oy + ys[d["r"]]
            c.setFillColorCMYK(0, 0, 0, d["fill"] / 100); c.rect(x1, Y(y1 + T.rows[d["r"]]), x2 - x1, T.rows[d["r"]], stroke=0, fill=1)
    c.setFillColorCMYK(0, 0, 0, 1)
    for x1, y1, x2, y2, w in T.strokes(rows):
        c.setLineWidth(w); c.line(ox + x1, Y(oy + y1), ox + x2, Y(oy + y2))
    for d in T.cells:
        if d["r"] not in ys or not d["text"]: continue
        s = STYLES[d["st"]]; dy = ys[d["r"]] - T.ys[d["r"]]
        for t, xl, b, wg in T.layout(d):
            c.setFont(font(wg), s["size"]); c.drawString(ox + xl, Y(oy + b + dy), t)

def draw_text(c, Y, box, paras, vj):
    x1, y1, x2, y2 = box
    # высота блока: от верха первой строки (базовая − асцент) до низа последней (базовая + десцент)
    bl = []; b = None
    for pi, p in enumerate(paras):
        s = STYLES[p["st"]]
        for li, ln in enumerate(p["lines"]):
            if b is None: b = ASC * s["size"]
            else: b += s["lead"] + (PER_SA if (li == 0 and pi > 0 and paras[pi - 1]["st"] == st_ptitle) else 0)
            bl.append((b, p, li, ln))
    last_s = STYLES[bl[-1][1]["st"]]["size"]
    blk = bl[-1][0] + DESC * last_s
    off = {"TopAlign": 0.0, "CenterAlign": ((y2 - y1) - blk) / 2}[vj]
    for b, p, li, ln in bl:
        s = STYLES[p["st"]]; size = s["size"]
        segs = []; x = s["li"] + (s["fli"] if li == 0 else 0.0)
        for t, wg in ln:
            if "\t" in t:
                a, rest = t.split("\t", 1)
                if a: segs.append((x, a, wg, False)); x += sw(a, wg, size)
                x = s["li"]; t = rest
                if not t: continue
            segs.append((x, t, wg, True)); x += sw(t, wg, size)
        end = x
        last_line = li == len(p["lines"]) - 1
        add = 0.0
        if s["al"] == "J" and not last_line:
            nsp = sum(t.count(" ") for _, t, _, j in segs if j)
            add = ((x2 - x1) - end) / nsp if nsp else 0.0
            assert add >= -1e-6, (end, x2 - x1)
        shiftx = {"C": ((x2 - x1) - end) / 2, "R": (x2 - x1) - end}.get(s["al"], 0.0)
        shift = 0.0
        for xx, t, wg, j in segs:
            c.setFont(font(wg), size)
            if not add or not j:
                c.drawString(x1 + shiftx + xx + shift, Y(y1 + off + b), t); continue
            cx = x1 + xx + shift
            for i, w in enumerate(t.split(" ")):
                if i: cx += sw(" ", wg, size) + add; shift += add
                if w: c.drawString(cx, Y(y1 + off + b), w); cx += sw(w, wg, size)
    return y1 + off + blk

def build_pdf(pdf_items, tplf, geo, path):
    from urllib.parse import unquote
    PW, PH = geo["PW"], geo["PH"]
    c = canvas.Canvas(path, pagesize=(PW, PH), initialFontName=font("Regular"), initialFontSize=9)
    c.setTitle("Журнал эксплуатации систем противопожарной защиты"); c.setAuthor(""); c.setCreator("")
    Y = lambda y: PH - y
    over = []
    for pno in range(1, geo["npages"] + 1):
        c.setFillColorCMYK(0, 0, 0, 1); c.setStrokeColorCMYK(0, 0, 0, 1); c.setLineCap(0)
        for it in pdf_items.get(pno, []):
            if it[0] == "table":
                _, (ox, oy), T, rows = it; draw_table(c, Y, ox, oy, T, rows)
                bot = oy + sum(T.rows[r] for r in rows)
                if bot > geo["PH"] - 36 + 0.01: over.append((pno, "table", bot))
            else:
                _, box, paras, vj = it
                bot = draw_text(c, Y, box, paras, vj)
                if bot > box[3] + 0.01: over.append((pno, "text", bot, box[3]))
        for fr in tplf.get(pno, []):
            x1, y1, x2, y2 = fr["box"]; b = y1; first = True
            for p, lines in compose(fr["paras"], x2 - x1):
                for li_, ln in enumerate(lines):
                    sizes = [r["size"] for r in ln if r["t"]] or [p.get("end_size", p["runs"][-1]["size"] if p["runs"] else p["size0"])]
                    smax = max(sizes)
                    b = (b + ASC * smax) if first else (b + 1.2 * smax); first = False
                    ind = p["fli"] if li_ == 0 else 0.0
                    xpos = ind; segs = []
                    for r in ln:
                        if r.get("tab_to") is not None: xpos = r["tab_to"]; continue
                        segs.append((xpos, r)); xpos += sw(r["t"], r["wg"], r["size"], r["tr"])
                    while segs and segs[-1][1]["t"] == " ": segs.pop()
                    end = segs[-1][0] + sw(segs[-1][1]["t"], segs[-1][1]["wg"], segs[-1][1]["size"], segs[-1][1]["tr"]) if segs else ind
                    shift = {"CenterAlign": ((x2 - x1) + ind) / 2 - (ind + end) / 2, "RightAlign": (x2 - x1) - end}.get(p["al"], 0.0)
                    for xx, r in segs: draw_run(c, x1 + xx + shift, Y(b), r)
        for rc in tplf.get("rect", []):
            if rc["pno"] != pno: continue
            x1, y1, x2, y2 = rc["box"]
            c.saveState(); c.setStrokeColorCMYK(0, 0, 0, 0.45); c.setLineWidth(0.75); c.setDash(4, 3)
            c.rect(x1, Y(y2), x2 - x1, y2 - y1); c.setDash()
            c.setFillColorCMYK(0, 0, 0, 0.55)
            nm = unquote(rc["uri"].rsplit("/", 1)[-1]) if rc["uri"] else "PDF"
            for i, t in enumerate(["Место связанного PDF:", nm, "(вставка заказчика, в InDesign – по ссылке)"]):
                c.setFont(font("Italic" if i == 2 else "Regular"), 10)
                c.drawCentredString((x1 + x2) / 2, Y((y1 + y2) / 2 - 12 + i * 13), t)
            c.restoreState()
        c.showPage()
    c.save()
    return over

if __name__ == "__main__":
    idml, items, tplf, geo, report = main()
    pdf = idml[:-5] + ".pdf"
    over = build_pdf(items, tplf, geo, pdf)
    print("IDML:", idml, "| PDF:", pdf, "| страниц", geo["npages"])
    for r in report: print("  разд. %s: стр. %d–%d (%d), строк на 1-й %d, на следующих %d; шапка %.1f мм; заголовок %.1f мм" % r)
    print("  выход за поле:", over or "нет")
    for w in WARN: print("  !", w)

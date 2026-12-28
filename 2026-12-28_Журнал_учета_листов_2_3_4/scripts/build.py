# -*- coding: utf-8 -*-
"""«Журнал предварительного учета листов» — продолжение: журналы № 2 и № 3 по 100 страниц,
сквозная нумерация строк после первого журнала (1–4704). Вёрстка 1 к 1 по PDF первого журнала.

python3 -I build.py -> out/Zhurnal_ucheta_listov_2.(idml|pdf), out/Zhurnal_ucheta_listov_3.(idml|pdf)

Страницы журнала (100, развороты, A4):
  1 обложка · 2 пусто · 3 титул · 4–97 таблица (94 стр. × 48 строк = 4512 номеров) · 98 «прошнуровано» · 99–100 пусто.
Колонцифры как в исходнике: на стр. 4 – «2», на стр. 97 – «95» (стр. 3 = 1), полужирный Cambria 9 у наружного края.
Таблица — ОДНА таблица InDesign в ОДНОЙ истории, фреймы цепочкой по 94 страницам, шапка повторяется."""
import os, sys, re, zipfile, base64
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/home/claude/pr2")
import flow as F
from flow import f4, esc, xmlb, style, STYLES
from lxml import etree
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics

TPL = "/home/claude/pz/in/template.idml"      # родной IDML InDesign 18.4 заказчицы — ресурсы, шрифты, цвета
PW, PH = 595.275590551, 841.889763778
X0, X1 = 36.25, 559.03                          # таблица по исходнику
Y0 = 36.25
COLS = [75.37 - 36.25, 180.25 - 75.37, 285.13 - 180.25, 421.19 - 285.13, 559.03 - 421.19]
HDR_H = 20.39
ROWS = 48
ROW_H = (804.99 - Y0 - HDR_H) / ROWS            # 15.5906
TABLE_PAGES = 94
NPAGES = 100
HEAD = [["№", "листа"], ["№ м.к., гриф"], ["Дата"], ["Кому выдан"], ["Примечание"]]
TITLE = ["ЖУРНАЛ ", "предварительного учета листов", "акционерного общества ",
         "Тураевского машиностроительного ", "конструкторского бюро  «Союз»"]

S_TITLE = style("ЖПУ заголовок", 24, "Bold", "C", 28.8)
S_INV = style("ЖПУ инв", 12, "Regular", "L", 14.4)
S_NACH = style("ЖПУ начат", 14, "Bold", "L", 27.0)
S_CELL = style("ЖПУ таблица", 11, "Regular", "C", 9.0)
S_TP = style("ЖПУ абзац таблицы", 11, "Regular", "L", 9.0)
S_CERT = style("ЖПУ заверение", 11.47, "Regular", "L", 27.54)
S_NOTE = style("ЖПУ подстрочная", 7.94, "Regular", "R", 9.5)
S_PNUM = style("ЖПУ колонцифра", 9, "Bold", "L", 10.8)
CERT = ["В журнале прошнуровано, пронумеровано и скреплено ",
        "печатью ___________________________________листов / страниц",
        "«_________»___________________________________________20_________г.",
        "Ф.И.О., должность, подпись ___________________________________",
        "_____________________________________________________________________",
        "М.П."]
BLOCK = os.path.join(HERE, "produkciya_blok.pdf")   # блок «Продукция соответствует…» + знак 16+ (вектор из исходника)
BLOCK_BOX = (135.0, 612.0, 305.0, 166.0)

# ---------------------------------------------------------------- IDML: текст
def runs_xml(text, extra=""):
    return (f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
            f'<Content>{esc(text).replace(F.LS, "&#x2028;")}</Content>{extra}</CharacterStyleRange>')

def story(sid, paras):
    """paras: [(style, text, attrs)]"""
    body = ""
    for k, (st, text, a) in enumerate(paras):
        br = "<Br/>" if k < len(paras) - 1 else ""
        if text == "<PN>":
            inner = ('<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                     '<Content><?ACE 18?></Content></CharacterStyleRange>')
        else:
            inner = runs_xml(text, br)
        body += f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(st)}"{a}>{inner}</ParagraphStyleRange>'
    return wrap_story(sid, body)

def wrap_story(sid, body):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'
            f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
            '<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" '
            'StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            '<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            + body + '</Story></idPkg:Story>').encode("utf-8")

def table_story(sid, first_no):
    SOL = "StrokeStyle/$ID/Solid"
    e = "".join(f' {nm}EdgeStrokeWeight="0.5" {nm}EdgeStrokeColor="Color/Black" {nm}EdgeStrokeType="{SOL}" {nm}EdgeStrokeTint="100"'
                for nm in ("Top", "Left", "Bottom", "Right"))
    cellattrs = (f'CellType="TextTypeCell" AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" '
                 f'VerticalJustification="CenterAlign" FirstBaselineOffset="CapHeight" ClipContentToTextCell="false" '
                 f'TextTopInset="0" TextLeftInset="2" TextBottomInset="0" TextRightInset="2"{e}')
    psr = f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(S_CELL)}">'
    empty = psr + '<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"/></ParagraphStyleRange>'
    nr = 1 + ROWS * TABLE_PAGES; tid = sid + "T"
    out = [f'<Table Self="{tid}" HeaderRowCount="1" FooterRowCount="0" BodyRowCount="{nr - 1}" ColumnCount="5" '
           f'AppliedTableStyle="TableStyle/$ID/[Basic Table]" TableDirection="LeftToRightDirection" SpaceBefore="0" SpaceAfter="0" '
           f'HeaderRegionsRepeat="true" SkipFirstHeader="false">']
    for r in range(nr):
        h = HDR_H if r == 0 else ROW_H
        out.append(f'<Row Self="{tid}Row{r}" Name="{r}" SingleRowHeight="{f4(h)}" MinimumHeight="{f4(h)}" AutoGrow="false"/>')
    for c, w in enumerate(COLS):
        out.append(f'<Column Self="{tid}Column{c}" Name="{c}" SingleColumnWidth="{f4(w)}"/>')
    for r in range(nr):
        for c in range(5):
            if r == 0: content = psr + runs_xml(F.LS.join(HEAD[c])) + "</ParagraphStyleRange>"
            elif c == 0: content = psr + runs_xml(str(first_no + r - 1)) + "</ParagraphStyleRange>"
            else: content = empty
            out.append(f'<Cell Self="{tid}i{c}i{r}" Name="{c}:{r}" RowSpan="1" ColumnSpan="1" {cellattrs}>{content}</Cell>')
    out.append("</Table>")
    body = (f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(S_TP)}">'
            f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">{"".join(out)}'
            f'</CharacterStyleRange></ParagraphStyleRange>')
    return wrap_story(sid, body)

# ---------------------------------------------------------------- IDML: фреймы
def frame(fid, sid, layer, box, prev="n", nxt="n", vj="TopAlign", fbo="LeadingOffset"):
    x1, y1, x2, y2 = box
    pp = "".join(f'<PathPointType Anchor="{f4(x)} {f4(y)}" LeftDirection="{f4(x)} {f4(y)}" RightDirection="{f4(x)} {f4(y)}"/>'
                 for x, y in ((x1, y1), (x1, y2), (x2, y2), (x2, y1)))
    return (f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="{prev}" NextTextFrame="{nxt}" ContentType="TextType" '
            f'ItemLayer="{layer}" Locked="false" Visible="true" Name="$ID/" ItemTransform="1 0 0 1 0 0" '
            f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
            f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray>'
            f'</GeometryPathType></PathGeometry></Properties>'
            f'<TextFramePreference TextColumnCount="1" TextColumnFixedWidth="{f4(x2 - x1)}" FirstBaselineOffset="{fbo}" '
            f'VerticalJustification="{vj}" AutoSizingType="Off" IgnoreWrap="false"><Properties><InsetSpacing type="list">'
            f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
            f'<ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference>'
            f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
            f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference></TextFrame>')

def page_xml(pid, name, left, master, layer_unused=None):
    tx = -PW if left else 0.0
    return (f'<Page Self="{pid}" AppliedAlternateLayout="n" LayoutRule="Off" SnapshotBlendingMode="IgnoreLayoutSnapshots" OptionalPage="false" '
            f'GeometricBounds="0 0 {f4(PH)} {f4(PW)}" ItemTransform="1 0 0 1 {f4(tx)} {f4(-PH / 2)}" Name="{name}" '
            f'AppliedTrapPreset="TrapPreset/$ID/kDefaultTrapStyleName" OverrideList="" AppliedMaster="{master}" MasterPageTransform="1 0 0 1 0 0" '
            f'TabOrder="" GridStartingPoint="TopOutside" UseMasterGrid="true">'
            f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{f4(Y0)}" Bottom="{f4(PH - 804.99)}" Left="{f4(X0)}" '
            f'Right="{f4(PW - X1)}" ColumnDirection="Horizontal" ColumnsPositions="0 {f4(X1 - X0)}"/></Page>')

def build(no, first_no, out):
    z = zipfile.ZipFile(TPL); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    dm = files["designmap.xml"].decode("utf-8")
    layer = re.search(r'<Layer Self="([^"]+)"', dm).group(1)
    P = f"uj{no}"
    sto = {}
    # --- мастер A: колонцифры (полужирный Cambria 9) у наружного края, как в исходнике
    msx = etree.fromstring(files["MasterSpreads/MasterSpread_ucf.xml"]); mse = msx.find("MasterSpread")
    for el in list(mse):
        if el.tag != "Properties": mse.remove(el)
    mse.set("PageCount", "2"); mse.set("Name", "A-Колонцифры"); mse.set("BaseName", "Колонцифры")
    for left in (True, False):
        mse.append(etree.fromstring(page_xml(f"{P}M{'L' if left else 'R'}", "A", left, "n")))
    pn_base = 816.39
    for left in (True, False):
        sid = f"{P}PN{'L' if left else 'R'}"
        al = ' Justification="LeftAlign"' if left else ' Justification="RightAlign"'
        sto[sid] = story(sid, [(S_PNUM, "<PN>", al)])
        x1, x2 = (34.0 - PW, 34.0 - PW + 60) if left else (561.26 - 60, 561.26)
        y1 = pn_base - 10.8 - PH / 2
        mse.append(etree.fromstring(frame(f"{sid}F", sid, layer, (x1, y1, x2, y1 + 14))))
    files["MasterSpreads/MasterSpread_ucf.xml"] = xmlb(msx)
    # --- страницы
    def spread(k, pages, items, binding):
        sid_ = f"{P}Sp{k}"
        x = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<idPkg:Spread xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'
             f'<Spread Self="{sid_}" PageTransitionType="None" PageTransitionDirection="NotApplicable" PageTransitionDuration="Medium" '
             f'ShowMasterItems="true" PageCount="{len(pages)}" BindingLocation="{binding}" SpreadHidden="false" AllowPageShuffle="true" '
             f'ItemTransform="1 0 0 1 0 {f4(k * (PH + 30))}" FlattenerOverride="Default">'
             '<FlattenerPreference LineArtAndTextResolution="300" GradientAndMeshResolution="150" ClipComplexRegions="false" '
             'ConvertAllStrokesToOutlines="false" ConvertAllTextToOutlines="false"><Properties><RasterVectorBalance type="double">50'
             '</RasterVectorBalance></Properties></FlattenerPreference>'
             + "".join(pages) + "".join(items) + '</Spread></idPkg:Spread>')
        fn = f"Spreads/Spread_{sid_}.xml"; files[fn] = x.encode("utf-8"); return fn
    def box(pno, x1, y1, x2, y2):          # координаты страницы -> разворота
        dx = -PW if pno % 2 == 0 else 0.0
        return (x1 + dx, y1 - PH / 2, x2 + dx, y2 - PH / 2)
    page_items = {p: [] for p in range(1, NPAGES + 1)}
    # обложка и титул
    for pno in (1, 3):
        sid = f"{P}Ti{pno}"; sto[sid] = story(sid, [(S_TITLE, t, "") for t in TITLE])
        page_items[pno].append(frame(f"{sid}F", sid, layer, box(pno, X0, 333.31 - 28.8, X1, 333.31 - 28.8 + 28.8 * 5 + 10)))
    sid = f"{P}Inv"; sto[sid] = story(sid, [(S_INV, "   ИНВ. № __________", "")])
    page_items[3].append(frame(f"{sid}F", sid, layer, box(3, 463.08, 74.13 - 14.4, 575.0, 74.13 + 6)))
    sid = f"{P}Na"
    sto[sid] = story(sid, [(S_NACH, "Начат:      «____»  _______________ 20____ г.", ""),
                           (S_NACH, "Окончен: «____»  _______________ 20____ г.", ""),
                           (S_NACH, "На ______ листах .", "")])
    page_items[3].append(frame(f"{sid}F", sid, layer, box(3, 327.69, 679.87 - 27, 575.0, 733.88 + 8)))
    # таблица: одна история, фреймы цепочкой
    sid = f"{P}Tab"; sto[sid] = table_story(sid, first_no)
    tp = list(range(4, 4 + TABLE_PAGES)); fids = [f"{sid}F{p}" for p in tp]
    for i, p in enumerate(tp):
        page_items[p].append(frame(fids[i], sid, layer, box(p, X0, Y0, X1, Y0 + HDR_H + ROWS * ROW_H + 0.3),
                                   prev=fids[i - 1] if i else "n", nxt=fids[i + 1] if i + 1 < len(fids) else "n"))
    # «прошнуровано»
    cp = 4 + TABLE_PAGES
    sid = f"{P}Ce"
    sto[sid] = story(sid, [(S_CERT, t, ' LeftIndent="267.58"' if t == "М.П." else "") for t in CERT])
    page_items[cp].append(frame(f"{sid}F", sid, layer, box(cp, 139.09, 441.21 - 27.54, 445.0, 584.2 + 8)))
    sid = f"{P}No"; sto[sid] = story(sid, [(S_NOTE, "(нужное подчеркнуть)", "")])
    page_items[cp].append(frame(f"{sid}F", sid, layer, box(cp, 300.0, 478.28 - 9.5, 420.4, 478.28 + 4)))
    bx, by, bw, bh = BLOCK_BOX
    ids = F.Ids(f"{P}B")
    rect = F.obj_xml(dict(pdf=BLOCK, w=bw, h=bh), ids)
    cx1, cy1, _, _ = box(cp, bx, by, bx, by)
    rect = rect.replace('ItemTransform="1 0 0 1 ', f'ItemLayer="{layer}" ItemTransform="1 0 0 1 ', 1)
    rect = re.sub(r'(<Rectangle [^>]*ItemTransform=")1 0 0 1 [^"]+"', lambda m: m.group(1) + f'1 0 0 1 {f4(cx1 + bw / 2)} {f4(cy1 + bh / 2)}"', rect, count=1)
    page_items[cp].append(rect)
    # развороты: [1] [2 3] ... [98 99] [100]
    new_sp = []
    def pg(p):
        m = "ucf" if 4 <= p < 4 + TABLE_PAGES else "n"
        return page_xml(f"{P}Pg{p}", str(p), p % 2 == 0, m)
    new_sp.append(spread(1, [pg(1)], page_items[1], 0))
    k = 2
    for a in range(2, NPAGES, 2):
        new_sp.append(spread(k, [pg(a), pg(a + 1)], page_items[a] + page_items[a + 1], 1)); k += 1
    new_sp.append(spread(k, [pg(NPAGES)], page_items[NPAGES], 1))
    # --- стили, настройки
    sx = etree.fromstring(files["Resources/Styles.xml"]); rg = sx.find("RootParagraphStyleGroup")
    for nm in STYLES:
        if not nm.startswith("ЖПУ"): continue
        rg.append(etree.fromstring(F.style_xml(nm)))
    files["Resources/Styles.xml"] = xmlb(sx)
    px = etree.fromstring(files["Resources/Preferences.xml"]); dp = px.find("DocumentPreference")
    dp.set("PageWidth", f4(PW)); dp.set("PageHeight", f4(PH)); dp.set("PagesPerDocument", str(NPAGES)); dp.set("FacingPages", "true")
    for k_, v in (("Top", Y0), ("Bottom", PH - 804.99), ("Left", X0), ("Right", PW - X1)): px.find("MarginPreference").set(k_, f4(v))
    files["Resources/Preferences.xml"] = xmlb(px)
    # --- designmap
    old_sp = re.findall(r'<idPkg:Spread src="([^"]+)" />', dm); old_st = re.findall(r'<idPkg:Story src="([^"]+)" />', dm)
    for f in old_sp + old_st + ["MasterSpreads/MasterSpread_u130c.xml"]:
        files.pop(f, None)
    dm = re.sub(r'\t<idPkg:Spread src="[^"]+" />\n', "", dm)
    dm = re.sub(r'\t<idPkg:Story src="[^"]+" />\n', "", dm)
    dm = dm.replace('\t<idPkg:MasterSpread src="MasterSpreads/MasterSpread_u130c.xml" />\n', "")
    a = '\t<idPkg:MasterSpread src="MasterSpreads/MasterSpread_ucf.xml" />\n'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Spread src="{f}" />\n' for f in new_sp))
    a = re.search(r'\t<idPkg:BackingStory src="[^"]+" />\n', dm).group(0)
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Story src="Stories/Story_{s}.xml" />\n' for s in sto))
    dm = re.sub(r'StoryList="[^"]*"', f'StoryList="{" ".join(list(sto) + ["uaa"])}"', dm, count=1)
    dm = re.sub(r' Name="[^"]*\.indd"', f' Name="Журнал предварительного учета листов {no}.indd"', dm, count=1)
    # нумерация: разд. 1 – стр. 1–2 (i, ii, не печатаются); разд. 2 – с титула, стр. 3 = 1 (как в исходнике: стр. 4 = «2»)
    sec_old = re.search(r"<Section .*?</Section>", dm, re.S).group(0)
    alt = re.search(r'AlternateLayout="([^"]*)"', sec_old).group(1)
    def sec(self_, start, length, num_start, style_, cont):
        ns = "" if cont else f' PageNumberStart="{num_start}"'
        return (f'<Section Self="{self_}" Length="{length}" AlternateLayoutLength="{NPAGES}" AlternateLayout="{esc(alt)}" Name="" '
                f'ContinueNumbering="{"true" if cont else "false"}"{ns} IncludeSectionPrefix="false" Marker="" PageStart="{start}" SectionPrefix="">'
                f'\n\t\t<Properties>\n\t\t\t<PageNumberStyle type="enumeration">{style_}</PageNumberStyle>\n\t\t</Properties>\n\t</Section>')
    dm = dm.replace(sec_old, sec("uce", f"{P}Pg1", 2, 1, "LowerRoman", True) + "\n\t" +
                    sec(f"{P}Sec2", f"{P}Pg3", NPAGES - 2, 1, "Arabic", False))
    files["designmap.xml"] = dm.encode("utf-8")
    for s, x in sto.items(): files[f"Stories/Story_{s}.xml"] = x
    order = [o for o in order if o in files]
    i0 = order.index("MasterSpreads/MasterSpread_ucf.xml")
    for j, f in enumerate(new_sp): order.insert(i0 + 1 + j, f)
    order += [f"Stories/Story_{s}.xml" for s in sto]
    assert order[0] == "mimetype" and len(set(order)) == len(order)
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 28, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)

# ---------------------------------------------------------------- PDF (проверочный, те же координаты)
def build_pdf(first_no, path, title):
    c = canvas.Canvas(path, pagesize=(PW, PH), initialFontName="Cambria-Regular", initialFontSize=11)
    c.setTitle(title); c.setAuthor(""); c.setCreator("")
    Y = lambda y: PH - y
    def ctext(t, size, wg, base):
        w = pdfmetrics.stringWidth(t.rstrip(" "), "Cambria-" + wg, size)
        c.setFont("Cambria-" + wg, size); c.drawString((X0 + X1) / 2 - w / 2, Y(base), t.rstrip(" "))
    def title_block():
        for i, t in enumerate(TITLE): ctext(t, 24, "Bold", 333.31 + 28.8 * i)
    no = first_no
    for p in range(1, NPAGES + 1):
        c.setFillColorCMYK(0, 0, 0, 1); c.setStrokeColorCMYK(0, 0, 0, 1)
        if p in (1, 3): title_block()
        if p == 3:
            c.setFont("Cambria-Regular", 12); c.drawString(463.08, Y(74.13), "   ИНВ. № __________")
            c.setFont("Cambria-Bold", 14)
            for t, b in zip(["Начат:      «____»  _______________ 20____ г.", "Окончен: «____»  _______________ 20____ г.",
                             "На ______ листах ."], (679.87, 706.87, 733.88)): c.drawString(327.69, Y(b), t)
        if 4 <= p < 4 + TABLE_PAGES:
            c.setLineWidth(0.5)
            xs = [X0]
            for w in COLS: xs.append(xs[-1] + w)
            ys = [Y0, Y0 + HDR_H] + [Y0 + HDR_H + ROW_H * (i + 1) for i in range(ROWS)]
            for y in ys: c.line(X0, Y(y), X1, Y(y))
            for x in xs: c.line(x, Y(ys[0]), x, Y(ys[-1]))
            c.setFont("Cambria-Regular", 11)
            for ci, h in enumerate(HEAD):
                cx = (xs[ci] + xs[ci + 1]) / 2
                bases = [46.22, 55.22] if len(h) == 2 else [50.72]
                for t, b in zip(h, bases): c.drawCentredString(cx, Y(b), t)
            for i in range(ROWS):
                c.drawCentredString((xs[0] + xs[1]) / 2, Y(Y0 + HDR_H + ROW_H * i + 12.07), str(no)); no += 1
            pnum = str(p - 2)
            c.setFont("Cambria-Bold", 9)
            if p % 2 == 0: c.drawString(34.0, Y(816.39), pnum)
            else: c.drawRightString(561.26, Y(816.39), pnum)
        if p == 4 + TABLE_PAGES:
            c.setFont("Cambria-Regular", 11.47)
            for i, t in enumerate(CERT):
                c.drawString(139.09 + (267.58 if t == "М.П." else 0), Y(441.21 + 27.54 * i), t)
            c.setFont("Cambria-Regular", 7.94); c.drawRightString(420.4, Y(478.28), "(нужное подчеркнуть)")
            bx, by, bw, bh = BLOCK_BOX
            F.draw_obj(c, dict(pdf=BLOCK, w=bw, h=bh), bx, Y(by + bh))
        c.showPage()
    c.save()
    return no - 1

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    first = 4705
    for no in (2, 3, 4):
        base = os.path.join(HERE, "out", f"Zhurnal_ucheta_listov_{no}")
        build(no, first, base + ".idml")
        last = build_pdf(first, base + ".pdf", f"Журнал предварительного учета листов № {no}")
        print(f"журнал {no}: номера {first}–{last}, страниц {NPAGES}")
        first = last + 1

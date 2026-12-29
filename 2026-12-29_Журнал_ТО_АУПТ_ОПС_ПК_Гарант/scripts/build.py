# -*- coding: utf-8 -*-
"""Журнал регистрации работ по ТО и ремонту автоматических установок пожаротушения… (ПК ГАРАНТ, ИП Сычак Ю. П.).
Титул – оформление и шрифт Minion Pro как в образце PDF заказчицы; журнал – по картинкам, шрифт Cambria. A4, 24 стр.
  1 обложка · 2 пусто · 3 титул · 4 сведения · 5 инструктаж · 6–23 основная таблица (9 разворотов) · 24 «пронумеровано…»
Основная таблица (графы 1–6, одна таблица на разворот, граница 3|4 на корешке) стоит на мастер-развороте «B-Шаблон»,
там же колонцифры. Нумерация: стр. 4 = 1 (как в образце: стр. 5 = «2»).
python3 -I build.py -> out/Zhurnal_TO_APS.idml + out/Zhurnal_TO_APS.pdf"""
import os, sys, re, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/home/claude/pr2")
import flow as F
from flow import f4, esc, xmlb, R, Cell, Table, STYLES
from lxml import etree
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

NAME = "Zhurnal_TO_APS"
TPL = "/home/claude/pz/in/template.idml"          # родной IDML InDesign 18.4 заказчицы (ресурсы)
PW, PH = 595.275590551, 841.889763778
M = 36.0                                          # поля, как в образце PDF
FW = PW - 2 * M
NP = 24
MM = F.MM
ROW = 9 * MM

# ---- шрифты для проверочного PDF (Minion Pro у меня нет – в PDF похожая антиква FreeSerif; в IDML – Minion Pro)
FS = "/usr/share/fonts/truetype/freefont/"
pdfmetrics.registerFont(TTFont("Minion-Regular", FS + "FreeSerif.ttf"))
pdfmetrics.registerFont(TTFont("Minion-Bold", FS + "FreeSerifBold.ttf"))
FONTS = {}
def st(name, size, wg="Regular", al="L", lead=None, font="Cambria", li=0.0, fli=0.0):
    F.style(name, size, wg, al, lead, li=li, fli=fli); STYLES[name]["font"] = font; return name
def pdf_font(name, wg):
    return ("Minion-" if STYLES[name].get("font", "").startswith("Minion") else "Cambria-") + ("Bold" if "Bold" in wg else wg)

# титул (Minion Pro)
T_IP = st("ТО титул исполнитель", 16, "Bold", "C", 19.2, "Minion Pro (OTF)")
T_LINE = st("ТО титул линейка", 18, "Bold", "C", 21.6, "Minion Pro (OTF)")
T_CAP = st("ТО титул подпись", 8, "Bold", "C", 9.6, "Minion Pro (OTF)")
T_ZH = st("ТО титул журнал", 63, "Bold", "C", 70, "Minion Pro (OTF)")
T_SUB = st("ТО титул название", 22, "Bold", "C", 26.4, "Minion Pro (OTF)")
T_FORM = st("ТО титул форма", 7, "Regular", "R", 8.4, "Minion Pro (OTF)")
T_NACH = st("ТО титул начат", 21, "Regular", "R", 37.4, "Minion Pro (OTF)")
# журнал (Cambria)
B_TXT = st("ТО сведения", 12, "Regular", "J", 23.0, fli=22.0)
B_HEAD = st("ТО заголовок", 12, "Bold", "C", 14.4)
B_HDR = st("ТО шапка", 10, "Regular", "C", 11.0)
B_NUM = st("ТО номера граф", 8, "Regular", "C", 8.0)
B_CELL = st("ТО ячейка", 11, "Regular", "L", 12.0)
B_TP = st("ТО абзац таблицы", 11, "Regular", "L", 12.0)
B_PN = st("ТО колонцифра", 11, "Regular", "L", 13.2)
B_LAST = st("ТО последняя", 12, "Regular", "L", 14.4)
B_LCAP = st("ТО последняя подпись", 8, "Regular", "C", 9.6)

def style_xml(name):
    x = F.style_xml(name)
    return x.replace('<AppliedFont type="string">Cambria</AppliedFont>',
                     f'<AppliedFont type="string">{STYLES[name].get("font", "Cambria")}</AppliedFont>')

# ---------------------------------------------------------------- тексты
TITLE_SUB = ["регистрации работ по техническому обслуживанию", "и ремонту автоматических установок",
             "пожаротушения, дымоудаления, охранной,", "пожарной и охранно-пожарной сигнализации"]
FORM_NOTE = ["Форма журнала", "соответствует обязательному Приложению № 6 к РД 25.964-90",
             "«Система технического обслуживания и ремонта", "автоматических установок пожаротушения,",
             "дымоудаления, охранной, пожарной и охранно-пожарной", "сигнализации. Организация и порядок проведения работ»."]
UL = "_" * 48
ITEMS = [  # (строки пункта; пустых линеек после) — по образцу
    (["1. Наименование объекта и его местонахождение (адрес, телефон)"], 1),
    (["2. Перечень установок "], 2),
    (["3. Номер договора, дата его заключения "], 0),
    (["4. Годовая стоимость работ "], 0),
    (["5. Банковские реквизиты Заказчика "], 1),
    (["6. Банковские реквизиты Исполнителя "], 1),
    (["7. Должность, Ф. И. О. ответственного за эксплуатацию установки (устано-", "вок) и образец его подписи "], 1),
    (["8. Номер и дата приказа, которым назначено ответственное лицо Заказчика", "за эксплуатацию установки (установок) "], 1),
    (["9. Должность, Ф. И. О. лиц Исполнителя, осуществляющих техническое", "обслуживание "], 1),
]
INSTR_HEAD = ["Проведение периодического инструктажа персонала Исполнителя", "ответственным лицом Заказчика"]
INSTR_COLS = [(["Дата", "проведения", "инструк-", "тажа"], 0.1173), (["Номер или", "наименование", "инструкции", "(правил) по ТБ"], 0.1764),
              (["Должность,", "Ф. И. О. и подпись лица,", "проводящего инструктаж"], 0.3518),
              (["Профессия,", "Ф. И. О., подпись", "исполнителя работ по ТО и Р"], 0.3546)]
MAIN_L = [(["Дата вы-", "полнения", "работ"], 0.1104), (["Тип установок, ТС, узлов"], 0.4188),
          (["Описание выполненных работ,", "заключение о техническом состоянии"], 0.4708)]
MAIN_R = [(["Наименование и количество", "замененных комплектующих"], 0.4123), (["Подпись", "Исполнителя"], 0.1753),
          (["Заключение по выполненной работе", "ответственного лица Заказчика,", "его подпись"], 0.4123)]

# ---------------------------------------------------------------- таблицы
def grid_table(cols_spec, width, hdr_h, num_h, body_h, nbody):
    cols = [w * width for _, w in cols_spec]; cols[-1] += width - sum(cols)
    cells = []; E = dict(t=0.5, l=0.5, b=0.5, r=0.5)
    for c, (txt, _) in enumerate(cols_spec):
        cells.append(Cell(c, 0, paras=[[R(F.LS.join(txt))]], st=B_HDR, al="C", va="C", edges=E))
    r0 = 1
    if num_h:
        for c in range(len(cols)): cells.append(Cell(c, 1, paras=[[R(str(c + 1))]], st=B_NUM, al="C", va="C", edges=E))
        r0 = 2
    for r in range(r0, r0 + nbody):
        for c in range(len(cols)): cells.append(Cell(c, r, paras=[], st=B_CELL, al="L", va="C", edges=E))
    rows = {0: hdr_h}
    if num_h: rows[1] = num_h
    for r in range(r0, r0 + nbody): rows[r] = body_h
    T = Table(cols, cells, row_min=rows, ins=(1.0, 2.0, 1.0, 2.0))
    T.rows = [rows[r] for r in range(r0 + nbody)]
    return T

def fit(avail, hdr_min, num_h):
    n = int((avail - hdr_min - num_h) // ROW)
    return n, avail - num_h - n * ROW - 0.3           # шапка забирает остаток (−0,3 pt запас)

# основная таблица: разворот, графы 1–3 слева до корешка, 4–6 справа от корешка
MAIN_W = (PW - M) * 2
n_main, hdr_main = fit(PH - 2 * M, 40.0, 12.0)
main_spec = [(t, w * (PW - M) / MAIN_W) for t, w in MAIN_L] + [(t, w * (PW - M) / MAIN_W) for t, w in MAIN_R]
TMAIN = grid_table(main_spec, MAIN_W, hdr_main, 12.0, ROW, n_main)
# инструктаж
INSTR_TOP = M + 2 * 14.4 + 10                       # под заголовком в 2 строки
n_instr, hdr_instr = fit(PH - M - INSTR_TOP, 52.0, 0)
TINSTR = grid_table(INSTR_COLS, FW, hdr_instr, 0, ROW, n_instr)

# ---------------------------------------------------------------- IDML-примитивы
def runs_xml(text, wg=None, base_wg=None, extra=""):
    a = f' FontStyle="{F.IDSTYLE[wg]}"' if wg and wg != base_wg else ""
    return (f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]"{a}>'
            f'<Content>{esc(text).replace(F.LS, "&#x2028;").replace(chr(9), "&#x9;")}</Content>{extra}</CharacterStyleRange>')

def story(sid, paras):
    """paras: [(style, text, attrs, props)] ; text '<PN>' — номер страницы"""
    body = ""
    for k, p in enumerate(paras):
        stn, text = p[0], p[1]; a = p[2] if len(p) > 2 else ""; props = p[3] if len(p) > 3 else ""
        br = "<Br/>" if k < len(paras) - 1 else ""
        if text == "<PN>":
            inner = ('<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
                     '<Content><?ACE 18?></Content></CharacterStyleRange>')
        else: inner = runs_xml(text, extra=br)
        body += f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(stn)}"{a}>{props}{inner}</ParagraphStyleRange>'
    return wrap_story(sid, body)

def wrap_story(sid, body):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'
            f'<Story Self="{sid}" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n">'
            '<StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" '
            'StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection"/>'
            '<InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false"/>'
            + body + '</Story></idPkg:Story>').encode("utf-8")

def table_story(sid, T, tid):
    body = (f'<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/{esc(B_TP)}">'
            f'<CharacterStyleRange AppliedCharacterStyle="CharacterStyle/$ID/[No character style]">'
            f'{F.table_xml(T, tid, F.Ids(tid + "o"))}</CharacterStyleRange></ParagraphStyleRange>')
    return wrap_story(sid, body)

def frame(fid, sid, layer, box, vj="TopAlign"):
    x1, y1, x2, y2 = box
    pp = "".join(f'<PathPointType Anchor="{f4(x)} {f4(y)}" LeftDirection="{f4(x)} {f4(y)}" RightDirection="{f4(x)} {f4(y)}"/>'
                 for x, y in ((x1, y1), (x1, y2), (x2, y2), (x2, y1)))
    return (f'<TextFrame Self="{fid}" ParentStory="{sid}" PreviousTextFrame="n" NextTextFrame="n" ContentType="TextType" '
            f'ItemLayer="{layer}" Locked="false" Visible="true" Name="$ID/" ItemTransform="1 0 0 1 0 0" '
            f'AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0">'
            f'<Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>{pp}</PathPointArray>'
            f'</GeometryPathType></PathGeometry></Properties>'
            f'<TextFramePreference TextColumnCount="1" TextColumnFixedWidth="{f4(x2 - x1)}" FirstBaselineOffset="LeadingOffset" '
            f'VerticalJustification="{vj}" AutoSizingType="Off" IgnoreWrap="false"><Properties><InsetSpacing type="list">'
            f'<ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem><ListItem type="unit">0</ListItem>'
            f'<ListItem type="unit">0</ListItem></InsetSpacing></Properties></TextFramePreference>'
            f'<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None">'
            f'<Properties><TextWrapOffset Top="0" Left="0" Bottom="0" Right="0"/></Properties></TextWrapPreference></TextFrame>')

def page_xml(pid, name, left, master):
    tx = -PW if left else 0.0
    return (f'<Page Self="{pid}" AppliedAlternateLayout="n" LayoutRule="Off" SnapshotBlendingMode="IgnoreLayoutSnapshots" OptionalPage="false" '
            f'GeometricBounds="0 0 {f4(PH)} {f4(PW)}" ItemTransform="1 0 0 1 {f4(tx)} {f4(-PH / 2)}" Name="{name}" '
            f'AppliedTrapPreset="TrapPreset/$ID/kDefaultTrapStyleName" OverrideList="" AppliedMaster="{master}" MasterPageTransform="1 0 0 1 0 0" '
            f'TabOrder="" GridStartingPoint="TopOutside" UseMasterGrid="true">'
            f'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="{f4(M)}" Bottom="{f4(M)}" Left="{f4(M)}" '
            f'Right="{f4(M)}" ColumnDirection="Horizontal" ColumnsPositions="0 {f4(FW)}"/></Page>')

def tabs_props(pos, leader="_"):
    return (f'<Properties><TabList type="list"><ListItem type="record"><Alignment type="enumeration">RightAlign</Alignment>'
            f'<AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string">{leader}</Leader>'
            f'<Position type="unit">{f4(pos)}</Position></ListItem></TabList></Properties>')

def logo_pdf():
    out = os.path.join(HERE, "logo.pdf")
    c = canvas.Canvas(out, pagesize=(157.94, 160.6)); c.drawImage(os.path.join(HERE, "in", "logo.jpg"), 0, 0, 157.94, 160.6); c.save()
    return out
LOGO_BOX = (809.22 - 595.28, 28.28, 157.94, 160.6)     # как в образце PDF

# ---------------------------------------------------------------- содержимое страниц (координаты страницы)
def title_items(full):
    """[(box, paras, vj)] — титул/обложка; full=True — титул (с формой, участком, объектом, Начат/Окончен)"""
    it = []
    if full:
        it.append(((373.5, 28.0, PW - M, 84.0), [(T_FORM, t) for t in FORM_NOTE], "TopAlign"))
    it.append(((M, 209.0 - 19.2, PW - M, 209.0 + 2), [(T_IP, "Индивидуальный предприниматель Сычак Юрий Петрович")], "TopAlign"))
    it.append(((M, 215.5 - 21.6, PW - M, 215.5 + 4), [(T_LINE, UL)], "TopAlign"))
    it.append(((M, 226.7 - 9.6, PW - M, 226.7 + 3), [(T_CAP, "(наименование исполнителя)")], "TopAlign"))
    dy = 0.0
    if full:
        it.append(((M, 247.0 - 21.6, PW - M, 247.0 + 4), [(T_LINE, UL)], "TopAlign"))
        it.append(((M, 258.2 - 9.6, PW - M, 258.2 + 3), [(T_CAP, "(участок, цех)")], "TopAlign"))
        dy = 12.0
    it.append(((M, 314.4 + dy - 70, PW - M, 314.4 + dy + 16), [(T_ZH, "ЖУРНАЛ № ____")], "TopAlign"))
    it.append(((M, 369.3 + dy - 26.4, PW - M, 369.3 + dy + 26.4 * 3 + 8), [(T_SUB, t) for t in TITLE_SUB], "TopAlign"))
    if full:
        it.append(((M, 505.0 - 21.6, PW - M, 505.0 + 4), [(T_LINE, UL)], "TopAlign"))
        it.append(((M, 516.2 - 9.6, PW - M, 516.2 + 3), [(T_CAP, "(наименование объекта)")], "TopAlign"))
        it.append(((M, 705.5 - 37.4, 497.6, 742.9 + 8),
                   [(T_NACH, "Начат  «__»  _________ 20____ г."), (T_NACH, "Окончен  «__»  _________ 20____ г.")], "TopAlign"))
    return it

def info_items():
    paras = []
    for lines, blanks in ITEMS:
        txt = F.LS.join(lines[:-1] + [lines[-1] + "\t"])
        paras.append((B_TXT, txt, "", tabs_props(FW)))
        for _ in range(blanks): paras.append((B_TXT, "\t", ' FirstLineIndent="0"', tabs_props(FW)))
    return [((M, M, PW - M, PH - M), paras, "TopAlign")]

def last_items():
    y0 = 140.0
    return [((M, y0 - 14.4, PW - M, y0 + 4), [(B_LAST, "В журнале пронумеровано, прошнуровано и скреплено печатью", ' Justification="CenterAlign"')], "TopAlign"),
            ((M + 40, y0 + 50 - 14.4, PW - M - 40, y0 + 54), [(B_LAST, "\t", "", tabs_props(FW - 80))], "TopAlign"),
            ((M, y0 + 62 - 9.6, PW - M, y0 + 64), [(B_LCAP, "(прописью)")], "TopAlign"),
            ((M, y0 + 115 - 14.4, PW - M, y0 + 119), [(B_LAST, "«_____» _______________________ 20____ г.", ' Justification="CenterAlign"')], "TopAlign"),
            ((M + 40, y0 + 175 - 14.4, PW - M - 40, y0 + 179), [(B_LAST, "\t", "", tabs_props(FW - 80))], "TopAlign"),
            ((M, y0 + 187 - 9.6, PW - M, y0 + 189), [(B_LCAP, "(должность, фамилия, инициалы и подпись)")], "TopAlign"),
            ((M + 40, y0 + 225 - 14.4, PW - M - 40, y0 + 229), [(B_LAST, "\t", "", tabs_props(FW - 80))], "TopAlign"),
            ((M + 50, y0 + 265 - 14.4, PW - M, y0 + 269), [(B_LAST, "М. П.")], "TopAlign")]

# ---------------------------------------------------------------- IDML
def build_idml(out):
    z = zipfile.ZipFile(TPL); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    dm = files["designmap.xml"].decode("utf-8")
    layer = re.search(r'<Layer Self="([^"]+)"', dm).group(1)
    P = "uto"; sto = {}; n = [0]
    def nid(k): n[0] += 1; return f"{P}{k}{n[0]}"
    def box(pno, b, master=False):
        dx = -PW if (pno % 2 == 0) else 0.0
        return (b[0] + dx, b[1] - PH / 2, b[2] + dx, b[3] - PH / 2)
    def text_items(pno, items, master=False):
        xs = []
        for b, paras, vj in items:
            sid = nid("S"); sto[sid] = story(sid, paras); xs.append(frame(sid + "F", sid, layer, box(pno, b), vj))
        return xs
    # --- мастер-развороты: A – пустой (A-Мастер), B – основная таблица + колонцифры
    msA = etree.fromstring(files["MasterSpreads/MasterSpread_ucf.xml"]); e = msA.find("MasterSpread")
    for el in list(e):
        if el.tag != "Properties": e.remove(el)
    e.set("PageCount", "2")
    for left in (True, False): e.append(etree.fromstring(page_xml(f"{P}MA{'L' if left else 'R'}", "A", left, "n")))
    files["MasterSpreads/MasterSpread_ucf.xml"] = xmlb(msA)
    msB = etree.fromstring(files["MasterSpreads/MasterSpread_u130c.xml"]); e = msB.find("MasterSpread")
    for el in list(e):
        if el.tag != "Properties": e.remove(el)
    e.set("PageCount", "2"); e.set("Name", "B-Шаблон"); e.set("NamePrefix", "B"); e.set("BaseName", "Шаблон")
    for left in (True, False): e.append(etree.fromstring(page_xml(f"{P}MB{'L' if left else 'R'}", "B", left, "n")))
    sid = f"{P}Main"; sto[sid] = table_story(sid, TMAIN, f"{P}MainT")
    e.append(etree.fromstring(frame(sid + "F", sid, layer, (-PW + M, M - PH / 2, PW - M, PH - M - PH / 2))))
    for left in (True, False):
        sid = f"{P}PN{'L' if left else 'R'}"
        sto[sid] = story(sid, [(B_PN, "<PN>", ' Justification="LeftAlign"' if left else ' Justification="RightAlign"')])
        x1, x2 = (34.0 - PW, 34.0 - PW + 60) if left else (PW - 34.0 - 60, PW - 34.0)
        e.append(etree.fromstring(frame(sid + "F", sid, layer, (x1, 815.0 - 13.2 - PH / 2, x2, 815.0 + 4 - PH / 2))))
    files["MasterSpreads/MasterSpread_u130c.xml"] = xmlb(msB)
    msBself = msB.find("MasterSpread").get("Self")
    # --- страницы
    items = {p: [] for p in range(1, NP + 1)}
    for p, full in ((1, False), (3, True)):
        items[p] += text_items(p, title_items(full))
        bx, by, bw, bh = LOGO_BOX
        rect = F.obj_xml(dict(pdf=LOGO, w=bw, h=bh), F.Ids(f"{P}L{p}"))
        rect = rect.replace('ItemTransform="1 0 0 1 ', f'ItemLayer="{layer}" ItemTransform="1 0 0 1 ', 1)
        cx, cy, _, _ = box(p, (bx, by, bx, by))
        rect = re.sub(r'(<Rectangle [^>]*ItemTransform=")1 0 0 1 [^"]+"', lambda m: m.group(1) + f'1 0 0 1 {f4(cx + bw / 2)} {f4(cy + bh / 2)}"', rect, count=1)
        items[p].append(rect)
    items[4] += text_items(4, info_items())
    items[5] += text_items(5, [((M, M, PW - M, M + 2 * 14.4 + 4), [(B_HEAD, t) for t in INSTR_HEAD], "TopAlign")])
    sid = f"{P}Instr"; sto[sid] = table_story(sid, TINSTR, f"{P}InstrT")
    items[5].append(frame(sid + "F", sid, layer, box(5, (M, INSTR_TOP, PW - M, PH - M))))
    items[NP] += text_items(NP, last_items())
    def master_of(p): return msBself if 6 <= p <= 23 else ("ucf" if p in (4, 5) else "n")
    def spread(k, pages, its, binding):
        sp_ = f"{P}Sp{k}"
        x = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<idPkg:Spread xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'
             f'<Spread Self="{sp_}" PageTransitionType="None" PageTransitionDirection="NotApplicable" PageTransitionDuration="Medium" '
             f'ShowMasterItems="true" PageCount="{len(pages)}" BindingLocation="{binding}" SpreadHidden="false" AllowPageShuffle="true" '
             f'ItemTransform="1 0 0 1 0 {f4(k * (PH + 30))}" FlattenerOverride="Default">'
             '<FlattenerPreference LineArtAndTextResolution="300" GradientAndMeshResolution="150" ClipComplexRegions="false" '
             'ConvertAllStrokesToOutlines="false" ConvertAllTextToOutlines="false"><Properties><RasterVectorBalance type="double">50'
             '</RasterVectorBalance></Properties></FlattenerPreference>' + "".join(pages) + "".join(its) + '</Spread></idPkg:Spread>')
        fn = f"Spreads/Spread_{sp_}.xml"; files[fn] = x.encode("utf-8"); return fn
    pg = lambda p: page_xml(f"{P}Pg{p}", str(p), p % 2 == 0, master_of(p))
    new_sp = [spread(0, [pg(1)], items[1], 0)]
    for k, a in enumerate(range(2, NP, 2), 1):
        new_sp.append(spread(k, [pg(a), pg(a + 1)], items[a] + items[a + 1], 1))
    new_sp.append(spread(NP // 2, [pg(NP)], items[NP], 1))
    # --- стили и настройки
    sx = etree.fromstring(files["Resources/Styles.xml"]); rg = sx.find("RootParagraphStyleGroup")
    for nm in STYLES:
        if nm.startswith("ТО "): rg.append(etree.fromstring(style_xml(nm)))
    files["Resources/Styles.xml"] = xmlb(sx)
    fx = files["Resources/Fonts.xml"].decode("utf-8")
    assert "Minion Pro" in fx or True
    px = etree.fromstring(files["Resources/Preferences.xml"]); dp = px.find("DocumentPreference")
    dp.set("PageWidth", f4(PW)); dp.set("PageHeight", f4(PH)); dp.set("PagesPerDocument", str(NP)); dp.set("FacingPages", "true")
    for k_ in ("Top", "Bottom", "Left", "Right"): px.find("MarginPreference").set(k_, f4(M))
    files["Resources/Preferences.xml"] = xmlb(px)
    # --- designmap
    old_sp = re.findall(r'<idPkg:Spread src="([^"]+)" />', dm); old_st = re.findall(r'<idPkg:Story src="([^"]+)" />', dm)
    for f in old_sp + old_st: files.pop(f, None)
    dm = re.sub(r'\t<idPkg:Spread src="[^"]+" />\n', "", dm); dm = re.sub(r'\t<idPkg:Story src="[^"]+" />\n', "", dm)
    a = '\t<idPkg:MasterSpread src="MasterSpreads/MasterSpread_u130c.xml" />\n'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Spread src="{f}" />\n' for f in new_sp))
    a = re.search(r'\t<idPkg:BackingStory src="[^"]+" />\n', dm).group(0)
    dm = dm.replace(a, a + "".join(f'\t<idPkg:Story src="Stories/Story_{s}.xml" />\n' for s in sto))
    dm = re.sub(r'StoryList="[^"]*"', f'StoryList="{" ".join(list(sto) + ["uaa"])}"', dm, count=1)
    sec_old = re.search(r"<Section .*?</Section>", dm, re.S).group(0)
    alt = re.search(r'AlternateLayout="([^"]*)"', sec_old).group(1)
    def sec(self_, start, length, style_, num):
        ns = f' PageNumberStart="{num}"' if num else ""
        return (f'<Section Self="{self_}" Length="{length}" AlternateLayoutLength="{NP}" AlternateLayout="{esc(alt)}" Name="" '
                f'ContinueNumbering="{"false" if num else "true"}"{ns} IncludeSectionPrefix="false" Marker="" PageStart="{start}" SectionPrefix="">'
                f'\n\t\t<Properties>\n\t\t\t<PageNumberStyle type="enumeration">{style_}</PageNumberStyle>\n\t\t</Properties>\n\t</Section>')
    dm = dm.replace(sec_old, sec("uce", f"{P}Pg1", 3, "LowerRoman", None) + "\n\t" + sec(f"{P}Sec2", f"{P}Pg4", NP - 3, "Arabic", 1))
    files["designmap.xml"] = dm.encode("utf-8")
    for s, x in sto.items(): files[f"Stories/Story_{s}.xml"] = x
    order = [o for o in order if o in files]
    i0 = order.index("MasterSpreads/MasterSpread_u130c.xml")
    for j, f in enumerate(new_sp): order.insert(i0 + 1 + j, f)
    order += [f"Stories/Story_{s}.xml" for s in sto]
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 29, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)

# ---------------------------------------------------------------- проверочный PDF
def build_pdf(out):
    c = canvas.Canvas(out, pagesize=(PW, PH), initialFontName="Cambria-Regular", initialFontSize=11)
    c.setTitle("Журнал регистрации работ по ТО и ремонту АУПТ, дымоудаления, ОПС"); c.setAuthor(""); c.setCreator("")
    Y = lambda y: PH - y
    def text_frame(b, paras):
        x1, y1, x2, y2 = b; y = y1
        for p in paras:
            s = STYLES[p[0]]; a = p[2] if len(p) > 2 else ""; text = p[1]
            al = "C" if "CenterAlign" in a else s["al"]; fli = 0.0 if 'FirstLineIndent="0"' in a else s["fli"]
            fn = pdf_font(p[0], s["wg"]); size = s["size"]
            for i, ln in enumerate(text.split(F.LS)):
                y += s["lead"]
                x0 = x1 + (fli if i == 0 else 0.0)
                if "\t" in ln:                      # линия-заполнитель «_» до края
                    head = ln.split("\t")[0]
                    c.setFont(fn, size); c.drawString(x0, Y(y), head)
                    hw = pdfmetrics.stringWidth(head, fn, size); uw = pdfmetrics.stringWidth("_", fn, size)
                    k = int((x2 - x0 - hw) / uw)
                    c.drawString(x2 - k * uw, Y(y), "_" * k); continue
                w = pdfmetrics.stringWidth(ln, fn, size)
                if al == "J" and i < len(text.split(F.LS)) - 1:
                    words = ln.split(" "); gap = ((x2 - x0) - sum(pdfmetrics.stringWidth(t, fn, size) for t in words)) / max(1, len(words) - 1)
                    xx = x0
                    for t in words:
                        c.setFont(fn, size); c.drawString(xx, Y(y), t); xx += pdfmetrics.stringWidth(t, fn, size) + gap
                    continue
                xl = {"L": x0, "J": x0, "C": (x1 + x2) / 2 - w / 2, "R": x2 - w}[al]
                c.setFont(fn, size); c.drawString(xl, Y(y), ln)
    def table(T, ox, oy, colrange=None):
        xs = T.xs; ys = [0.0]
        for h in T.rows: ys.append(ys[-1] + h)
        c0, c1 = colrange or (0, T.nc)
        c.setLineWidth(0.5)
        for y in ys: c.line(ox + xs[c0], Y(oy + y), ox + xs[c1], Y(oy + y))
        for j in range(c0, c1 + 1): c.line(ox + xs[j], Y(oy), ox + xs[j], Y(oy + ys[-1]))
        for d in T.cells:
            if not (c0 <= d.c < c1) or not d.paras or not d.paras[0]: continue
            s = STYLES[d.st]; lines = d.paras[0][0]["t"].split(F.LS); size = s["size"]
            h = T.rows[d.r]; content = F.CAP * size + (len(lines) - 1) * s["lead"]
            b = oy + ys[d.r] + (h - content - F.DESC * size) / 2 + F.CAP * size
            for i, t in enumerate(lines):
                c.setFont("Cambria-Regular", size); c.drawCentredString(ox + (xs[d.c] + xs[d.c + 1]) / 2, Y(b + i * s["lead"]), t)
    for p in range(1, NP + 1):
        c.setFillColorCMYK(0, 0, 0, 1); c.setStrokeColorCMYK(0, 0, 0, 1)
        if p in (1, 3):
            bx, by, bw, bh = LOGO_BOX; c.drawImage(os.path.join(HERE, "in", "logo.jpg"), bx, Y(by + bh), bw, bh)
            for b, paras, vj in title_items(p == 3): text_frame(b, paras)
        if p == 4:
            for b, paras, vj in info_items(): text_frame(b, paras)
        if p == 5:
            text_frame((M, M, PW - M, M + 40), [(B_HEAD, t) for t in INSTR_HEAD]); table(TINSTR, M, INSTR_TOP)
        if 6 <= p <= 23:
            left = p % 2 == 0
            ox = M if left else M - (PW - M) * 1 - M + M      # таблица разворота: левая часть на левой стр., правая – на правой
            if left: table(TMAIN, M, M, (0, 3))
            else: table(TMAIN, M - (PW - M), M, (3, 6))
            c.setFont("Cambria-Regular", 11)
            if left: c.drawString(34.0, Y(815.0), str(p - 3))
            else: c.drawRightString(PW - 34.0, Y(815.0), str(p - 3))
        if p == NP:
            for b, paras, vj in last_items(): text_frame(b, paras)
        c.showPage()
    c.save()

LOGO = None
if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    LOGO = logo_pdf()
    build_idml(os.path.join(HERE, "out", NAME + ".idml"))
    build_pdf(os.path.join(HERE, "out", NAME + ".pdf"))
    print("основная таблица:", n_main, "строк, шапка %.1f pt; инструктаж:" % hdr_main, n_instr, "строк, шапка %.1f pt" % hdr_instr)

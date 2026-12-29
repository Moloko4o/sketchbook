# -*- coding: utf-8 -*-
"""Книга службы караула (бланк «Наряд на службу караула» / «2. Результаты караульной службы») в шаблоне заказчицы
«Журнал_веертик» (IDML InDesign 18.4, A4 книжная, развороты). Бланк обеих страниц стоит на мастере «B-Шаблон»
(как таблицы в её шаблоне): левая стр. мастера – «Наряд…», правая – «Результаты…». Шрифт Cambria.
Страниц 100: 1 – титул шаблона, 2–99 – 49 разворотов на «B-Шаблоне», 100 – «прошнуровано» шаблона.
python3 -I build.py -> out/Kniga_sluzhby_karaula.(idml|pdf)"""
import os, sys, re, zipfile, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/home/claude/pr2")
import flow as F
from flow import R, Para, Cell, Table, STYLES, f4, esc
from reportlab.pdfgen import canvas
from pypdf import PdfReader, PdfWriter

NAME = "Kniga_sluzhby_karaula"
SRC = os.path.join(HERE, "in", "tpl.idml")
PW, PH = 595.275590551, 841.889763778
FW, FH = 513.9212598423386, 769.8897637795
NPAGES = 100
TITLE2 = "службы караула"                  # вторая строка титула шаблона («ЖУРНАЛ / …»)

S = 10.5                                  # основной кегль (бланк в Times 11 → Cambria 10,5)
st = F.style
P_TXT = st("КС текст", S, "Regular", "L", 12.3)
P_C = st("КС по центру", S, "Regular", "C", 12.3)
P_H = st("КС заголовок", 11.5, "Bold", "C", 13.8)
P_H1 = st("КС заголовок крупный", 12.5, "Bold", "C", 15.0)
P_SMALL = st("КС подпись", 7.5, "Bold", "C", 8.0)
P_LINE = st("КС линейка", S, "Regular", "L", 18.0)
P_SUB = st("КС подзаголовок", 9.5, "Regular", "C", 11.4)
C9 = st("КС таблица", 8.5, "Regular", "C", 9.6)
C_EMPTY = st("КС ячейка", 9, "Regular", "L", 10.0)
TP = st("КС абзац таблицы", 9, "Regular", "L", 10.0)
F.TABLE_PARA = TP
E = dict(t=0.5, l=0.5, b=0.5, r=0.5)
LEAD = "_"

def tabs(*xs):  # [(x_rel, align)] -> табуляторы с заполнителем «_»
    return [(x * FW if x <= 1.0 else x, al, LEAD) for x, al in xs]

def grid(cols_rel, rows_h, cells, ins=(1.0, 2.0, 1.0, 2.0)):
    cols = [c * FW for c in cols_rel]; cols[-1] += FW - sum(cols)
    T = Table(cols, cells, row_min={i: h for i, h in enumerate(rows_h)}, ins=ins)
    return T

def cell(c, r, text=None, cs=1, rs=1, va="C", al="C", st_=C9, lines=None):
    paras = [[R(t)] for t in (text or lines or [])]
    return Cell(c, r, cs, rs, paras=paras, st=st_ if (text or lines) else C_EMPTY, al=al, va=va, edges=E)

# ---------------------------------------------------------------- левая страница: «Наряд на службу»
def left_items():
    LI = 0.535 * FW                       # гриф – правая часть полосы
    it = []
    it.append((0.0, Para(P_C, [R("УТВЕРЖДАЮ")], li=LI)))
    it.append((None, Para(P_TXT, [R("пожарно-спасательной части")], li=LI, al="R")))
    it.append((None, Para(P_TXT, [R("Начальник \t ПСО ФПС ГПС")], li=LI, tabs=[(0.726 * FW, "L", LEAD)])))
    it.append((None, Para(P_C, [R("ГУ МЧС России по Калужской области")], li=LI)))
    it.append((0.086, Para(P_TXT, [R("\t")], li=LI - 4, tabs=[(FW, "R", LEAD)])))
    it.append((None, Para(P_TXT, [R("\t")], li=LI - 4, tabs=[(FW, "R", LEAD)])))
    it.append((None, Para(P_TXT, [R("«____» \t20____ г.")], li=0.575 * FW, tabs=[(0.870 * FW, "L", LEAD)])))
    it.append((0.139, Para(P_H1, [R("Наряд на службу", "Bold")])))
    it.append((None, Para(P_C, [R("______________________ "), R("караула", "Bold")])))
    it.append((0.184, Para(P_TXT, [R("с \tчас. «___» \t20___ г. до \tчас. «___» \t20___ г.")], li=0.088 * FW,
                         tabs=tabs((0.177, "L"), (0.428, "L"), (0.609, "L"), (0.872, "L")))))
    it.append((None, Para(P_TXT, [R("Начальник караула \t")], li=0.088 * FW, tabs=tabs((0.959, "R")))))
    it.append((None, Para(P_TXT, [R("Диспетчер (радиотелефонист) \t")], li=0.088 * FW, tabs=tabs((0.959, "R")))))
    it.append((0.229, Para(P_H, [R("1. Состав караула", "Bold")])))
    it.append((0.257, Para(P_TXT, [R("По списку \t На боевом дежурстве \t В боевом расчете \t")], li=0.088 * FW,
                         tabs=tabs((0.310, "L"), (0.656, "L"), (0.959, "R")))))
    it.append((None, Para(P_TXT, [R("В отпуске \t В командировке \t Отсутствует по болезни \t")], li=0.088 * FW,
                         tabs=tabs((0.317, "L"), (0.597, "L"), (0.957, "R")))))
    it.append((None, Para(P_TXT, [R("Иные причины \t")], li=0.088 * FW, tabs=tabs((0.441, "R")))))
    it.append((0.306, Para(P_H, [R("Боевой расчет отделений дежурного караула на автомобилях", "Bold")])))
    # таблица «Боевой расчет»
    u = "_" * 24
    cells = [cell(0, 0, ["Состав боевого расчета"], rs=1)]
    for c in range(1, 5):
        cells.append(cell(c, 0, lines=["Автомобиль (вид),", "гос. рег. номер", u, u, "фамилия и инициалы"]))
    labels = [["Начальник караула"], ["Помощник", "начальника караула"], ["Командир отделения"], ["Водитель"]]
    for i, lab in enumerate(labels, 1):
        cells.append(cell(0, i, lab))
        for c in range(1, 5): cells.append(cell(c, i))
    cells.append(cell(0, 5, ["Пожарный № 1,", "далее-по номерам", "пожарного", "расчета (стажер)"], rs=3))
    for r in (5, 6, 7):
        for c in range(1, 5): cells.append(cell(c, r))
    hr = [0.074, 0.026, 0.037, 0.026, 0.027, 0.0184, 0.0184, 0.0184]
    T1 = grid([0.204, 0.199, 0.199, 0.199, 0.199], [h * FH for h in hr], cells)
    it.append((0.327, T1))
    # строки с линейками до правого края
    fills = [(0, "В боевом расчете: СИЗОД (вид и количество)"), (1, "радиостанции носимые"), (1, "дозиметрические приборы"),
             (1, "костюмы защитные (вид и количество)"), (1, "ГАСИ"), (1, "Механизированный инструмент (вид и количество)"),
             (0, "В резерве: пожарные автомобили"), (1, "СИЗОД (вид и количество)"), (1, "ГАСИ"),
             (1, "Механизированный инструмент (вид и количество)"), (0, "В ремонте автомобили:"),
             (0, "На техническом обслуживании (далее-ТО) автомобили:")]
    for k, (lvl, t) in enumerate(fills):
        it.append((0.585 if k == 0 else None, Para(P_TXT, [R(t + " \t")], li=(0.012 if lvl == 0 else 0.037) * FW, tabs=tabs((0.993, "R")))))
    it.append((0.772, Para(P_H, [R("Внутренний наряд", "Bold")])))
    cells = [cell(0, 0, ["Вид наряда"]), cell(1, 0, ["Фамилия и инициалы"], va="T"), cell(2, 0, ["Время заступления"], cs=12)]
    for r in range(1, 6):
        for c in range(14): cells.append(cell(c, r))
    T2 = grid([0.143, 0.201] + [0.656 / 12] * 12, [0.039 * FH] + [0.0264 * FH] * 5, cells)
    it.append((0.792, T2))
    it.append((0.972, Para(P_TXT, [R("Проверил: начальник караула \t")], tabs=tabs((0.969, "R")))))
    it.append((None, Para(P_SMALL, [R("\t(звание, Ф.И.О., подпись)")], al="L", tabs=[(0.624 * FW, "C", None)])))
    return it

# ---------------------------------------------------------------- правая страница: «2. Результаты караульной службы»
def right_items():
    it = []
    it.append((0.007, Para(P_H, [R("2. Результаты караульной службы", "Bold")])))
    it.append((None, Para(P_H, [R("Выезды на пожары, аварии, чрезвычайные ситуации, занятия", "Bold")])))
    it.append((None, Para(P_SUB, [R("(работа пожарных рукавов, ГАСИ, механизированного инструмента)")])))
    cells = [cell(0, 0, ["Цель выезда"], rs=2, va="T"), cell(1, 0, ["Адрес выезда", "подразделения"], rs=2, va="T"),
             cell(2, 0, ["Использовались автомобили", "(рукава, ГАСИ,", "механизированный", "инструмент)"], rs=2, va="T"),
             cell(3, 0, ["Время"], cs=3), cell(3, 1, ["выезда"]), cell(4, 1, ["возвращения"]),
             cell(5, 1, ["работы (рукава, ГАСИ,", "механизированного", "инструмента)"])]
    for r in range(2, 15):
        for c in range(6): cells.append(cell(c, r))
    T1 = grid([0.196, 0.193, 0.211, 0.083, 0.113, 0.204], [16.0, 30.0] + [16.0] * 13, cells)
    it.append((0.064, T1))
    it.append((0.419, Para(P_H, [R("Обнаруженные неисправности противопожарного водоснабжения и закрытые проезды в", "Bold", tr=-5)])))
    it.append((None, Para(P_H, [R("районе выезда", "Bold")])))
    for _ in range(2): it.append((None, Para(P_LINE, [R("\t")], tabs=[(FW, "R", LEAD)])))
    it.append((0.508, Para(P_H, [R("Техника, ПТВ, аварийно-спасательное оборудование, пожарные рукава, иные технические", "Bold", tr=-12)])))
    it.append((None, Para(P_H, [R("средства, вышедшие из строя или получившие повреждения", "Bold")])))
    cells = [cell(0, 0, ["Наименование техники и ПТВ, в том числе", "пожарных рукавов, аварийно-спасательного",
                         "оборудования, технических средств, средств", "связи"]),
             cell(1, 0, ["Адрес, место применения"]), cell(2, 0, ["Характер повреждения"])]
    for r in range(1, 4):
        for c in range(3): cells.append(cell(c, r))
    T2 = grid([0.378, 0.384, 0.238], [49.0] + [17.6] * 3, cells)
    it.append((0.540, T2))
    it.append((0.698, Para(P_H, [R("Происшествия в карауле", "Bold")])))
    it.append((None, Para(P_H, [R("(нарушения дисциплины, правил охраны труда)", "Bold")])))
    for _ in range(2): it.append((None, Para(P_TXT, [R("\t")], tabs=[(FW, "R", LEAD)])))
    it.append((0.796, Para(P_H, [R("Недочеты, вскрытые при проверке несения службы внутренним нарядом", "Bold")])))
    for _ in range(2): it.append((None, Para(P_TXT, [R("\t")], tabs=[(FW, "R", LEAD)])))
    it.append((0.869, Para(P_H, [R("Недочеты, вскрытые при смене дежурства", "Bold")])))
    for _ in range(2): it.append((None, Para(P_TXT, [R("\t")], tabs=[(FW, "R", LEAD)])))
    it.append((0.925, Para(P_TXT, [R("Дежурство сдал: начальник караула \t")], tabs=tabs((1.0, "R")))))
    it.append((None, Para(P_SMALL, [R("\t(звание, Ф.И.О., подпись)")], al="L", tabs=[(0.62 * FW, "C", None)])))
    it.append((0.962, Para(P_TXT, [R("Дежурство принял: начальник караула \t")], tabs=tabs((1.0, "R")))))
    it.append((None, Para(P_SMALL, [R("\t(звание, Ф.И.О., подпись)")], al="L", tabs=[(0.64 * FW, "C", None)])))
    return it

def place(targets):
    """отбивки «до» по положениям блоков на бланке (y_rel – верх строки/таблицы в долях полосы)"""
    y = 0.0; items = []
    for ty, x in targets:
        if isinstance(x, Para):
            lead = STYLES[x.st]["lead"]
            if ty is not None: x.kw["sb"] = max(0.0, ty * FH - y)
            y += x.kw.get("sb", 0.0) + lead
        else:
            x.layout_rows()
            x.sb = max(3.0, ty * FH - y) if ty is not None else 3.0
            y += getattr(x, "sb", 0.0) + sum(x.rows)
        items.append(x)
    return items, y

# ---------------------------------------------------------------- IDML: правка шаблона
def build_idml(out, L_items, R_items):
    z = zipfile.ZipFile(SRC); order = [i.filename for i in z.infolist()]; files = {n: z.read(n) for n in order}
    dm = files["designmap.xml"].decode("utf-8")
    # истории мастера B: u2dc – левая страница, u3c9 – правая
    for sid, its in (("u2dc", L_items), ("u3c9", R_items)):
        files[f"Stories/Story_{sid}.xml"] = F.story_xml(sid, its, F.Ids(sid + "k")).encode("utf-8")
    # стили
    sx = F.etree.fromstring(files["Resources/Styles.xml"]); rg = sx.find("RootParagraphStyleGroup")
    for nm in STYLES:
        if nm.startswith("КС "): rg.append(F.etree.fromstring(F.style_xml(nm)))
    files["Resources/Styles.xml"] = F.xmlb(sx)
    # титул: вторая строка
    t = files["Stories/Story_u293.xml"].decode("utf-8"); assert "<Content>производства работ</Content>" in t
    files["Stories/Story_u293.xml"] = t.replace("<Content>производства работ</Content>", f"<Content>{esc(TITLE2)}</Content>").encode("utf-8")
    # развороты: 2–99 на мастере B (копии ud0), последняя – ud7
    s_ud0 = files["Spreads/Spread_ud0.xml"].decode("utf-8")
    new = []; step = 1021.8897637780001
    for k, p in enumerate(range(4, NPAGES, 2), 2):
        x = re.sub(r'<Spread Self="ud0"', f'<Spread Self="zs{p}"', s_ud0, count=1)
        x = re.sub(r'(<Spread [^>]*ItemTransform="1 0 0 1 0 )[0-9.]+"', lambda m: m.group(1) + f'{k * step:.10f}"', x, count=1)
        for old, pid, name in (("ud5", f"zp{p}", p), ("ud6", f"zp{p + 1}", p + 1)):
            pg = re.search(rf'<Page Self="{old}".*?</Page>', x, re.S).group(0)
            pg2 = re.sub(r'Self="[^"]+"', f'Self="{pid}"', pg, count=1)
            pg2 = re.sub(r' Name="\d+"', f' Name="{name}"', pg2, count=1)
            pg2 = re.sub(r'(<ListItem type="long">)\d+(</ListItem>)', rf"\g<1>{name}\2", pg2, count=1)
            x = x.replace(pg, pg2)
        fn = f"Spreads/Spread_zs{p}.xml"; files[fn] = x.encode("utf-8"); new.append(fn)
    s7 = files["Spreads/Spread_ud7.xml"].decode("utf-8")
    s7 = re.sub(r'(<Spread [^>]*ItemTransform="1 0 0 1 0 )[0-9.]+"', lambda m: m.group(1) + f'{(NPAGES // 2) * step:.10f}"', s7, count=1)
    pg = re.search(r'<Page Self="udc".*?</Page>', s7, re.S).group(0)
    pg2 = re.sub(r' Name="\d+"', f' Name="{NPAGES}"', pg, count=1)
    pg2 = re.sub(r'(<ListItem type="long">)\d+(</ListItem>)', rf"\g<1>{NPAGES}\2", pg2, count=1)
    files["Spreads/Spread_ud7.xml"] = s7.replace(pg, pg2).encode("utf-8")
    a = '<idPkg:Spread src="Spreads/Spread_ud0.xml" />'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\n\t<idPkg:Spread src="{f}" />' for f in new))
    sec = re.search(r"<Section [^>]*>", dm).group(0)
    sec2 = re.sub(r' Length="\d+"', f' Length="{NPAGES}"', sec); sec2 = re.sub(r'AlternateLayoutLength="\d+"', f'AlternateLayoutLength="{NPAGES}"', sec2)
    dm = dm.replace(sec, sec2)
    files["designmap.xml"] = dm.encode("utf-8")
    i0 = order.index("Spreads/Spread_ud0.xml")
    for j, f in enumerate(new): order.insert(i0 + 1 + j, f)
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 29, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)

# ---------------------------------------------------------------- PDF
def build_pdf(out, L_items, R_items):
    tmp = os.path.join(HERE, "tmp"); os.makedirs(tmp, exist_ok=True)
    LL = F.Layout(L_items, PW, PH, dict(t=36, b=36, l=36, r=45.35433070866143))
    LR = F.Layout(R_items, PW, PH, dict(t=36, b=36, l=45.35433070866143, r=36))
    assert len(LL.pages) == 1 and len(LR.pages) == 1, (len(LL.pages), len(LR.pages))
    F.build_pdf(LL, f"{tmp}/L.pdf"); F.build_pdf(LR, f"{tmp}/R.pdf")
    # титул и последняя страница – из шаблона (вид как в InDesign: рисуем текст шаблона Cambria)
    c = canvas.Canvas(f"{tmp}/T.pdf", pagesize=(PW, PH))
    Y = lambda y: PH - y
    c.setFont("Cambria-Regular", 11); c.drawCentredString(PW / 2 + 1, Y(120), "_" * 64)
    c.setFont("Cambria-Bold", 9); c.drawCentredString(PW / 2 + 1, Y(132), "(наименование организации)")
    c.setFont("Cambria-Bold", 24); c.drawCentredString(PW / 2, Y(380), "ЖУРНАЛ"); c.drawCentredString(PW / 2, Y(410), TITLE2)
    c.setFont("Cambria-Bold", 11)
    c.drawRightString(PW - 36 - 60, Y(735), "Начат «______»________________________20_____г.")
    c.drawRightString(PW - 36 - 60, Y(762), "Окончен «______»________________________20_____г.")
    c.showPage(); c.save()
    w = PdfWriter(); t = PdfReader(f"{tmp}/T.pdf").pages[0]; l = PdfReader(f"{tmp}/L.pdf").pages[0]; r = PdfReader(f"{tmp}/R.pdf").pages[0]
    w.add_page(t)
    for _ in range((NPAGES - 2) // 2): w.add_page(l); w.add_page(r)
    w.add_blank_page(PW, PH)
    w.add_metadata({"/Title": "Книга службы караула (проверочный PDF)"}); w.write(out)
    return LL, LR

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    Li, yl = place(left_items()); Ri, yr = place(right_items())
    print("высота левой %.1f, правой %.1f из %.1f" % (yl, yr, FH))
    build_pdf(os.path.join(HERE, "out", NAME + ".pdf"), Li, Ri)
    build_idml(os.path.join(HERE, "out", NAME + ".idml"), Li, Ri)

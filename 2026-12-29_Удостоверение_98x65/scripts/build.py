# -*- coding: utf-8 -*-
"""Удостоверение о проверке знаний (электробезопасность), вкладыш 98×65 мм, поля 5 мм, Cambria, 4 страницы.
python3 -I build.py -> out/Udostoverenie_98x65.(idml|pdf)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, "/home/claude/pr2")
import flow as F
from flow import R, Para, Cell, Table, STYLES, MM

NAME = "Udostoverenie_98x65"
TPL = "/home/claude/pz/in/template.idml"
PW, PH = 98 * MM, 65 * MM
M = dict(t=5 * MM, b=5 * MM, l=5 * MM, r=5 * MM)
FW = PW - 10 * MM

st = F.style
P_TIT = st("УД заголовок", 12, "Regular", "C", 12.5)
P_TXT = st("УД текст", 7, "Regular", "L", 8.6)
P_LINE = st("УД строка", 7, "Regular", "L", 10.0)
P_CAP = st("УД подпись", 5, "Regular", "C", 5.6)
P_NOTE = st("УД примечание", 6.5, "Regular", "L", 7.8)
P_MP = st("УД мп", 8, "Regular", "L", 11.0)
P_HEAD = st("УД заголовок таблицы", 6.5, "Regular", "C", 8.0)
C_H = st("УД шапка", 5.5, "Regular", "C", 6.4)
C_E = st("УД ячейка", 6.5, "Regular", "L", 7.6)
F.TABLE_PARA = st("УД абзац таблицы", 6.5, "Regular", "L", 7.6)
U = "_"

def full_line(t=""):  # строка до правого края (табулятор с подчёркиванием)
    return Para(P_LINE, [R(t + "\t")], tabs=[(FW, "R", U)])

def grid(title, cols_rel, heads, rows=7, row_h=None, head_h=None, sb=2.0):
    cols = [c / sum(cols_rel) * FW for c in cols_rel]
    nc = len(cols); cells = []
    def ed(c): return dict(t=0.5, b=0.5, l=0 if c == 0 else 0.5, r=0 if c == nc - 1 else 0.5)
    for c, h in enumerate(heads):
        cells.append(Cell(c, 0, paras=[[R(x)] for x in h], st=C_H, al="C", va="C", edges=ed(c)))
    for r in range(1, rows + 1):
        for c in range(nc): cells.append(Cell(c, r, paras=[], st=C_E, edges=ed(c)))
    T = Table(cols, cells, row_min={0: head_h, **{r: row_h for r in range(1, rows + 1)}}, ins=(0.5, 1.0, 0.5, 1.0))
    T.sb = sb
    return T

items = []
# ---- стр. 1
items.append(Para(P_TIT, [R("УДОСТОВЕРЕНИЕ № ")], al="L", li=0.13 * FW))
items[-1].runs = [R("УДОСТОВЕРЕНИЕ № \t")]; items[-1].tabs = [(0.80 * FW, "L", U)]
for cap in ("(организация)", "(фамилия, имя, отчество)", "(должность)"):
    items.append(full_line()); items.append(Para(P_CAP, [R(cap)]))
items.append(Para(P_LINE, [R("Допущен к работе в электроустановках напряжением \t")], tabs=[(FW, "R", U)], sb=1.0))
items.append(full_line("в качестве "))
items.append(Para(P_LINE, [R("Дата выдачи «\t» \t 20\t г.")], tabs=[(0.30 * FW, "L", U), (0.66 * FW, "L", U), (0.82 * FW, "L", U)]))
items.append(Para(P_MP, [R("М.П.")], li=0.07 * FW))
items.append(Para(P_TXT, [R("Работодатель (ответственный за")]))
items.append(Para(P_TXT, [R("электрохозяйство)\t")], tabs=[(FW, "R", U)]))
items.append(Para(P_CAP, [R("\t(подпись)\t(фамилия, инициалы)")], al="L", tabs=[(0.37 * FW, "C", None), (0.79 * FW, "C", None)]))
items.append(Para(P_NOTE, [R("Без записей результатов проверки знаний недействительно.")], sb=1.5))
items.append(Para(P_NOTE, [R("Во время выполнения служебных обязанностей работник должен иметь")]))
items.append(Para(P_NOTE, [R("удостоверение при себе")]))
# ---- стр. 2
items.append(Para(P_HEAD, [R("РЕЗУЛЬТАТЫ ПРОВЕРКИ ЗНАНИЙ НОРМАТИВНЫХ ДОКУМЕНТОВ")], pbb=True))
items.append(grid(None, [133, 160, 168, 137, 178, 180],
                  [["Дата", "проверки"], ["Причина", "проверки"], ["Группа по", "электробе-", "зопасности"], ["Общая", "оценка"],
                   ["Дата", "следующей", "проверки"], ["Подпись", "председателя", "комиссии"]], row_h=15.6, head_h=25.0, sb=4.0))
# ---- стр. 3
items.append(Para(P_HEAD, [R("РЕЗУЛЬТАТЫ ПРОВЕРКИ ЗНАНИЙ НОРМАТИВНЫХ ДОКУМЕНТОВ ПО")], pbb=True))
items.append(Para(P_HEAD, [R("ПРОМЫШЛЕННОЙ БЕЗОПАСНОСТИ И ДРУГИХ СПЕЦИАЛЬНЫХ ПРАВИЛ")]))
items.append(grid(None, [149, 371, 260, 180],
                  [["Дата", "проверки"], ["Наименование", "правил"], ["Решение", "комиссии"], ["Подпись", "председателя", "комиссии"]],
                  row_h=14.6, head_h=25.0, sb=3.0))
# ---- стр. 4
items.append(Para(P_HEAD, [R("СВИДЕТЕЛЬСТВО НА ПРАВО ПРОВЕДЕНИЯ СПЕЦИАЛЬНЫХ РАБОТ")], pbb=True))
items.append(grid(None, [135, 648, 182],
                  [["Дата", "проверки"], ["Наименование работ"], ["Подпись", "председателя", "комиссии"]], row_h=15.6, head_h=25.0, sb=4.0))

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    L = F.Layout(items, PW, PH, M)
    print("страниц:", len(L.pages), "заполнение последней:", round(L.y, 1), "из", round(L.FH, 1))
    assert len(L.pages) == 4
    F.build_pdf(L, os.path.join(HERE, "out", NAME + ".pdf"), "Удостоверение 98×65")
    n = F.build_idml(items, L, TPL, os.path.join(HERE, "out", NAME + ".idml"))
    import zipfile, re
    p = os.path.join(HERE, "out", NAME + ".idml"); z = zipfile.ZipFile(p); fl = {i.filename: z.read(i.filename) for i in z.infolist()}; z.close()
    dm = fl["designmap.xml"].decode("utf-8")
    dm = re.sub(r'(<Document [^>]*?) Name="[^"]*"', r'\1 Name="Udostoverenie_98x65.indd"', dm, count=1)
    dm = re.sub(r'AlternateLayout="[^"]*"', 'AlternateLayout="98×65 Г"', dm)
    fl["designmap.xml"] = dm.encode("utf-8")
    os.remove(p)
    with zipfile.ZipFile(p, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 29, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, fl.pop("mimetype"))
        for k, v in fl.items(): zz.writestr(k, v, compress_type=zipfile.ZIP_DEFLATED)
    print("IDML страниц:", n)

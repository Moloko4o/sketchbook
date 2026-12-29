# -*- coding: utf-8 -*-
# SPEC: три таблицы + подписи со скриншота Word (f9d5b0f6-image.png, 515x754 px).
# ТОЛЬКО ДАННЫЕ. Все размеры в мм, если не сказано иное.
#
# Система координат: x - от левой рамки таблицы 1 (px x=9.0), y - от верхней рамки таблицы 1 (px y=9.5) вниз.
#
# Ячейка: col,row - индекс левой верхней клетки сетки (с 0); colspan/rowspan; lines - строки ровно с разбивкой
#   как на скриншоте (перенос = отдельный элемент списка); h: L/C/R; v: T/C/B; first_baseline_mm (для v='T') -
#   от верха ячейки до базовой линии первой строки; color - RGB 0-255; fill None = без заливки (белая).
#   В строках «%%» - это буквально два знака процента, как в оригинале (не форматная строка).
#
# Линии: horizontals[i] = список (col_from, col_to, толщина_pt): линия по ВЕРХУ строки i
#   (i = len(rows) - нижняя рамка), идущая от левого края колонки col_from до левого края колонки col_to
#   (col_to не включительно). verticals[j] = список (row_from, row_to, pt): линия по ЛЕВОМУ краю колонки j
#   (j = len(cols) - правая рамка) от верха строки row_from до верха строки row_to.
#   Где сегмента нет - линии НЕТ (внутри объединённых ячеек).
# Цвет всех линий - чёрный. _line_darkness_px - справочно: интегральная «чернота» линии на скриншоте
#   в px чёрного (0.5-1.1), разброс - артефакт масштабирования скриншота, а не разная толщина.
# _px_grid - исходные координаты сетки в px скриншота (справочно).
SCALE = {
    'mm_per_px': 0.2808,   # 1 px скриншота = 0.2808 мм
    'pt_per_px': 0.7960,   # = 0.2808 мм / 0.35278
    'basis': 'строка «Расписание обогрева ... смены.»: ink 454 px; в Times New Roman (Liberation Serif) 12 pt '
             'ink = 30.115 em -> 1 em = 15.08 px -> 12 pt = 15.08 px. Проверка: высота «Р» 10 px (0.655 em -> 15.3 px/em), '
             'шаг строк подписей 17 px = 13.5 pt = одинарный интервал TNR 12 pt (1.15 em). Кегль 12 pt подтверждён.',
}
COLORS = {
    'T1_text': (0, 32, 96),   # #002060 (Word «Тёмно-синий, текст 2») - весь текст таблицы 1
    'T2_T3_text': (0, 0, 102),  # #000066 - ВЕСЬ текст таблиц 2 и 3 (и заголовки, и цифры, и сноска)
    'captions': (0, 0, 0),
    'rules': (0, 0, 0),
}
RULE_PT = 0.5   # все линии всех трёх таблиц (внешняя рамка = внутренние), см. отчёт
ELEMENTS = []

# ----------------------------------------------------------------------------------------------------
# T1: Оригинал набран, судя по рисунку глифов, Verdana ~7 pt; здесь кегли Arial, подобранные по ширине строк.
# Сетка: 12 колонок (°C, °F, затем 5 пар «Макс. Рабочий период | Кол-во перерывов **»), 9 строк
# (2 строки шапки + 7 строк данных). Ступенька «Прекратить работы кроме аварийных»: для группы
# ветра 20 узлов - строки 4..8, 15 узлов - 5..8, 10 узлов - 6..8, 5 узлов - 7..8, без ветра - только 8.
# «(Обычные перерывы) 1» - объединение пары колонок (без ветра: строки 2 и 3 отдельно, 5 узлов: строка 2).
# Отступы текста от линий почти нулевые (строки «Рабочий» и т.п. занимают всю ширину колонки 11 мм).
# Межстрочный шаг ~9.8 px = 7.8 pt. Все ячейки центрированы по горизонтали и вертикали.
ELEMENTS.append({
    'type': 'table',
    'id': 'T1',
    'top_mm': 0.0,
    'left_mm': 0.0,
    'width_mm': 135.07,
    'height_mm': 70.76,
    'col_widths_mm': [12.64, 12.36, 10.53, 11.37, 10.95, 11.09, 10.95, 11.09, 10.95, 10.95, 11.09, 11.09],
    'row_heights_mm': [8.71, 10.53, 6.88, 7.16, 6.88, 6.88, 7.3, 7.02, 9.41],
    'cell_pad_lr_mm': 0.1,
    'leading_pt': 7.8,
    'cells': [
        {'col': 0, 'row': 0, 'colspan': 2, 'rowspan': 1, 'lines': ['Температура', 'воздуха -', 'солнечно'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 0, 'colspan': 2, 'rowspan': 1, 'lines': ['Без заметного', 'ветра'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 0, 'colspan': 2, 'rowspan': 1, 'lines': ['Ветер', '5 узлов'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 0, 'colspan': 2, 'rowspan': 1, 'lines': ['Ветер', '10 узлов'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 8, 'row': 0, 'colspan': 2, 'rowspan': 1, 'lines': ['Ветер', '15 узлов'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 10, 'row': 0, 'colspan': 2, 'rowspan': 1, 'lines': ['Ветер', '20 узлов'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['°C', '(пример.)'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['°F', '(пример.)'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Макс.', 'Рабочий', 'период'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Кол-во', 'переры-', 'вов **'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Макс.', 'Рабочий', 'период'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Кол-во', 'переры-', 'вов **'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Макс.', 'Рабочий', 'период'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 7, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Кол-во', 'переры-', 'вов **'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 8, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Макс.', 'Рабочий', 'период'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 9, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Кол-во', 'переры-', 'вов **'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 10, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Макс.', 'Рабочий', 'период'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 11, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Кол-во', 'переры-', 'вов **'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['-26° до', '-28°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['-15° до', '-19°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['-29°до', '-31°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['-20°до', '-24°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['-32° до', '-34°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['-25°до', '-29°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['-35° до', '-37°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['-30° до', '-34°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['-38° до', '-39°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['-35° до', '-39°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 7, 'colspan': 1, 'rowspan': 1, 'lines': ['-40° до', '-42°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 7, 'colspan': 1, 'rowspan': 1, 'lines': ['-40°до', '-44°'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 8, 'colspan': 1, 'rowspan': 1, 'lines': ['-43° и', 'ниже'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 8, 'colspan': 1, 'rowspan': 1, 'lines': ['-45° и', 'ниже'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 2, 'colspan': 2, 'rowspan': 1, 'lines': ['(Обычные', 'перерывы) 1'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 3, 'colspan': 2, 'rowspan': 1, 'lines': ['(Обычные', 'перерывы) 1'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['75', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['2'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['55', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['3'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['40', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['4'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 7, 'colspan': 1, 'rowspan': 1, 'lines': ['30', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 7, 'colspan': 1, 'rowspan': 1, 'lines': ['5'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 8, 'colspan': 2, 'rowspan': 1, 'lines': ['Прекратить', 'работы кроме', 'аварийных'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 2, 'colspan': 2, 'rowspan': 1, 'lines': ['(Обычные', 'перерывы) 1'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['75', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['2'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['55', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['3'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['40', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['4'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['30', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['5'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 7, 'colspan': 2, 'rowspan': 2, 'lines': ['Прекратить', 'работы кроме', 'аварийных'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['75', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 7, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['2'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['55', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 7, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['3'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['40', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 7, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['4'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['30', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 7, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['5'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 6, 'row': 6, 'colspan': 2, 'rowspan': 3, 'lines': ['Прекратить', 'работы кроме', 'аварийных'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 8, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['55', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 9, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['3'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 8, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['40', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 9, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['4'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 8, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['30', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 9, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['5'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 8, 'row': 5, 'colspan': 2, 'rowspan': 4, 'lines': ['Прекратить', 'работы кроме', 'аварийных'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 10, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['40', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 11, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['4'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 10, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['30', 'мин'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 11, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['5'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 10, 'row': 4, 'colspan': 2, 'rowspan': 5, 'lines': ['Прекратить', 'работы кроме', 'аварийных'], 'font': 'Arial', 'pt': 7.3, 'style': 'Regular', 'color': (0, 32, 96), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
    ],
    'horizontals': {
        0: [(0, 12, 0.5)],
        1: [(0, 12, 0.5)],
        2: [(0, 12, 0.5)],
        3: [(0, 12, 0.5)],
        4: [(0, 12, 0.5)],
        5: [(0, 10, 0.5)],
        6: [(0, 8, 0.5)],
        7: [(0, 6, 0.5)],
        8: [(0, 4, 0.5)],
        9: [(0, 12, 0.5)],
    },
    'verticals': {
        0: [(0, 9, 0.5)],
        1: [(1, 9, 0.5)],
        2: [(0, 9, 0.5)],
        3: [(1, 2, 0.5), (4, 8, 0.5)],
        4: [(0, 9, 0.5)],
        5: [(1, 2, 0.5), (3, 7, 0.5)],
        6: [(0, 9, 0.5)],
        7: [(1, 6, 0.5)],
        8: [(0, 9, 0.5)],
        9: [(1, 5, 0.5)],
        10: [(0, 9, 0.5)],
        11: [(1, 4, 0.5)],
        12: [(0, 9, 0.5)],
    },
    '_px_grid': {'x': [9, 54, 98, 135.5, 176, 215, 254.5, 293.5, 333, 372, 411, 450.5, 490], 'y': [9.5, 40.5, 78, 102.5, 128, 152.5, 177, 203, 228, 261.5]},
    '_line_darkness_px': {'h': {0: [0.76], 1: [0.78], 2: [0.52], 3: [0.76], 4: [0.51], 5: [0.65], 6: [0.51], 7: [0.51], 8: [0.9], 9: [0.72]},
                          'v': {0: [0.51], 1: [0.5], 2: [0.51], 3: [0.83, 0.83], 4: [0.51], 5: [0.52, 0.51], 6: [0.76], 7: [0.64], 8: [0.89], 9: [0.51], 10: [0.5], 11: [0.51], 12: [0.51]}},
})

# ----------------------------------------------------------------------------------------------------
# P1: Подпись под таблицей 1. Центр строки ~ на 4.8 мм правее центра таблицы 1 (видимо, центрировано по колонке набора, правый край которой за кадром).
ELEMENTS.append({
    'type': 'para',
    'id': 'cap51',
    'runs': [('Рис. 51.', 'Regular')],
    'font': 'Times New Roman',
    'pt': 12,
    'color': (0, 0, 0),
    'align': 'C',
    'baseline_mm': 75.12,
    'ink_left_mm': 65.43,
    'ink_right_mm': 79.19,
    'center_x_mm': 72.31,
})

# ----------------------------------------------------------------------------------------------------
# P2: Обычный абзац над таблицей 2 (не часть таблицы). Ширина строки по ink 454 px = 127.5 мм.
ELEMENTS.append({
    'type': 'para',
    'id': 'title2',
    'runs': [('Расписание обогрева при работе на холоде для четырехчасовой смены.', 'Regular')],
    'font': 'Times New Roman',
    'pt': 12,
    'color': (0, 0, 0),
    'align': 'L',
    'baseline_mm': 79.89,
    'ink_left_mm': -0.28,
    'ink_right_mm': 127.21,
    'center_x_mm': 63.46,
})

# ----------------------------------------------------------------------------------------------------
# T2: Оригинал похож на Verdana ~7-7.5 pt (жирные заголовки) и Verdana ~7.5 (цифры); кегли - Arial по ширине.
# Сетка: 6 колонок (День/Отсутствие | Опытный работник/Болезнь | День 1 | День 2 | День 3 | День 4),
# 17 строк. Блок «Акклиматизация» = строки 0-7, «Ре-акклиматизация» = строки 8-15, строка 16 - сноска.
# В блоке «Акклиматизация» колонки 2-5 объединены («Новый работник», 20%...), поэтому вертикалей 3,4,5 там нет.
# Отдельных толстых линий под «Акклиматизация»/перед «Ре-акклиматизация» НЕТ (замер - такие же 0.5 pt).
# «Отсут-ствие» НЕ подчёркнуто: под ним только красная волнистая линия орфографии (не переносить).
# Красный рукописный овал вокруг 20/40/60/80% - не переносить. Межстрочный шаг 11 px = 8.75 pt.
ELEMENTS.append({
    'type': 'table',
    'id': 'T2',
    'top_mm': 81.57,
    'left_mm': 0.98,
    'width_mm': 138.58,
    'height_mm': 64.45,
    'col_widths_mm': [17.69, 46.47, 18.53, 18.67, 18.53, 18.67],
    'row_heights_mm': [3.93, 3.09, 3.37, 3.79, 3.65, 3.79, 3.79, 3.79, 3.79, 6.6, 3.23, 3.79, 3.65, 3.93, 3.65, 3.93, 2.67],
    'cell_pad_lr_mm': 1.2,
    'leading_pt': 8.75,
    'cells': [
        {'col': 0, 'row': 0, 'colspan': 6, 'rowspan': 1, 'lines': ['Акклиматизация'], 'font': 'Arial', 'pt': 8.4, 'style': 'BoldItalic', 'color': (0, 0, 102), 'h': 'L', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 1, 'colspan': 1, 'rowspan': 2, 'lines': ['День'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 1, 'colspan': 5, 'rowspan': 1, 'lines': ['Активность (в %% от полной нагрузки)'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['Опытный работник'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 2, 'colspan': 4, 'rowspan': 1, 'lines': ['Новый работник'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['1'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['50%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 3, 'colspan': 4, 'rowspan': 1, 'lines': ['20%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['2'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['60%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 4, 'colspan': 4, 'rowspan': 1, 'lines': ['40%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['3'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['80%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 5, 'colspan': 4, 'rowspan': 1, 'lines': ['60%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['4'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 6, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 6, 'colspan': 4, 'rowspan': 1, 'lines': ['80%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 7, 'colspan': 1, 'rowspan': 1, 'lines': ['5'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 7, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 7, 'colspan': 4, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 8, 'colspan': 6, 'rowspan': 1, 'lines': ['Ре-акклиматизация'], 'font': 'Arial', 'pt': 8.4, 'style': 'BoldItalic', 'color': (0, 0, 102), 'h': 'L', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 9, 'colspan': 1, 'rowspan': 2, 'lines': ['Отсут-', 'ствие'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 2.9},
        {'col': 1, 'row': 9, 'colspan': 1, 'rowspan': 2, 'lines': ['Болезнь', '(дни без работы в условиях', 'связанных с температурой)'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 2.75},
        {'col': 2, 'row': 9, 'colspan': 4, 'rowspan': 1, 'lines': ['Последовательность внешнего воздействия', '(в %% полной нагрузки в день)'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 10, 'colspan': 1, 'rowspan': 1, 'lines': ['День 1'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 10, 'colspan': 1, 'rowspan': 1, 'lines': ['День 2'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 10, 'colspan': 1, 'rowspan': 1, 'lines': ['День 3'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 10, 'colspan': 1, 'rowspan': 1, 'lines': ['День 4'], 'font': 'Arial', 'pt': 8.0, 'style': 'Bold', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 11, 'colspan': 1, 'rowspan': 1, 'lines': ['<4'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 11, 'colspan': 1, 'rowspan': 1, 'lines': ['-'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 11, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 11, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 11, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 11, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 12, 'colspan': 1, 'rowspan': 1, 'lines': ['4-5'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 12, 'colspan': 1, 'rowspan': 1, 'lines': ['1-3'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 12, 'colspan': 1, 'rowspan': 1, 'lines': ['ПО*'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 12, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 12, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 12, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 13, 'colspan': 1, 'rowspan': 1, 'lines': ['6-12'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 13, 'colspan': 1, 'rowspan': 1, 'lines': ['4-5'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 13, 'colspan': 1, 'rowspan': 1, 'lines': ['80%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 13, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 13, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 13, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 14, 'colspan': 1, 'rowspan': 1, 'lines': ['12-20'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 14, 'colspan': 1, 'rowspan': 1, 'lines': ['6-8'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 14, 'colspan': 1, 'rowspan': 1, 'lines': ['60%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 14, 'colspan': 1, 'rowspan': 1, 'lines': ['80%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 14, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 14, 'colspan': 1, 'rowspan': 1, 'lines': [], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 15, 'colspan': 1, 'rowspan': 1, 'lines': ['>20'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 15, 'colspan': 1, 'rowspan': 1, 'lines': ['>8'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 2, 'row': 15, 'colspan': 1, 'rowspan': 1, 'lines': ['50%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 3, 'row': 15, 'colspan': 1, 'rowspan': 1, 'lines': ['60%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 4, 'row': 15, 'colspan': 1, 'rowspan': 1, 'lines': ['80%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 5, 'row': 15, 'colspan': 1, 'rowspan': 1, 'lines': ['100%'], 'font': 'Arial', 'pt': 8.2, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 16, 'colspan': 6, 'rowspan': 1, 'lines': ['*ПО = пониженные ожидания работника и наблюдение'], 'font': 'Arial', 'pt': 6.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'L', 'v': 'C', 'underline': False, 'fill': None},
    ],
    'horizontals': {
        0: [(0, 6, 0.5)],
        1: [(0, 6, 0.5)],
        2: [(1, 6, 0.5)],
        3: [(0, 6, 0.5)],
        4: [(0, 6, 0.5)],
        5: [(0, 6, 0.5)],
        6: [(0, 6, 0.5)],
        7: [(0, 6, 0.5)],
        8: [(0, 6, 0.5)],
        9: [(0, 6, 0.5)],
        10: [(2, 6, 0.5)],
        11: [(0, 6, 0.5)],
        12: [(0, 6, 0.5)],
        13: [(0, 6, 0.5)],
        14: [(0, 6, 0.5)],
        15: [(0, 6, 0.5)],
        16: [(0, 6, 0.5)],
        17: [(0, 6, 0.5)],
    },
    'verticals': {
        0: [(0, 17, 0.5)],
        1: [(1, 8, 0.5), (9, 16, 0.5)],
        2: [(2, 8, 0.5), (9, 16, 0.5)],
        3: [(10, 16, 0.5)],
        4: [(10, 16, 0.5)],
        5: [(10, 16, 0.5)],
        6: [(0, 17, 0.5)],
    },
    '_px_grid': {'x': [12.5, 75.5, 241, 307, 373.5, 439.5, 506], 'y': [300, 314, 325, 337, 350.5, 363.5, 377, 390.5, 404, 417.5, 441, 452.5, 466, 479, 493, 506, 520, 529.5]},
    '_line_darkness_px': {'h': {0: [0.63], 1: [0.56], 2: [0.63], 3: [0.63], 4: [0.56], 5: [0.94], 6: [0.56], 7: [0.57], 8: [0.63], 9: [0.56], 10: [0.63], 11: [0.57], 12: [0.63], 13: [0.56], 14: [0.63], 15: [0.57], 16: [0.63], 17: [0.57]},
                          'v': {0: [1.0], 1: [1.06, 1.06], 2: [0.63, 0.63], 3: [1.06], 4: [0.56], 5: [0.75], 6: [0.63]}},
})

# ----------------------------------------------------------------------------------------------------
# P3: Без точки на конце - как на скриншоте.
ELEMENTS.append({
    'type': 'para',
    'id': 'cap52',
    'runs': [('Рис. 52', 'Regular')],
    'font': 'Times New Roman',
    'pt': 12,
    'color': (0, 0, 0),
    'align': 'C',
    'baseline_mm': 151.21,
    'ink_left_mm': 66.27,
    'ink_right_mm': 78.63,
    'center_x_mm': 72.45,
})

# ----------------------------------------------------------------------------------------------------
# P4: «Рис. 52.» - жирное (Bold) с точкой; начинается на x=308 px.
ELEMENTS.append({
    'type': 'para',
    'id': 'title3',
    'runs': [('Таблица акклиматизации / ре-акклиматизации ', 'Regular'), ('Рис. 52.', 'Bold')],
    'font': 'Times New Roman',
    'pt': 12,
    'color': (0, 0, 0),
    'align': 'L',
    'baseline_mm': 155.99,
    'ink_left_mm': -0.28,
    'ink_right_mm': 97.72,
    'center_x_mm': 48.72,
})

# ----------------------------------------------------------------------------------------------------
# T3: Оригинал похож на Calibri ~9-9.5 pt (по Carlito ширина и высота сходятся на 9.3); кегли - Arial по ширине.
# Сетка: 2 колонки, 6 строк (шапка + 5). Левая колонка - по центру, правая - влево, обе прижаты к верху.
# Кружки на левой/правой рамке около y=617 px - маркеры Word, не переносить. Межстрочный шаг 17 px = 13.5 pt.
# Нижняя линия таблицы - последняя строка скриншота (y=751 px); если таблица продолжалась - за кадром.
ELEMENTS.append({
    'type': 'table',
    'id': 'T3',
    'top_mm': 158.24,
    'left_mm': 0.14,
    'width_mm': 139.56,
    'height_mm': 49.98,
    'col_widths_mm': [49.0, 90.56],
    'row_heights_mm': [4.49, 9.13, 9.13, 9.13, 8.99, 9.13],
    'cell_pad_lr_mm': 1.2,
    'leading_pt': 13.5,
    'cells': [
        {'col': 0, 'row': 0, 'colspan': 1, 'rowspan': 1, 'lines': ['Эквивалентная температура'], 'font': 'Arial', 'pt': 8.1, 'style': 'BoldItalic', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 1, 'row': 0, 'colspan': 1, 'rowspan': 1, 'lines': ['Следствия - действия'], 'font': 'Arial', 'pt': 8.1, 'style': 'BoldItalic', 'color': (0, 0, 102), 'h': 'C', 'v': 'C', 'underline': False, 'fill': None},
        {'col': 0, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Ниже -30°C'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 1, 'row': 1, 'colspan': 1, 'rowspan': 1, 'lines': ['Наружные работы не производятся, если того не требуют', 'вопросы безопасности или операционные перспективы'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'L', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 0, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['Ниже -21°C'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 1, 'row': 2, 'colspan': 1, 'rowspan': 1, 'lines': ['Наружное рабочее время менее 50% рабочего часа'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'L', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 0, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['Ниже -12°C'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 1, 'row': 3, 'colspan': 1, 'rowspan': 1, 'lines': ['Наружное рабочее время менее 75% рабочего часа'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'L', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 0, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['Ниже -6°C'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 1, 'row': 4, 'colspan': 1, 'rowspan': 1, 'lines': ['Наружное рабочее время менее 90% рабочего часа'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'L', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 0, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['Выше -6°C'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'C', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
        {'col': 1, 'row': 5, 'colspan': 1, 'rowspan': 1, 'lines': ['Обычно наружное рабочее время составляет 100% рабочего', 'часа'], 'font': 'Arial', 'pt': 8.5, 'style': 'Regular', 'color': (0, 0, 102), 'h': 'L', 'v': 'T', 'underline': False, 'fill': None, 'first_baseline_mm': 3.65},
    ],
    'horizontals': {
        0: [(0, 2, 0.5)],
        1: [(0, 2, 0.5)],
        2: [(0, 2, 0.5)],
        3: [(0, 2, 0.5)],
        4: [(0, 2, 0.5)],
        5: [(0, 2, 0.5)],
        6: [(0, 2, 0.5)],
    },
    'verticals': {
        0: [(0, 6, 0.5)],
        1: [(0, 6, 0.5)],
        2: [(0, 6, 0.5)],
    },
    '_px_grid': {'x': [9.5, 184, 506.5], 'y': [573, 589, 621.5, 654, 686.5, 718.5, 751]},
    '_line_darkness_px': {'h': {0: [0.58], 1: [1.07], 2: [0.64], 3: [0.57], 4: [0.96], 5: [0.57], 6: [0.58]},
                          'v': {0: [0.86], 1: [1.09], 2: [0.76]}},
})

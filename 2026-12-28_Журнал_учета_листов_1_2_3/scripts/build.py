# -*- coding: utf-8 -*-
"""«Журнал предварительного учета листов» в файле заказчицы (IDML InDesign 18.4, 15 стр.) -> журналы № 1–3 по 100 стр.
Стр. 1 – титул, 2–99 – таблица (98 стр. × 48 строк), 100 – «прошнуровано». Нумерация «N. » сквозная:
№ 1: 1–4704, № 2: 4705–9408, № 3: 9409–14112.
Всё делается правкой исходного XML заказчицы: та же таблица (строки добавлены копированием её же строк),
те же фреймы (цепочка продолжена копиями её же фреймов), тот же лист «прошнуровано» (перенесён на стр. 100).
python3 -I build.py -> out/Zhurnal_ucheta_listov_N.idml"""
import os, re, zipfile, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "in", "src.idml")
PW = 595.275590551
NPAGES = 100
ROWS_PER_PAGE = 48
TABLE_PAGES = NPAGES - 2
NROWS = ROWS_PER_PAGE * TABLE_PAGES          # 4704

def load():
    z = zipfile.ZipFile(SRC); order = [i.filename for i in z.infolist()]
    return order, {n: z.read(n) for n in order}

def build(no, first, out):
    order, files = load()
    dm = files["designmap.xml"].decode("utf-8")
    # ---------------------------------------------------------------- таблица
    st = files["Stories/Story_u45e.xml"].decode("utf-8")
    t0 = st.index("<Table "); t1 = st.index("</Table>")
    tab = st[t0:t1]
    tself = re.search(r'<Table Self="([^"]+)"', tab).group(1)
    rows = re.findall(r"[ \t]*<Row [^>]*/>\n?", tab)
    cells = re.findall(r"[ \t]*<Cell .*?</Cell>\n?", tab, re.S)
    head_end = tab.index(rows[0]); cols_start = tab.index("<Column ")
    pre = tab[:head_end]
    cols = tab[tab.index(re.search(r"[ \t]*<Column ", tab).group(0)):tab.index(cells[0])]
    n_old = len(rows) - 1                                   # 624
    assert n_old == 624 and len(cells) == 5 * (n_old + 1)
    def rname(r): return re.search(r'Name="(\d+)"', r).group(1)
    assert [rname(r) for r in rows] == [str(i) for i in range(n_old + 1)]
    by = {}
    for c in cells:
        cc, rr = map(int, re.search(r'Name="(\d+):(\d+)"', c).group(1, 2)); by[(rr, cc)] = c
    tpl_row = rows[2]; tpl_cells = [by[(2, c)] for c in range(5)]
    def number(cell, n):
        if "<Content>" in cell:
            return re.sub(r"<Content>[^<]*</Content>", f"<Content>{n}. </Content>", cell, count=1)
        # пустая ячейка номера: вставить содержимое в её прогон (как у соседних строк)
        return re.sub(r"(<CharacterStyleRange [^>]*>.*?</Properties>)(\s*</CharacterStyleRange>)",
                      lambda m: m.group(1) + f"\n\t\t\t\t\t\t\t\t<Content>{n}. </Content>" + m.group(2), cell, count=1, flags=re.S)
    out_rows = [rows[0]]; out_cells = [by[(0, c)] for c in range(5)]
    for r in range(1, NROWS + 1):
        if r <= n_old - 1:                                   # строки заказчицы 1–623: только номер
            out_rows.append(rows[r]); out_cells += [number(by[(r, 0)], first + r - 1)] + [by[(r, c)] for c in range(1, 5)]
        else:                                                # 624 и дальше — копии строки 2
            rw = re.sub(r'Self="[^"]+"', f'Self="{tself}Rx{r}"', tpl_row, count=1)
            out_rows.append(re.sub(r'Name="\d+"', f'Name="{r}"', rw, count=1))
            for c in range(5):
                cl = re.sub(r'Self="[^"]+"', f'Self="{tself}x{r}c{c}"', tpl_cells[c], count=1)
                cl = re.sub(r'Name="\d+:\d+"', f'Name="{c}:{r}"', cl, count=1)
                if c == 0: cl = number(cl, first + r - 1)
                out_cells.append(cl)
    if first + NROWS - 1 >= 10000:      # пятизначные номера «14112.» не входят в графу 40,85 pt при полях ячейки 4 pt
        for i in range(5, len(out_cells), 5):
            out_cells[i] = re.sub(r'TextLeftInset="4" TextBottomInset="4" TextRightInset="4"',
                                  'TextLeftInset="1" TextBottomInset="4" TextRightInset="1"', out_cells[i], count=1)
    pre = re.sub(r'BodyRowCount="\d+"', f'BodyRowCount="{NROWS}"', pre)
    if no in (2, 3):                    # журналы № 2 и 3: шапка второй графы «№ м.к., гриф»
        assert "<Content>Уч.№ , гриф</Content>" in out_cells[1]
        out_cells[1] = out_cells[1].replace("<Content>Уч.№ , гриф</Content>", "<Content>№ м.к., гриф</Content>")
    tab2 = pre + "".join(out_rows) + cols + "".join(out_cells)
    st = st[:t0] + tab2 + st[t1:]
    files["Stories/Story_u45e.xml"] = st.encode("utf-8")
    # ---------------------------------------------------------------- развороты
    sp = {f: files[f].decode("utf-8") for f in files if f.startswith("Spreads/")}
    s811 = sp["Spreads/Spread_u811.xml"]; s438 = sp["Spreads/Spread_u438.xml"]
    # элементы листа «прошнуровано» (стр. 15) — вынуть
    rect = re.search(r"\t*<Rectangle Self=\"u18d\".*?</Rectangle>\n?", s811, re.S).group(0)
    tf197 = re.search(r"\t*<TextFrame Self=\"u197\".*?</TextFrame>\n?", s811, re.S).group(0)
    s811 = s811.replace(rect, "").replace(tf197, "")
    # фрейм таблицы для правой страницы — копия u84d (правая стр. разворота u438)
    tf_r = re.search(r"\t*<TextFrame Self=\"u84d\".*?</TextFrame>\n?", s438, re.S).group(0)
    tf_l = re.search(r"\t*<TextFrame Self=\"u848\".*?</TextFrame>\n?", s438, re.S).group(0)
    def frame_copy(tpl, fid, prev, nxt):
        x = re.sub(r'Self="[^"]+"', f'Self="{fid}"', tpl, count=1)
        x = re.sub(r'PreviousTextFrame="[^"]+"', f'PreviousTextFrame="{prev}"', x, count=1)
        return re.sub(r'NextTextFrame="[^"]+"', f'NextTextFrame="{nxt}"', x, count=1)
    # цепочка: u87a (стр. 14) -> zf15 (стр. 15) -> zf16 … -> zf99
    fid = {p: f"zf{p}" for p in range(15, TABLE_PAGES + 2)}
    assert 'Self="u87a"' in s811
    s811 = re.sub(r'(<TextFrame Self="u87a"[^>]*NextTextFrame=")n"', r'\1zf15"', s811, count=1)
    s811 = s811.replace("</Spread>", frame_copy(tf_r, fid[15], "u87a", fid[16]) + "</Spread>")
    # стр. 15 стала страницей таблицы: поля и правило макета как у остальных правых страниц таблицы
    pg15 = re.search(r'<Page Self="udc".*?</Page>', s811, re.S).group(0)
    mp_r = re.search(r"<MarginPreference [^>]*/>", re.findall(r"<Page Self=.*?</Page>", s438, re.S)[1]).group(0)
    pg15n = re.sub(r"<MarginPreference [^>]*/>", mp_r, pg15.replace('LayoutRule="UseMaster"', 'LayoutRule="Off"'), count=1)
    s811 = s811.replace(pg15, pg15n)
    sp["Spreads/Spread_u811.xml"] = s811
    # новые развороты 16–99 по образцу u438
    m = re.search(r'<Spread Self="u438"[^>]*ItemTransform="1 0 0 1 0 ([0-9.]+)"', s438); y438 = float(m.group(1))
    step = y438 - 1021.8897637780001
    step = 1021.8897637780001
    pages_tpl = re.findall(r"\t*<Page Self=.*?</Page>\n?", s438, re.S)
    def page_copy(tpl, pid, p):
        x = re.sub(r'Self="[^"]+"', f'Self="{pid}"', tpl, count=1)
        x = re.sub(r'Name="\d+"', f'Name="{p}"', x, count=1)
        return re.sub(r'(<ListItem type="long">)\d+(</ListItem>)', rf"\g<1>{p}\2", x, count=1)
    new_files = []
    k = 8                                                    # uca=0, u437..u811 = 1..7
    for p in range(16, TABLE_PAGES + 2, 2):
        x = s438
        for el in pages_tpl + [tf_l, tf_r]: x = x.replace(el, "")
        body = (page_copy(pages_tpl[0], f"zp{p}", p) + page_copy(pages_tpl[1], f"zp{p + 1}", p + 1)
                + frame_copy(tf_l, fid[p], fid[p - 1], fid[p + 1])
                + frame_copy(tf_r, fid[p + 1], fid[p], fid.get(p + 2, "n")))
        x = x.replace("</FlattenerPreference>", "</FlattenerPreference>\n" + body, 1)
        x = re.sub(r'<Spread Self="u438"', f'<Spread Self="zs{p}"', x, count=1)
        x = re.sub(r'(<Spread [^>]*ItemTransform="1 0 0 1 0 )[0-9.]+"', lambda m_: m_.group(1) + f'{k * step:.10f}"', x, count=1)
        fn = f"Spreads/Spread_zs{p}.xml"; sp[fn] = x; new_files.append(fn); k += 1
    # последний разворот: одна левая стр. 100 с листом «прошнуровано» (элементы сдвинуты с правой стр. на левую)
    x = s438
    for el in pages_tpl + [tf_l, tf_r]: x = x.replace(el, "")
    def shift(el):
        return re.sub(r'(ItemTransform="1 0 0 1 )(-?[0-9.e-]+) ', lambda m_: m_.group(1) + f"{float(m_.group(2)) - PW:.10f} ", el, count=1)
    body = page_copy(pages_tpl[0], "zp100", NPAGES) + shift(rect) + shift(tf197)
    x = x.replace("</FlattenerPreference>", "</FlattenerPreference>\n" + body, 1)
    x = re.sub(r'<Spread Self="u438"', '<Spread Self="zs100"', x, count=1)
    x = re.sub(r'PageCount="2"', 'PageCount="1"', x, count=1)
    x = re.sub(r'(<Spread [^>]*ItemTransform="1 0 0 1 0 )[0-9.]+"', lambda m_: m_.group(1) + f'{k * step:.10f}"', x, count=1)
    fn = "Spreads/Spread_zs100.xml"; sp[fn] = x; new_files.append(fn)
    # фрейм таблицы последней страницы таблицы (99) — конец цепочки
    for f in sp: files[f] = sp[f].encode("utf-8")
    # ---------------------------------------------------------------- designmap
    a = '<idPkg:Spread src="Spreads/Spread_u811.xml" />'; assert a in dm
    dm = dm.replace(a, a + "".join(f'\n\t<idPkg:Spread src="{f}" />' for f in new_files))
    sec = re.search(r"<Section [^>]*>", dm).group(0)
    sec2 = re.sub(r' Length="\d+"', f' Length="{NPAGES}"', sec)
    sec2 = re.sub(r'AlternateLayoutLength="\d+"', f'AlternateLayoutLength="{NPAGES}"', sec2)
    dm = dm.replace(sec, sec2)
    dm = re.sub(r' Name="[^"]*\.indd"', f' Name="Журнал предварительного учета листов {no}.indd"', dm, count=1)
    files["designmap.xml"] = dm.encode("utf-8")
    pr = files["Resources/Preferences.xml"].decode("utf-8")
    files["Resources/Preferences.xml"] = re.sub(r'PagesPerDocument="\d+"', f'PagesPerDocument="{NPAGES}"', pr, count=1).encode("utf-8")
    i0 = order.index("Spreads/Spread_u811.xml")
    for j, f in enumerate(new_files): order.insert(i0 + 1 + j, f)
    if os.path.exists(out): os.remove(out)
    with zipfile.ZipFile(out, "w") as zz:
        zi = zipfile.ZipInfo("mimetype", date_time=(2026, 12, 28, 0, 0, 0)); zi.compress_type = zipfile.ZIP_STORED
        zz.writestr(zi, files["mimetype"])
        for fn in order:
            if fn != "mimetype": zz.writestr(fn, files[fn], compress_type=zipfile.ZIP_DEFLATED)
    return first + NROWS - 1

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    first = 1
    for no in (1, 2, 3):
        last = build(no, first, os.path.join(HERE, "out", f"Zhurnal_ucheta_listov_{no}.idml"))
        print(f"журнал {no}: {first}–{last}")
        first = last + 1

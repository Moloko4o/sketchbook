# -*- coding: utf-8 -*-
"""Согласование spec_left.py (графы 1–11) и spec_right.py (графы 12–21) в одну таблицу на разворот.

Решения согласования (общие для обеих половин):
  * шапка = 2 строки: на левой все ячейки rowspan=2; на правой «Выявлено при экспертизе» над 12–14;
    высоты шапки общие: верх HDR_TOP, низ = (сумма шапки по spec_left) − HDR_TOP;
  * строка номеров и тело (N_BODY × BODY) — общие (по spec_left; spec_right совпадает);
  * кегль шапки один на всю таблицу: HEAD_PT = 8,0 pt Cambria Regular, интерлиньяж 10,5; номера 8 pt;
  * все линии 0,75 pt, закрытая рамка (наружные вертикали слева и справа), 11|12 — обычная внутренняя линия;
  * гр. 16 расширена за счёт гр. 15 ровно настолько, чтобы самая длинная строка имела зазор ≥ 0,8 мм с каждой стороны.
"""
import os, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
HDR_TOP_MM = 7.70
HEAD_PT, HEAD_LEAD = 8.0, 10.5
NUM_PT, NUM_LEAD = 8.0, 8.0
RULE_PT = 0.75
INS_LR_MM, INS_TB_MM = 0.8, 0.5
GAP_MIN_MM = 0.8

def _load(name):
    p = os.path.join(HERE, name)
    s = importlib.util.spec_from_file_location(name[:-3], p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m

def build(FW, FH, split_pt, n_spreads, test, style, Table, MM, warn):
    from reportlab.pdfbase import pdfmetrics
    L, R = _load("spec_left.py"), _load("spec_right.py")
    st_h = style("КЭК шапка", HEAD_PT, "Regular", "C", HEAD_LEAD)
    st_n = style("КЭК номера граф", NUM_PT, "Regular", "C", NUM_LEAD)
    st_e = style("КЭК ячейка", 9, "Regular", "L", 10.8)

    # ---- высоты
    assert L.N_BODY == R.N_BODY and abs(L.BODY_ROW_MM - R.BODY_ROW_MM) < 1e-9 and abs(L.NUMS_MM - R.NUMS_MM) < 1e-9
    hdr_total = L.HEADER_MM
    if abs(R.HEADER_MM - hdr_total) > 1e-6: warn.append(f"высота шапки: левая {hdr_total}, правая {R.HEADER_MM} — взята левая")
    rows_mm = [HDR_TOP_MM, hdr_total - HDR_TOP_MM, L.NUMS_MM]
    body_mm = [L.BODY_ROW_MM] * L.N_BODY
    tot = sum(rows_mm) + sum(body_mm)
    assert abs(tot - FH / MM) < 0.01, (tot, FH / MM)
    # точная подгонка в pt: последняя строка тела забирает остаток (< 0,01 мм)
    rows = [r * MM for r in rows_mm] + [b * MM for b in body_mm]
    rows[-1] += FH - sum(rows)
    body = rows[3:]
    all_rows = rows[:3] + body * n_spreads

    # ---- ширины
    cl = list(L.COLS_MM); cr = list(R.COLS_MM)
    # гр. 16 (индекс 4 справа) за счёт гр. 15 (индекс 3)
    def need_mm(lines, pt):
        return max(pdfmetrics.stringWidth(t, "C-Regular", pt) for t in lines) * 1.02 / MM + 2 * GAP_MIN_MM   # +2 % на метрики InDesign
    r16 = next(c for c in R.CELLS if c[0] == 4 and c[1] == 0)
    need = need_mm(r16[4], HEAD_PT)
    widen = 0.0
    if need > cr[4]:
        widen = round(int((need - cr[4]) / 0.05 + 0.999) * 0.05, 2)
        cr[4] += widen; cr[3] -= widen
    cols_mm = cl + cr
    cols = [c * MM for c in cols_mm]
    # точная подгонка: левая половина = split_pt, правая = FW − split_pt (поправки < 0,01 мм — в самую широкую графу половины)
    sl = sum(cols[:11]); cols[10] += split_pt - sl
    sr = sum(cols[11:]); cols[14] += (FW - split_pt) - sr
    assert abs(sum(cols[:11]) - split_pt) < 1e-9 and abs(sum(cols) - FW) < 1e-9

    # ---- ячейки
    ins_h = (INS_TB_MM * MM, INS_LR_MM * MM, INS_TB_MM * MM, INS_LR_MM * MM)
    ins_n = (0.0, INS_LR_MM * MM, 0.0, INS_LR_MM * MM)
    cells = []
    for spec, off in ((L, 0), (R, 11)):
        for c, r, cs, rs, lines, wg, pt, h, v in spec.CELLS:
            num = r == 2
            assert wg == "Regular"
            cells.append(dict(c=c + off, r=r, cs=cs, rs=rs, text=list(lines), st=st_n if num else st_h,
                              h="C", v="C", ins=ins_n if num else ins_h))
    ins_e = (INS_TB_MM * MM, INS_LR_MM * MM, INS_TB_MM * MM, INS_LR_MM * MM)
    hw = lambda i, c: RULE_PT
    vw = lambda j, r: RULE_PT
    T = Table(cols, all_rows, cells, 3, hw, vw, ins_e)
    T.empty_style = st_e
    for d in T.cells:
        if d["st"] is None: d["st"] = st_e
    T.check_fit()
    meta = dict(spine_col=11, body_per_spread=len(body), widen16_mm=widen, need16_mm=need, rows_mm=rows_mm,
                cols_mm=cols_mm, head_pt=HEAD_PT, head_lead=HEAD_LEAD, num_pt=NUM_PT, rule_pt=RULE_PT)
    return T, meta

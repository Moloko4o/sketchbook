# -*- coding: utf-8 -*-
"""Векторный разбор страниц исходного PDF: таблица (сетка, объединения, текст по ячейкам, заливка), текст вне таблицы."""
import pdfplumber, json, sys, collections
SRC = sys.argv[1]; OUT = sys.argv[2]; P0, P1 = int(sys.argv[3]), int(sys.argv[4])
def st(fn):
    fn = fn.split('+', 1)[-1]
    b = 'Bold' in fn; i = 'Italic' in fn
    return 'BoldItalic' if b and i else 'Bold' if b else 'Italic' if i else 'Regular'
def cl(v, vals, tol=1.2):
    for x in vals:
        if abs(x - v) <= tol: return x
    return None
res = {}
pdf = pdfplumber.open(SRC)
for pn in range(P0, P1 + 1):
    p = pdf.pages[pn - 1]
    H = []; V = []
    for l in p.lines:
        if abs(l['top'] - l['bottom']) < 0.3: H.append((min(l['x0'], l['x1']), max(l['x0'], l['x1']), l['top']))
        elif abs(l['x0'] - l['x1']) < 0.3: V.append((l['x0'], min(l['top'], l['bottom']), max(l['top'], l['bottom'])))
    for r in p.rects:
        if r['stroke'] and r.get('linewidth', 0) > 0:
            x0, x1, t, b = r['x0'], r['x1'], r['top'], r['bottom']
            H += [(x0, x1, t), (x0, x1, b)]; V += [(x0, t, b), (x1, t, b)]
    fills = [(r['x0'], r['top'], r['x1'], r['bottom'], r['non_stroking_color']) for r in p.rects if r['fill']]
    words = p.extract_words(extra_attrs=['fontname', 'size'], keep_blank_chars=False, use_text_flow=True)
    page = dict(w=p.width, h=p.height)
    if V and H:
        # кластеры x/y
        xs = []
        for x, _, _ in sorted(V):
            if not xs or x - xs[-1] > 1.2: xs.append(x)
        ys = []
        for _, _, y in sorted(H, key=lambda t: t[2]):
            if not ys or y - ys[-1] > 1.2: ys.append(y)
        X0, X1, Y0, Y1 = xs[0], xs[-1], ys[0], ys[-1]
        def hcov(y, xa, xb):
            segs = sorted((a, b) for a, b, yy in H if abs(yy - y) < 1.2)
            cur = xa
            for a, b in segs:
                if a <= cur + 1.0: cur = max(cur, b)
            return cur >= xb - 1.0
        def vcov(x, ya, yb):
            segs = sorted((a, b) for xx, a, b in V if abs(xx - x) < 1.2)
            cur = ya
            for a, b in segs:
                if a <= cur + 1.0: cur = max(cur, b)
            return cur >= yb - 1.0
        nc, nr = len(xs) - 1, len(ys) - 1
        # объединение: union-find по отсутствующим внутренним граням
        par = list(range(nc * nr))
        def f(a):
            while par[a] != a: par[a] = par[par[a]]; a = par[a]
            return a
        for r in range(nr):
            for c in range(nc):
                if c + 1 < nc and not vcov(xs[c + 1], ys[r], ys[r + 1]): par[f(r * nc + c)] = f(r * nc + c + 1)
                if r + 1 < nr and not hcov(ys[r + 1], xs[c], xs[c + 1]): par[f(r * nc + c)] = f((r + 1) * nc + c)
        groups = collections.defaultdict(list)
        for r in range(nr):
            for c in range(nc): groups[f(r * nc + c)].append((r, c))
        cells = []
        for g in groups.values():
            rr = [r for r, c in g]; cc = [c for r, c in g]
            r0, r1, c0, c1 = min(rr), max(rr), min(cc), max(cc)
            if len(g) != (r1 - r0 + 1) * (c1 - c0 + 1): print('!! неправильная ячейка', pn, g[:4])
            cells.append(dict(r=r0, c=c0, rs=r1 - r0 + 1, cs=c1 - c0 + 1, words=[]))
        def cell_at(x, y):
            for d in cells:
                if xs[d['c']] - 0.5 <= x <= xs[d['c'] + d['cs']] + 0.5 and ys[d['r']] - 0.5 <= y <= ys[d['r'] + d['rs']] + 0.5: return d
        outside = []
        for w in words:
            cx, cy = (w['x0'] + w['x1']) / 2, (w['top'] + w['bottom']) / 2
            d = cell_at(cx, cy) if (X0 <= cx <= X1 and Y0 <= cy <= Y1) else None
            item = dict(t=w['text'], x0=round(w['x0'], 2), x1=round(w['x1'], 2), top=round(w['top'], 2), bot=round(w['bottom'], 2), s=st(w['fontname']), sz=round(w['size'], 2))
            (d['words'] if d else outside).append(item)
        def lines(ws):
            ws = sorted(ws, key=lambda w: (w['top'], w['x0'])); out = []
            for w in ws:
                if out and abs(out[-1]['top'] - w['top']) < 3: out[-1]['ws'].append(w)
                else: out.append(dict(top=w['top'], ws=[w]))
            return [dict(top=l['top'], text=' '.join(w['t'] for w in sorted(l['ws'], key=lambda w: w['x0'])),
                         styles=sorted(set(w['s'] for w in l['ws'])), sz=max(w['sz'] for w in l['ws']),
                         x0=min(w['x0'] for w in l['ws']), x1=max(w['x1'] for w in l['ws']),
                         runs=[(w['t'], w['s']) for w in sorted(l['ws'], key=lambda w: w['x0'])]) for l in out]
        for d in cells:
            d['lines'] = lines(d.pop('words'))
            x0, x1, y0, y1 = xs[d['c']], xs[d['c'] + d['cs']], ys[d['r']], ys[d['r'] + d['rs']]
            fl = [f_[4] for f_ in fills if f_[0] <= x0 + 1 and f_[2] >= x1 - 1 and f_[1] <= y0 + 1 and f_[3] >= y1 - 1]
            d['fill'] = fl[0] if fl else None
        cells.sort(key=lambda d: (d['r'], d['c']))
        page.update(xs=[round(x, 3) for x in xs], ys=[round(y, 3) for y in ys], cells=cells, outside=lines(outside))
    else:
        page.update(outside=None, text=p.extract_text(layout=False))
        def lines2(ws):
            ws = sorted(ws, key=lambda w: (round(w['top']), w['x0'])); out = []
            for w in ws:
                if out and abs(out[-1][0] - w['top']) < 3: out[-1][1].append(w)
                else: out.append([w['top'], [w]])
            return [dict(top=round(t, 2), x0=round(min(w['x0'] for w in l), 2), x1=round(max(w['x1'] for w in l), 2),
                         runs=[(w['text'], st(w['fontname']), round(w['size'], 2)) for w in sorted(l, key=lambda w: w['x0'])]) for t, l in out]
        page['outside'] = lines2(words)
    res[pn] = page
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=0)

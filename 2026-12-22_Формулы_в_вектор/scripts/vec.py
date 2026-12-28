"""Replace Word OMML formulas and Symbol-font characters with inline vector EMF pictures."""
import re, json, os, shutil, subprocess, zipfile, collections

R = '/home/claude/r3'
X = f'{R}/x'
OUT = f'{R}/vx'
shutil.rmtree(OUT, ignore_errors=True); shutil.copytree(X, OUT)
doc = open(f'{OUT}/word/document.xml', encoding='utf8').read()
meta = {m['i']: m for m in json.load(open(f'{R}/svg/meta.json'))}

PAT = re.compile(r'<m:oMathPara>.*?</m:oMathPara>|<m:oMath>.*?</m:oMath>|<w:r>(?:(?!</w:r>).)*?<w:sym w:font="Symbol" w:char="(F0[0-9A-F]{2})"/></w:r>|<w:r [^>]*>(?:(?!</w:r>).)*?<w:sym w:font="Symbol" w:char="(F0[0-9A-F]{2})"/></w:r>', re.S)
SYM = {'F0AE': '→', 'F053': 'Σ', 'F0BB': '≈'}

def para_size(pos):
    """font size (pt) of the paragraph around pos: first explicit w:sz in its runs, else 14."""
    s = doc.rfind('<w:p ', 0, pos); s2 = doc.rfind('<w:p>', 0, pos); s = max(s, s2)
    e = doc.find('</w:p>', pos)
    p = doc[s:e]
    p_nomath = re.sub(r'<m:oMath.*?</m:oMath>', '', p, flags=re.S)
    szs = re.findall(r'<w:sz w:val="(\d+)"', p_nomath)
    if szs: return collections.Counter(szs).most_common(1)[0][0] and int(collections.Counter(szs).most_common(1)[0][0]) / 2
    st = re.search(r'<w:pStyle w:val="([^"]+)"', p)
    if st:
        styles = open(f'{OUT}/word/styles.xml', encoding='utf8').read()
        m = re.search(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % re.escape(st.group(1)), styles, re.S)
        if m:
            z = re.search(r'<w:sz w:val="(\d+)"', m.group(0))
            if z: return int(z.group(1)) / 2
    return 14.0

items = []
for m in PAT.finditer(doc):
    if m.group(0).startswith('<m:'):
        own = re.findall(r'<w:sz w:val="(\d+)"', m.group(0))
        fs = int(own[0]) / 2 if own else para_size(m.start())
        items.append(dict(kind='para' if m.group(0).startswith('<m:oMathPara') else 'inline', start=m.start(), end=m.end(), fs=fs))
    else:
        code = m.group(1) or m.group(2)
        rpr = re.search(r'<w:rPr>.*?</w:rPr>', m.group(0), re.S)
        own = re.findall(r'<w:sz w:val="(\d+)"', m.group(0))
        fs = int(own[0]) / 2 if own else para_size(m.start())
        items.append(dict(kind='sym', code=code, start=m.start(), end=m.end(), fs=fs))
nmath = sum(1 for i in items if i['kind'] != 'sym')
print('formulas', nmath, 'symbols', sum(1 for i in items if i['kind'] == 'sym'))
assert nmath == len(meta), (nmath, len(meta))

# symbols -> SVG via MathJax
syms = [i for i in items if i['kind'] == 'sym']
json.dump([f'<math><mo>{SYM[s["code"]]}</mo></math>' if SYM[s['code']] != 'Σ' else '<math><mi mathvariant="normal">Σ</mi></math>' for s in syms],
          open(f'{R}/sym_mathml.json', 'w'), ensure_ascii=False)
json.dump([{k: v for k, v in i.items()} for i in items], open(f'{R}/items.json', 'w'), ensure_ascii=False)

# ---- SVG with absolute size in pt, then EMF
def vb(svg):
    v = [float(x) for x in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    return v
os.makedirs(f'{R}/emf_in', exist_ok=True)
k_m = 0; k_s = 0
for it in items:
    if it['kind'] == 'sym':
        k_s += 1; src = f'{R}/svgsym/s{k_s:03d}.svg'; name = f's{k_s:03d}'
    else:
        k_m += 1; src = f'{R}/svg/f{k_m:03d}.svg'; name = f'f{k_m:03d}'
    svg = open(src, encoding='utf8').read()
    x, y, w, h = vb(svg)
    PX, PY = (120, 300) if it['kind'] == 'para' else (120, 60)   # padding (1/1000 em) so overhangs are not clipped
    x, y, w, h = x - PX, y - PY, w + 2 * PX, h + 2 * PY
    pass
    fs = it['fs']
    import math
    MM = 72 / 25.4
    wpt, hpt = w / 1000 * fs, h / 1000 * fs
    # make the 10x page a whole number of mm (Inkscape rounds the EMF frame to 1 mm):
    # widen on the right, heighten on the top, so the baseline offset stays exact
    dw = (math.ceil(wpt * 10 / MM - 1e-6) * MM / 10 - wpt) / fs * 1000
    dh = (math.ceil(hpt * 10 / MM - 1e-6) * MM / 10 - hpt) / fs * 1000
    w += dw; y -= dh; h += dh
    wpt, hpt = w / 1000 * fs, h / 1000 * fs
    # move origin to 0,0 (LibreOffice clips SVGs with negative viewBox origin)
    m = re.search(r'<svg[^>]*>', svg)
    svg = svg[:m.end()] + f'<g transform="translate({-x},{-y})">' + svg[m.end():].rsplit('</svg>', 1)[0] + '</g></svg>'
    svg = re.sub(r'viewBox="[^"]+"', f'viewBox="0 0 {w} {h}"', svg, count=1)
    k = 10.0   # large page so EMF frame rounding (1 mm) is negligible   # enlarge for EMF precision but keep 16-bit coords in range
    svg = re.sub(r' width="[^"]*"', f' width="{wpt * k:.3f}pt"', svg, count=1)
    svg = re.sub(r' height="[^"]*"', f' height="{hpt * k:.3f}pt"', svg, count=1)
    svg = svg.replace('currentColor', '#000000')
    open(f'{R}/emf_in/{name}.svg', 'w', encoding='utf8').write(svg)
    it.update(name=name, wpt=wpt, hpt=hpt, desc_pt=(h + y) / 1000 * fs)
json.dump(items, open(f'{R}/items.json', 'w'), ensure_ascii=False)
print('svg ready', len(items))

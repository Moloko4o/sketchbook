import json, re, os, shutil, zipfile
R = '/home/claude/r3'; OUT = f'{R}/vx'
items = json.load(open(f'{R}/items.json'))
doc = open(f'{R}/x/word/document.xml', encoding='utf8').read()
rels = open(f'{R}/x/word/_rels/document.xml.rels', encoding='utf8').read()
ct = open(f'{R}/x/[Content_Types].xml', encoding='utf8').read()
EMU = 12700
os.makedirs(f'{OUT}/word/media', exist_ok=True)
NS = ('xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" ')

def drawing(rid, n, it):
    import struct
    fr = struct.unpack_from('<4i', open(f'{R}/emf/' + it['name'] + '.emf', 'rb').read(), 24)
    fw, fh = (fr[2] - fr[0]) / 2540 * 7.2, (fr[3] - fr[1]) / 2540 * 7.2   # EMF frame, pt (page was 10x)
    it['extra_b'] = fh - it['hpt']   # Inkscape rounds the frame up; the extra is blank at bottom/right
    cx, cy = round(fw * EMU), round(fh * EMU)
    title = 'Формула' if it['kind'] != 'sym' else 'Символ'
    return (f'<w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">'
            f'<wp:extent cx="{cx}" cy="{cy}"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
            f'<wp:docPr id="{5000 + n}" name="{title} {it["name"]}"/>'
            '<wp:cNvGraphicFramePr><a:graphicFrameLocks xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            '<a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            '<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:nvPicPr><pic:cNvPr id="{5000 + n}" name="{it["name"]}.emf"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
            '</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing>')

new_rels = []
for n, it in sorted(enumerate(items), key=lambda t: -t[1]['start']):
    rid = f'rIdVec{n + 1}'
    shutil.copy(f'{R}/emf/{it["name"]}.emf', f'{OUT}/word/media/{it["name"]}.emf')
    new_rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{it["name"]}.emf"/>')
    run = f'<w:r>{{RPR}}{drawing(rid, n + 1, it)}</w:r>'
    pos = round(-(it['desc_pt'] + it['extra_b']) * 2)
    run = run.replace('{RPR}', f'<w:rPr><w:position w:val="{pos}"/></w:rPr>' if pos else '')
    s, e = it['start'], it['end']
    doc = doc[:s] + run + doc[e:]
    if it['kind'] == 'para':
        ps = max(doc.rfind('<w:p ', 0, s), doc.rfind('<w:p>', 0, s))
        pe = doc.find('>', ps) + 1
        ppr_end = doc.find('</w:pPr>', pe)
        if doc.startswith('<w:pPr>', pe) and ppr_end != -1:
            ppr = doc[pe:ppr_end]
            ppr2 = re.sub(r'<w:jc w:val="[^"]*"/>', '', ppr)
            ppr2 = re.sub(r'<w:ind [^>]*/>', '', ppr2)
            # w:ind must precede w:jc; both go before rPr in pPr sequence
            ins = '<w:ind w:firstLine="0"/><w:jc w:val="center"/>'
            if '<w:rPr>' in ppr2: ppr2 = ppr2.replace('<w:rPr>', ins + '<w:rPr>', 1)
            else: ppr2 = ppr2 + ins
            doc = doc[:pe] + ppr2 + doc[ppr_end:]
        else:
            doc = doc[:pe] + '<w:pPr><w:ind w:firstLine="0"/><w:jc w:val="center"/></w:pPr>' + doc[pe:]
open(f'{OUT}/word/document.xml', 'w', encoding='utf8').write(doc)
rels = rels.replace('</Relationships>', ''.join(new_rels) + '</Relationships>')
open(f'{OUT}/word/_rels/document.xml.rels', 'w', encoding='utf8').write(rels)
if 'Extension="emf"' not in ct:
    ct = ct.replace('<Default ', '<Default Extension="emf" ContentType="image/x-emf"/><Default ', 1)
open(f'{OUT}/[Content_Types].xml', 'w', encoding='utf8').write(ct)
from lxml import etree
etree.fromstring(doc.encode())
assert '<m:oMath' not in doc and 'w:sym ' not in doc
dst = f'{R}/Раздел_3_формулы_в_векторе.docx'
src = zipfile.ZipFile(f'{R}/orig.docx')
with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as z:
    names = [i.filename for i in src.infolist()]
    for nme in names: z.write(f'{OUT}/{nme}', nme)
    for f in sorted(os.listdir(f'{OUT}/word/media')):
        a = f'word/media/{f}'
        if a not in names: z.write(f'{OUT}/{a}', a)
print(dst)

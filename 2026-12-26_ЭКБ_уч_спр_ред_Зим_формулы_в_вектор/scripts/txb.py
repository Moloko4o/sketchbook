# проверочный файл: содержимое надписей (VML), которых не видно в LibreOffice, выложено в тело
from geom import *; import zipfile,glob
src=glob.glob('/home/claude/w2/ЭКБ*векторе.docx')[0]; z=zipfile.ZipFile(src)
t=etree.fromstring(z.read('word/document.xml'),etree.XMLParser(huge_tree=True)); b=t[0]
bx=[x for x in b.iter(W+'txbxContent')]; sect=b[-1]; out=[]
for x in bx:
    if any(a.tag==W+'txbxContent' for a in x.iterancestors()): continue
    if x.find('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip') is None: continue
    out+= [copy.deepcopy(c) for c in x]+[etree.Element(W+'p')]
for c in list(b): b.remove(c)
for c in out:
    for q in list(c.iter(W+'pict')): q.getparent().remove(q)
    for q in list(c.iter(W+'tblpPr')): q.getparent().remove(q)
    b.append(c)
b.append(sect)
with zipfile.ZipFile('txb.docx','w',zipfile.ZIP_DEFLATED) as o:
    for n in z.namelist(): o.writestr(n,etree.tostring(t) if n=='word/document.xml' else z.read(n))

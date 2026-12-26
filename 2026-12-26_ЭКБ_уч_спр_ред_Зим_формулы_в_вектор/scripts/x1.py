import sys; sys.path.insert(0,'/home/claude/w2')
from omml import *
t=etree.parse('/home/claude/w2/x/word/document.xml',etree.XMLParser(huge_tree=True))
out=[];d=[]
for i,m in enumerate(t.getroot().iter(M+'oMath')):
    disp=m.getparent().tag==M+'oMathPara'
    its=items(m) if txt(m).strip() else [('X','<mi>x</mi>')]
    if not ''.join(txt(m)).strip() : pass
    out.append(wrap(its,disp))
json.dump(out,open('/home/claude/w2/mathml.json','w'),ensure_ascii=False); print(len(out),len(set(out)))

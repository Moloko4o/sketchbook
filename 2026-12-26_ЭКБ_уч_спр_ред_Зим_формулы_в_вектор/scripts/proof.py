from geom import *
import subprocess,cv2,numpy as np,glob
from PIL import Image,ImageDraw,ImageFont
idx=json.load(open('index.json')); os=__import__('os'); os.makedirs('png',exist_ok=True); os.makedirs('proof',exist_ok=True)
t=etree.parse('/home/claude/w2/x/word/document.xml',etree.XMLParser(huge_tree=True)); ms=list(t.getroot().iter(M+'oMath'))
def lin(p):
    s=''
    for c in p:
        k=c.tag.split('}')[1]; g=lambda n:'' if c.find(M+n) is None else lin(c.find(M+n))
        if k=='r':
            x=''.join(e.text or '' for e in c.findall(M+'t')); q=c.find(M+'rPr/'+M+'sty')
            w=c.find(W+'rPr/'+W+'color') is not None
            if q is not None and x.strip() and re.search('[A-Za-zА-я]',x): x='«'+x+'»' if q.get(M+'val')=='p' else '*'+x+'*'
            s+='БЕЛ<'+x+'>' if w else x
        elif k=='sSub': s+=g('e')+'_{'+g('sub')+'}'
        elif k=='sSup': s+=g('e')+'^{'+g('sup')+'}'
        elif k=='sSubSup': s+=g('e')+'_{'+g('sub')+'}^{'+g('sup')+'}'
        elif k=='bar': s+='черта['+g('e')+']'
        elif k=='f': s+='дробь('+g('num')+' / '+g('den')+')'
        elif k=='d':
            a=[c.find(M+'dPr/'+M+n) for n in('begChr','endChr')]; a=['()'[n] if v is None else v.get(M+'val') for n,v in enumerate(a)]
            s+=a[0]+'|'.join(lin(e) for e in c.findall(M+'e'))+a[1]
        elif k=='m': s+='матрица['+' // '.join(' & '.join(lin(e) for e in r.findall(M+'e')) for r in c.findall(M+'mr'))+']'
        elif k=='nary': s+=(c.find(M+'naryPr/'+M+'chr').get(M+'val'))+'_{'+g('sub')+'}^{'+g('sup')+'}'+g('e')
    return s
seen={}; L=[]
for n,m in enumerate(ms,1):
    k=lin(m)
    if not k.strip(): continue
    seen.setdefault(k,n); 
for k,n in seen.items(): L.append((n,k))
names={}
for a in idx: names.setdefault(int(a[0][8:11]),[]).append(a[0])
def im(n):
    q=[]
    for nm in names[n]:
        subprocess.run(['pdftoppm','-r','220','-png','-singlefile',f'pdf/{nm}.pdf',f'png/{nm}']); q.append(Image.open(f'png/{nm}.png').convert('RGB'))
    w=max(i.width for i in q);h=sum(i.height+4 for i in q); s=Image.new('RGB',(w,h),'white');y=0
    for i in q: s.paste(i,(0,y)); y+=i.height+4
    return s
F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
import textwrap
sheets=[];cur=[];H=0
def flush():
    global cur,H
    if not cur: return
    s=Image.new('RGB',(1500,H),'white');d=ImageDraw.Draw(s);y=0
    for n,k,i,tl in cur:
        h=max(i.height,20*len(tl))+14; d.text((5,y+5),f'{n}',font=F,fill='red'); d.text((55,y+5),'\n'.join(tl),font=F,fill='blue',spacing=3); s.paste(i,(700,y+5)); y+=h; d.line((0,y-3,1500,y-3),fill='#ccc')
    s.save(f'proof/p{len(sheets)+1:02d}.png'); sheets.append(1); cur=[];H=0
for n,k in L:
    i=im(n); 
    if i.width>790: i=i.resize((790,int(i.height*790/i.width)))
    tl=textwrap.wrap(k,68); h=max(i.height,20*len(tl))+14
    if H+h>1500: flush()
    cur.append((n,k,i,tl)); H+=h
flush(); print('уникальных',len(L),'листов',len(sheets))

import struct,glob,os,pickle,re
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.basePen import decomposeQuadraticSegment
LB='/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
FS='/usr/share/fonts/truetype/freefont/FreeSerif.ttf'; FSI='/usr/share/fonts/truetype/freefont/FreeSerifItalic.ttf'
FT={k:TTFont(k) for k in(LB,FS,FSI)}
SYM={0xb4:'×',0xf1:'⟩',0xe1:'⟨',0xa5:'∞',0xb9:'≠',0xb1:'±',0xb7:'•',0xec:'⎧',0xed:'⎨',0xee:'⎩',0xef:'⎪',0xd7:'⋅',0xa3:'≤',0xb3:'≥',0xce:'∈',0xe5:'∑',ord('D'):'Δ',ord('l'):'λ',ord('j'):'φ',ord('*'):'∗',ord('-'):'−'}
def glyph(font,ch):
    F=FT[font]; g=F.getBestCmap().get(ord(ch))
    if g is None: return None
    gs=F.getGlyphSet(); p=DecomposingRecordingPen(gs); gs[g].draw(p)
    u=F['head'].unitsPerEm; out=[];cur=None;last=None
    for op,a in p.value:
        if op=='moveTo': cur=[('M',a[0])]; last=a[0]
        elif op=='lineTo': cur.append(('L',a[0])); last=a[0]
        elif op=='qCurveTo':
            if a[-1] is None:
                off=a[:-1]; s=((off[-1][0]+off[0][0])/2,(off[-1][1]+off[0][1])/2); cur=[('M',s)]; last=s; a=off+(s,)
            for c,e in decomposeQuadraticSegment(a):
                c1=(last[0]+2/3*(c[0]-last[0]),last[1]+2/3*(c[1]-last[1])); c2=(e[0]+2/3*(c[0]-e[0]),e[1]+2/3*(c[1]-e[1]))
                cur.append(('C',c1,c2,e)); last=e
        elif op=='curveTo': cur.append(('C',)+tuple(a)); last=a[-1]
        elif op in('closePath','endPath'): out.append(cur)
    return [[(s[0],)+tuple((x/u,y/u) for x,y in s[1:]) for s in c] for c in out]
cache={}
def G(f,c):
    if (f,c) not in cache: cache[f,c]=glyph(f,c)
    return cache[f,c]
U=32.0
KIND={}
for a,k in ((0xe6,'('),(0xe9,'['),(0xec,'{'),(0xf6,')'),(0xf9,']'),(0xfc,'}')):
    for j in range(3): KIND[a+j]=k
KIND[0xef]='{'
def big(P):
    out=[];groups={}
    for x,y,h,ch in P:
        k=KIND[ch]
        for g in groups:
            if g[1]==k and abs(g[0]-x)<h*0.2: groups[g].append((y,h)); break
        else: groups[(x,k)]=[(y,h)]
    for (x,k),l in groups.items():
        # отдельные скобки одного вида на одной вертикали: разрыв > 1.6 em
        l.sort(); parts=[[l[0]]]
        for a in l[1:]:
            if a[0]-parts[-1][-1][0]>1.6*a[1]: parts.append([a])
            else: parts[-1].append(a)
        for q in parts:
            h=q[0][1]; t=q[0][0]-0.92*h; b=q[-1][0]+(0.08 if k in'{}' else 0.20)*h
            if len(q)==1: print('одиночный кусок',k)
            w=0.075*h; m=(t+b)/2
            if k in'()':
                xl=x+0.05*h; xr=x+0.33*h
                c=[('M',(xr,t)),('C',(xl,t+0.28*h+0.12*(b-t)),(xl-0.01*h,m-0.2*(b-t)),(xl,m)),('C',(xl-0.01*h,m+0.2*(b-t)),(xl,b-0.28*h-0.12*(b-t)),(xr,b)),
                   ('C',(xl+w+0.05*h,b-0.3*h-0.12*(b-t)),(xl+w,m+0.2*(b-t)),(xl+w,m)),('C',(xl+w,m-0.2*(b-t)),(xl+w+0.05*h,t+0.3*h+0.12*(b-t)),(xr,t))]
            elif k in'[]':
                xl=x+0.06*h; xr=x+0.36*h; v=0.045*h
                c=[('M',(xl,t)),('L',(xr,t)),('L',(xr,t+v)),('L',(xl+w,t+v)),('L',(xl+w,b-v)),('L',(xr,b-v)),('L',(xr,b)),('L',(xl,b))]
            else:
                s=x+0.20*h; r=0.30*h; tip=x+0.02*h; xr=x+0.44*h; e=0.02*h
                c=[('M',(xr,t)),('C',(s+0.02*h,t+0.02*h),(s,t+0.12*h),(s,t+r)),('L',(s,m-r)),('C',(s,m-0.10*h),(s-0.03*h,m-0.03*h),(tip,m)),
                   ('C',(s-0.03*h,m+0.03*h),(s,m+0.10*h),(s,m+r)),('L',(s,b-r)),('C',(s,b-0.12*h),(s+0.02*h,b-0.02*h),(xr,b)),
                   ('C',(s+w+0.03*h,b-0.05*h),(s+w,b-0.14*h),(s+w,b-r)),('L',(s+w,m+r)),('C',(s+w,m+0.10*h),(s+w-0.04*h,m+0.04*h),(tip+0.04*h,m)),
                   ('C',(s+w-0.04*h,m-0.04*h),(s+w,m-0.10*h),(s+w,m-r)),('L',(s+w,t+r)),('C',(s+w,t+0.14*h),(s+w+0.03*h,t+0.05*h),(xr,t))]
            if k in')]}':
                X=2*x+0.40*h; c=[(z[0],)+tuple((X-a,y) for a,y in z[1:]) for z in c]
            out.append(c)
    return out
def parse(fn):
    d=open(fn,'rb').read(); i=18; objs={};cur=None;pos=(0,0);cont=[];runs=[];txt='';pieces=[];W=H=0;pen=0
    while i<len(d):
        sz,f=struct.unpack_from('<IH',d,i); p=d[i+6:i+sz*2]
        if f==0 or sz<3: break
        def new(o):
            k=0
            while k in objs: k+=1
            objs[k]=o
        if f==0x20c: H,W=struct.unpack('<hh',p[:4])
        elif f==0x2fb:
            h,=struct.unpack_from('<h',p); new(('F',p[18:].split(b'\0')[0].decode('cp1251'),p[13],p[10],abs(h)))
        elif f==0x2fa: new(('P',max(struct.unpack_from('<h',p,2)[0],12)))
        elif f==0x12d:
            o=objs[struct.unpack('<H',p[:2])[0]]
            if o[0]=='F': cur=o
            else: pen=o[1]
        elif f==0x1f0: objs.pop(struct.unpack('<H',p[:2])[0],None)
        elif f==0x214: y,x=struct.unpack('<hh',p[:4]); pos=(x,y)
        elif f==0x213:
            y,x=struct.unpack('<hh',p[:4]); x0,y0=pos; w=pen/2
            if y==y0: a,b,c,e=min(x,x0),y-w,max(x,x0),y+w
            elif x==x0: a,b,c,e=x-w,min(y,y0),x+w,max(y,y0)
            else: a=None
            if a is None:
                import math
                l=math.hypot(x-x0,y-y0); nx,ny=-(y-y0)/l*w,(x-x0)/l*w
                cont.append([('M',(x0+nx,y0+ny)),('L',(x+nx,y+ny)),('L',(x-nx,y-ny)),('L',(x0-nx,y0-ny))])
            else: cont.append([('M',(a,b)),('L',(c,b)),('L',(c,e)),('L',(a,e))]); pos=(x,y)
        elif f==0xa32:
            y,x,n,o=struct.unpack_from('<hhhH',p); q=8+(8 if o&6 else 0); t=p[q:q+n]; q+=n+(n&1)
            dx=struct.unpack_from('<%dh'%n,p,q) if len(p)>=q+2*n else None
            _,nm,cs,it,h=cur; px,py=pos
            runs.append((h,px,py,nm))
            for k,ch in enumerate(t):
                if nm=='Symbol' and ch>=0xe6 and ch not in(0xf1,0xf2,0xf0):
                    pieces.append((round(px),py,h,ch)); txt+='('; px+=dx[k] if dx else 0; continue
                if nm=='Symbol' and ch>127 and ch not in SYM: print('SYM?',hex(ch),fn)
                if nm=='Symbol': c=SYM.get(ch,chr(ch)); fnt=FSI if it and c in'Δλφ' else FS
                else: c=bytes([ch]).decode({204:'cp1251',161:'cp1253'}.get(cs,'cp1252'),'replace'); fnt=LB
                txt+=c
                dash=t==b'-' and h>=384 and nm!='Symbol' and 'image507' not in fn
                g=G(fnt,'–' if dash else c)
                if nm=='Symbol' and c in '()' and g: g=[[(z[0],)+tuple((a*0.8,b) for a,b in z[1:]) for z in ct] for ct in g]
                if dash and g: g=[[(z[0],)+tuple((a*0.86-0.05,b) for a,b in z[1:]) for z in ct] for ct in g]
                if g is None: print('нет глифа',repr(c),fn); g=[]
                for ct in g: cont.append([(s[0],)+tuple((px+a*h,py-b*h) for a,b in s[1:]) for s in ct])
                px+= dx[k] if dx else 0
            pos=(px,py)
        i+=sz*2
    cont+=big(pieces)
    m=max(r[0] for r in runs if r[3]!='Symbol') if any(r[3]!='Symbol' for r in runs) else max(r[0] for r in runs)
    base=min((r for r in runs if r[0]>=m*0.95 and r[3]!='Symbol'),key=lambda r:r[1],default=runs[0])[2]
    if 9.5*U<m<11*U:  # единый кегль основного знака
        q=12*U/m; cont=[[(s[0],)+tuple((a*q,b*q) for a,b in s[1:]) for s in c] for c in cont]; base*=q; m*=q
    P=[pt for c in cont for s in c for pt in s[1:]]
    x0,x1=min(a for a,_ in P),max(a for a,_ in P);y0,y1=min(b for _,b in P),max(b for _,b in P)
    cont=[[(s[0],)+tuple(((a-x0)/U,(b-base)/U) for a,b in s[1:]) for s in c] for c in cont]
    return dict(c=cont,w=(x1-x0)/U,top=(y0-base)/U,bot=(y1-base)/U,txt=txt,ext=(W/U,H/U),em=m/U)
if __name__=='__main__':
    D={}
    for f in sorted(glob.glob('rx/word/media/*.wmf')): D[os.path.basename(f)]=parse(f)
    pickle.dump(D,open('formulas.pkl','wb'))
    from collections import Counter
    print(len(D),Counter(round(v['em'],1) for v in D.values()),sorted([round(v['w']) for v in D.values()])[-12:],max(v['bot']-v['top'] for v in D.values()))
    print(sum(len(c) for v in D.values() for c in v['c']))
    print([v['txt'] for v in list(D.values())[:12]])

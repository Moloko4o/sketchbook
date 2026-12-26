"""SVG(MathJax) -> контуры -> EMF (чёрный RGB 0,0,0) и PDF (чёрный K100)."""
from geom import *
import struct,os,zlib
SVG='{http://www.w3.org/2000/svg}'
def mul(a,b): return (a[0]*b[0]+a[2]*b[1],a[1]*b[0]+a[3]*b[1],a[0]*b[2]+a[2]*b[3],a[1]*b[2]+a[3]*b[3],a[0]*b[4]+a[2]*b[5]+a[4],a[1]*b[4]+a[3]*b[5]+a[5])
def tr(s):
    m=(1,0,0,1,0,0)
    for f,a in re.findall(r'(\w+)\(([^)]*)\)',s or ''):
        v=[float(x) for x in re.split(r'[ ,]+',a.strip())]
        if f=='translate': n=(1,0,0,1,v[0],v[1] if len(v)>1 else 0)
        elif f=='scale': n=(v[0],0,0,v[-1],0,0)
        elif f=='matrix': n=tuple(v)
        else: raise ValueError(f)
        m=mul(m,n)
    return m
def path(d):
    """-> [('M',pt)|('L',pt)|('C',p1,p2,p3)|('Z',)]"""
    out=[];cur=(0,0);last=None
    for c,a in re.findall(r'([MLHVQTCSZ])([^MLHVQTCSZ]*)',d):
        v=[float(x) for x in re.findall(r'-?\d*\.?\d+',a)]
        if c=='Z': out.append(('Z',));last=None;continue
        if c=='H':
            for x in v: cur=(x,cur[1]);out.append(('L',cur))
            last=None;continue
        if c=='V':
            for y in v: cur=(cur[0],y);out.append(('L',cur))
            last=None;continue
        n={'M':2,'L':2,'Q':4,'T':2,'C':6}[c]
        assert len(v)%n==0 and v,(c,a)
        for i in range(0,len(v),n):
            p=[(v[i+j],v[i+j+1]) for j in range(0,n,2)]
            if c=='M': out.append(('M' if i==0 else 'L',p[0]));last=None
            elif c=='L': out.append(('L',p[0]));last=None
            elif c=='C': out.append(('C',*p));last=None
            else:
                q=p[0] if c=='Q' else ((2*cur[0]-last[0],2*cur[1]-last[1]) if last else cur)
                e=p[-1]
                out.append(('C',(cur[0]+2/3*(q[0]-cur[0]),cur[1]+2/3*(q[1]-cur[1])),(e[0]+2/3*(q[0]-e[0]),e[1]+2/3*(q[1]-e[1])),e)); last=q
            cur=p[-1]
    return out
def flat(f):
    """-> контуры (1/1000 em, y вниз, базовая линия y=0), ширина, x-координаты элементов верхнего уровня"""
    r=etree.parse(f,etree.XMLParser(huge_tree=True)).getroot(); vb=[float(x) for x in r.get('viewBox').split()]
    paths=[];tops=[]
    def go(e,m,top):
        if not isinstance(e.tag,str): return
        t=e.tag.replace(SVG,'')
        if t=='defs' or t=='title': return
        m=mul(m,tr(e.get('transform')))
        if e.get('data-mml-node')=='mstyle' and top is None:
            for c in e: 
                k=mul(m,tr(c.get('transform'))); tops.append(k[4]); go(c,m,True)
            return
        if t=='path':
            P=[tuple([s[0]]+[(m[0]*x+m[2]*y+m[4],m[1]*x+m[3]*y+m[5]) for x,y in s[1:]]) for s in path(e.get('d'))]
            if P: paths.append(P)
        elif t=='rect':
            x,y,w,h=[float(e.get(k) or 0) for k in('x','y','width','height')]
            q=[(m[0]*a+m[2]*b+m[4],m[1]*a+m[3]*b+m[5]) for a,b in((x,y),(x+w,y),(x+w,y+h),(x,y+h))]
            paths.append([('M',q[0]),('L',q[1]),('L',q[2]),('L',q[3]),('Z',)])
        elif t=='svg' and e is not r:
            # вложенный svg = растянутый знак: x,y,width,height,viewBox + обрезка
            X,Y,Wd,H=[float(e.get(k) or 0) for k in('x','y','width','height')]; b=[float(z) for z in e.get('viewBox').split()]
            sx,sy=Wd/b[2],H/b[3]
            m2=mul(m,(sx,0,0,sy,X-b[0]*sx,Y-b[1]*sy))
            clip=[mul(m2,(1,0,0,1,b[0],b[1]))[4:],mul(m2,(1,0,0,1,b[0]+b[2],b[1]+b[3]))[4:]]
            n0=len(paths)
            for c in e: go(c,m2,top)
            xs=sorted((clip[0][0],clip[1][0]));ys=sorted((clip[0][1],clip[1][1]))
            for i in range(n0,len(paths)):
                paths[i]=[tuple([s[0]]+[(min(max(x,xs[0]),xs[1]),min(max(y,ys[0]),ys[1])) for x,y in s[1:]]) for s in paths[i]]
            return
        elif t=='text': raise ValueError('text in svg '+f)
        for c in e: go(c,m,top)
    go(r,(1,0,0,1,0,0),None)
    return paths,vb[2],tops
def bbox(P):
    q=[p for g in P for s in g for p in s[1:]]
    return min(p[0] for p in q),min(p[1] for p in q),max(p[0] for p in q),max(p[1] for p in q)
def emf(P,w,h,desc):
    """P в pt, начало сверху слева"""
    U=200; R=[];rec=lambda t,b:R.append(struct.pack('<II',t,8+len(b))+b)
    I=lambda *v:struct.pack('<%di'%len(v),*v); pt=lambda p:(round(p[0]*U),round(p[1]*U))
    DPI=1200; pw,ph=round(w*DPI/72),round(h*DPI/72)
    rec(17,I(8)); rec(9,I(round(w*U),round(h*U))); rec(10,I(0,0)); rec(11,I(pw,ph)); rec(12,I(0,0))
    rec(18,I(1)); rec(19,I(2))
    rec(39,struct.pack('<IIII',1,0,0x000000,0)); rec(37,struct.pack('<I',1)); rec(37,struct.pack('<I',0x80000008))
    rec(59,b'')
    for g in P:
        for s in g:
            if s[0]=='M': rec(27,I(*pt(s[1])))
            elif s[0]=='L': rec(54,I(*pt(s[1])))
            elif s[0]=='C':
                v=[c for p in s[1:] for c in pt(p)]; rec(5,I(0,0,pw,ph)+struct.pack('<I',3)+I(*v))
            else: rec(61,b'')
    rec(60,b''); rec(62,I(0,0,pw,ph))
    rec(37,struct.pack('<I',0x80000000)); rec(40,struct.pack('<I',1)); rec(14,struct.pack('<III',0,0x10,20))
    body=b''.join(R); d=('МОРКНИГА\0'+desc+'\0\0').encode('utf-16le') if False else b''
    head=I(0,0,pw-1,ph-1)+I(0,0,round(w*2540/72),round(h*2540/72))+struct.pack('<IIIIHHIII',0x464D4520,0x10000,100+8-8+len(body)+0,len(R)+1,2,0,0,0,0)+I(12000,12000)+I(254,254)+struct.pack('<III',0,0,0)
    head=struct.pack('<II',1,8+len(head))+head
    # nBytes
    tot=len(head)+len(body); head=head[:48]+struct.pack('<I',tot)+head[52:]
    return head+body
def pdf(P,w,h):
    f=lambda p:'%.3f %.3f'%(p[0],h-p[1]); c=['0 g']
    for g in P:
        for s in g: c.append(f(s[1])+' m' if s[0]=='M' else f(s[1])+' l' if s[0]=='L' else ' '.join(map(f,s[1:]))+' c' if s[0]=='C' else 'h')
    c.append('f'); st=zlib.compress('\n'.join(c).encode())
    o=[b'<</Type/Catalog/Pages 2 0 R>>',b'<</Type/Pages/Kids[3 0 R]/Count 1>>',b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.3f %.3f]/Contents 4 0 R/Resources<<>>>>'%(w,h),b'<</Length %d/Filter/FlateDecode>>stream\n'%len(st)+st+b'\nendstream']
    b=b'%PDF-1.4\n';x=[]
    for i,q in enumerate(o,1): x.append(len(b)); b+=b'%d 0 obj'%i+q+b'\nendobj\n'
    s=len(b); b+=b'xref\n0 5\n0000000000 65535 f \n'+b''.join(b'%010d 00000 n \n'%q for q in x)+b'trailer<</Size 5/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF'%s
    return b
import math
def make(i,m,cuts=()):
    """-> список частей: (имя, w, h, depth)"""
    P,W0,tops=flat(f'/home/claude/w2/svg/f{i:03d}.svg'); fs=size(m); k=fs/1000; res=[]
    if not P: return None
    xs=[0]+[tops[c] for c in cuts]+[W0]
    for n in range(len(xs)-1):
        a,b=xs[n],xs[n+1]
        q=[g for g in P if (n==0 or bbox([g])[0]>=a-30) and (n==len(xs)-2 or bbox([g])[0]<b-30)]
        x0,y0,x1,y1=bbox(q); a=min(a,x0); b=max(b,x1)
        dep=math.ceil(max(y1*k,0)*2+.2)/2; top=min(y0*k,0)-.25
        w=(b-a)*k; h=dep-top
        G=[[tuple([s[0]]+[((x-a)*k,y*k-top) for x,y in s[1:]]) for s in g] for g in q]
        name=f'formula_{i:03d}'+('' if len(xs)==2 else 'абвгдежз'[n])
        nm=name.translate(str.maketrans('абвгдежз','abcdefgh'))
        open(f'/home/claude/w2/emf/{nm}.emf','wb').write(emf(G,w,h,'')); open(f'/home/claude/w2/pdf/{nm}.pdf','wb').write(pdf(G,w,h))
        res.append((nm,w,h,dep))
    assert sum(1 for _ in P)>=1
    return res

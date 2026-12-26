"""Отрисовка фигур Word (VML) в контуры."""
from vec import *
import math
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
V='{urn:schemas-microsoft-com:vml}'
FD='/usr/share/fonts/truetype/liberation/LiberationSerif-'
FONT={k:TTFont(FD+f+'.ttf') for k,f in {(0,0):'Regular',(0,1):'Italic',(1,0):'Bold',(1,1):'BoldItalic'}.items()}
CM={k:f.getBestCmap() for k,f in FONT.items()}
def sty(e): return dict((a.strip(),b.strip()) for a,b in (x.split(':',1) for x in (e.get('style') or '').split(';') if ':' in x))
def num(s,unit=1/1):
    m=re.match(r'^(-?[\d.]+)(pt|in|mm|cm|px)?$',s.strip()); v=float(m.group(1)); return v*{'pt':1,'in':72,'mm':72/25.4,'cm':720/25.4,'px':.75,None:unit}[m.group(2)]
STY={q.get(W+'styleId'):q for q in etree.parse('/home/claude/w2/x/word/styles.xml').getroot().iter(W+'style')}
def eff(p):
    """pPr абзаца с учётом стиля"""
    pr=p.find(W+'pPr'); out=copy.deepcopy(pr) if pr is not None else etree.Element(W+'pPr'); q=out.find(W+'pStyle'); k=q.get(W+'val') if q is not None else None
    while k:
        z=STY[k]; sp=z.find(W+'pPr')
        for e in (sp if sp is not None else []):
            o=out.find(e.tag)
            if o is None: out.append(copy.deepcopy(e))
            else:
                for a,v in e.attrib.items():
                    if a not in o.attrib: o.set(a,v)
        b=z.find(W+'basedOn'); k=b.get(W+'val') if b is not None else None
    return out
def app(m,p): return (m[0]*p[0]+m[2]*p[1]+m[4],m[1]*p[0]+m[3]*p[1]+m[5])
def ang(s): return float(s[:-2])/65536 if s.endswith('fd') else float(s)
def boxm(x,y,w,h,st):
    """матрица поворота/отражения вокруг центра"""
    cx,cy=x+w/2,y+h/2; m=(1,0,0,1,cx,cy)
    r=math.radians(ang(st['rotation'])) if 'rotation' in st else 0
    f=st.get('flip',''); m=mul(m,(-1 if 'x' in f else 1,0,0,-1 if 'y' in f else 1,0,0))   # в VML: сначала поворот, затем отражение
    m=mul(m,(math.cos(r),math.sin(r),-math.sin(r),math.cos(r),0,0))
    return mul(m,(1,0,0,1,-cx,-cy))
def guides(stp,adj):
    G=[]
    def val(t):
        if t.startswith('#'): return adj[int(t[1:])] if int(t[1:])<len(adj) else 0
        if t.startswith('@'): return G[int(t[1:])]
        return {'width':21600,'height':21600}.get(t) if t in('width','height') else float(t)
    for f in stp.iterfind(V+'formulas/'+V+'f'):
        q=f.get('eqn').split(); a=[val(t) for t in q[1:]]+[0,0,0]; o=q[0]; A=lambda x:math.radians(x/65536)
        r={'val':lambda:a[0],'sum':lambda:a[0]+a[1]-a[2],'prod':lambda:a[0]*a[1]/(a[2] or 1),'mid':lambda:(a[0]+a[1])/2,'abs':lambda:abs(a[0]),'min':lambda:min(a[0],a[1]),'max':lambda:max(a[0],a[1]),
           'if':lambda:a[1] if a[0]>0 else a[2],'sin':lambda:a[0]*math.sin(A(a[1])),'cos':lambda:a[0]*math.cos(A(a[1])),'tan':lambda:a[0]*math.tan(A(a[1])),'mod':lambda:math.sqrt(a[0]**2+a[1]**2+a[2]**2),'sqrt':lambda:math.sqrt(a[0]),
           'ellipse':lambda:a[2]*math.sqrt(max(0,1-(a[0]/a[1])**2)),'cosatan2':lambda:a[0]*math.cos(math.atan2(a[2],a[1])),'sinatan2':lambda:a[0]*math.sin(math.atan2(a[2],a[1])),'atan2':lambda:math.degrees(math.atan2(a[1],a[0]))*65536,'sumangle':lambda:a[0]+a[1]*65536-a[2]*65536}[o]()
        G.append(r)
    return G
def arc(cx,cy,rx,ry,a0,sw):
    n=max(1,math.ceil(abs(sw)/(math.pi/2)-1e-9)); d=sw/n; k=4/3*math.tan(d/4); o=[]
    for i in range(n):
        a,b=a0+i*d,a0+(i+1)*d; P=lambda t:(cx+rx*math.cos(t),cy+ry*math.sin(t))
        p0,p3=P(a),P(b); o.append(('C',(p0[0]-k*rx*math.sin(a),p0[1]+k*ry*math.cos(a)),(p3[0]+k*rx*math.sin(b),p3[1]-k*ry*math.cos(b)),p3))
    return o
def vpath(s,G):
    """-> [(segs,fill,stroke)]"""
    toks=re.findall(r'(nf|ns|nb|ae|al|at|ar|wa|wr|qx|qy|[mlcxetrvn])((?:[-\d@,. ]|(?<=\d)\s)*)',s.replace(' ',',')); subs=[];cur=(0,0);seg=[];F=S=True;st=(0,0)
    def args(a):
        a=a.strip(); 
        if a=='' : return []
        a=re.sub(r'(?<=[\d])-',',-',a); a=re.sub(r'(?<=[\d])@',',@',a)
        return [0 if t=='' else (G[int(t[1:])] if t[0]=='@' else float(t)) for t in a.split(',')]
    def flush():
        nonlocal seg,F,S
        if any(q[0]!='M' for q in seg): subs.append((seg,F,S))
        seg=[];F=S=True
    for c,a in toks:
        v=args(a); 
        def pad(n):
            while len(v)%n or not v: v.append(0)
        if c=='m': pad(2); seg.append(('M',(v[0],v[1])));cur=st=(v[0],v[1])
        elif c=='l' or c=='r':
            pad(2)
            for i in range(0,len(v),2): cur=(v[i],v[i+1]) if c=='l' else (cur[0]+v[i],cur[1]+v[i+1]); seg.append(('L',cur))
        elif c in 'cv' and len(c)==1:
            pad(6)
            for i in range(0,len(v),6):
                o=(0,0) if c=='c' else cur; q=[(o[0]+v[i+j],o[1]+v[i+j+1]) for j in(0,2,4)]; seg.append(('C',*q));cur=q[2]
        elif c=='x': seg.append(('Z',));cur=st
        elif c=='e': flush()
        elif c=='nf': F=False
        elif c=='ns': S=False
        elif c in('qx','qy'):
            pad(2);hor=c=='qx'
            for i in range(0,len(v),2):
                p=(v[i],v[i+1]);k=.5523
                c1=(cur[0]+k*(p[0]-cur[0]),cur[1]) if hor else (cur[0],cur[1]+k*(p[1]-cur[1]))
                c2=(p[0],p[1]-k*(p[1]-cur[1])) if hor else (p[0]-k*(p[0]-cur[0]),p[1])
                seg.append(('C',c1,c2,p));cur=p;hor=not hor
        elif c in('at','ar','wa','wr'):
            pad(8)
            for i in range(0,len(v),8):
                l,t,r,b,x0,y0,x1,y1=v[i:i+8]; cx,cy,rx,ry=(l+r)/2,(t+b)/2,(r-l)/2,(b-t)/2
                a0=math.atan2((y0-cy)/ry,(x0-cx)/rx);a1=math.atan2((y1-cy)/ry,(x1-cx)/rx)
                sw=(a1-a0)%(2*math.pi) if c[0]=='w' else -((a0-a1)%(2*math.pi))
                if abs(sw)<1e-9: sw=2*math.pi
                p=(cx+rx*math.cos(a0),cy+ry*math.sin(a0)); seg.append(('M' if c in('ar','wr') or not seg else 'L',p)); seg+=arc(cx,cy,rx,ry,a0,sw); cur=seg[-1][-1]
        elif c in('al','ae'):
            pad(6)
            for i in range(0,len(v),6):
                cx,cy,rx,ry,a0,sw=v[i:i+6]; a0=-math.radians(a0/65536);sw=-math.radians(sw/65536)
                p=(cx+rx*math.cos(a0),cy+ry*math.sin(a0)); seg.append(('M' if c=='al' and not seg else 'L',p)); seg+=arc(cx,cy,rx,ry,a0,sw); cur=seg[-1][-1]
    flush(); return subs
def glyph(val,T):
    d=[];c0=None
    for op,a in val:
        if op=='moveTo': d.append(('M',T(a[0])));c0=a[0]
        elif op=='lineTo': d.append(('L',T(a[0])));c0=a[0]
        elif op=='qCurveTo':
            a=list(a)
            for q in range(len(a)-1):
                c1=a[q]; e=a[q+1] if q==len(a)-2 else ((a[q][0]+a[q+1][0])/2,(a[q][1]+a[q+1][1])/2)
                d.append(('C',T((c0[0]+2/3*(c1[0]-c0[0]),c0[1]+2/3*(c1[1]-c0[1]))),T((e[0]+2/3*(c1[0]-e[0]),e[1]+2/3*(c1[1]-e[1]))),T(e)));c0=e
        else: d.append(('Z',))
    return d
class R:
    def __init__(s,types): s.o=[]; s.types=types; s.text=[]; s.tweak={}
    def fill(s,p,c): s.o.append(('F',p,c))
    def stroke(s,p,w,c,dash=None): s.o.append(('S',p,w,c,dash))
    def group(s,e,m,top=False):
        st=sty(e); ox,oy=[float(x) for x in e.get('coordorigin','0,0').split(',')]; cw,ch=[float(x) for x in e.get('coordsize').split(',')]
        if top: x=y=0; w,h=num(st['width']),num(st['height'])
        else: x,y,w,h=[num(st.get(k,'0')) for k in('left','top','width','height')]
        m=mul(m,boxm(x,y,w,h,st) if not top else (1,0,0,1,0,0)); m=mul(m,(w/cw,0,0,h/ch,x-ox*w/cw,y-oy*h/ch))
        for c in e:
            if c.tag==V+'group': s.group(c,m)
            elif c.tag in(V+'shape',V+'rect',V+'oval',V+'line'): s.shape(c,m)
    def shape(s,e,m):
        st=sty(e); k=e.tag.replace(V,''); skel=e.find(V+'stroke'); g=lambda a,d=None:(skel.get(a) if skel is not None else None) or d
        im=e.find(V+'imagedata')
        if im is not None:
            c=app(m,(num(st['left']),num(st['top']))); d=app(m,(num(st['left'])+num(st['width']),num(st['top'])+num(st['height']))); s.image(im,c[0],c[1],d[0]-c[0],d[1]-c[1]); return
        if (e.get('strokecolor') or '')=='white': e=copy.deepcopy(e); e.set('stroked','f'); e.set('filled','f')
        w=num(e.get('strokeweight') or g('weight','.75pt'))
        col=lambda c:None if c is None else 255 if re.match(r'white|#fff',c) else 0
        SC=col(e.get('strokecolor') or 'black'); stroked=e.get('stroked','t')[0] not in 'f0'; filled=e.get('filled','t')[0] not in 'f0'; FC=col(e.get('fillcolor') or 'white')
        ty=(e.get('type') or '').lstrip('#'); T=s.types.get(ty)
        if k=='line':
            a,b=[tuple(num(q) for q in e.get(n).split(',')) for n in('from','to')]
            x,y=min(a[0],b[0]),min(a[1],b[1]); mm=mul(m,boxm(x,y,abs(a[0]-b[0]),abs(a[1]-b[1]),st)); subs=[([('M',app(mm,a)),('L',app(mm,b))],False,True)]
            if a==b: return
        else:
            x,y,W0,H0=[num(st.get(q,'0')) for q in('left','top','width','height')]; mb=mul(m,boxm(x,y,W0,H0,st))
            if k=='rect': raw=[([('M',(0,0)),('L',(1,0)),('L',(1,1)),('L',(0,1)),('Z',)],True,True)]; cs=(1,1)
            elif k=='oval': raw=[([('M',(2,1))]+arc(1,1,1,1,0,2*math.pi)+[('Z',)],True,True)]; cs=(2,2)
            else:
                cs=[float(q) for q in (e.get('coordsize') or (T.get('coordsize') if T is not None else '1000,1000')).split(',')]
                pth=e.get('path') or T.get('path'); aj=(T.get('adj') if T is not None else '') or ''; aj=aj.split(',') if aj else []
                for i,q in enumerate((e.get('adj') or '').split(',')):
                    if i>=len(aj): aj.append('0')
                    if q: aj[i]=q
                G=guides(T,[float(q or 0) for q in aj]) if T is not None else []
                raw=vpath(pth,G)
                if ty in('_x0000_t32','_x0000_t34','_x0000_t19'): filled=False
            mk=mul(mb,(W0/cs[0],0,0,H0/cs[1],x,y))
            subs=[([tuple([q[0]]+[app(mk,p) for p in q[1:]]) for q in seg],f,sr) for seg,f,sr in raw]
        if filled and not (FC==255 and k=='line'):
            for seg,f,_ in subs:
                if f: s.fill([seg],FC)
        if stroked:
            for seg,_,sr in subs:
                if not sr: continue
                seg=list(seg); heads=[]
                if seg[-1][0]!='Z' and len(seg)>1:
                    for end,nm in((0,'startarrow'),(1,'endarrow')):
                        t=g(nm,'none')
                        if t=='none': continue
                        f={'narrow':2,'short':2,'medium':3,'wide':5,'long':5}; b=max(w,2.1)
                        aw=f[g(nm+'width','medium')]*b; al=f[g(nm+'length','medium')]*b
                        i=0 if end==0 else -1; P0=seg[i][-1]
                        j=1 if end==0 else -2; Q=next((q for q in ([z[1] for z in seg[1:]] if end==0 else [z[-1] for z in seg[-2::-1]]) if math.dist(q,P0)>.5),None)
                        if Q is None: continue
                        d=math.dist(Q,P0); u=((P0[0]-Q[0])/d,(P0[1]-Q[1])/d); n=(-u[1],u[0]); pt=lambda a,c:(P0[0]-u[0]*a+n[0]*c,P0[1]-u[1]*a+n[1]*c)
                        if t=='oval': 
                            c=[('M',(1,0))]+arc(0,0,1,1,0,2*math.pi)+[('Z',)]; heads.append([tuple([z[0]]+[pt(-p[0]*al/2,p[1]*aw/2) for p in z[1:]]) for z in c])
                        else:
                            notch=al*.7 if t=='classic' else al
                            h=[('M',pt(0,0)),('L',pt(al,aw/2))]+([('L',pt(notch,0))] if t=='classic' else [])+[('L',pt(al,-aw/2)),('Z',)]; heads.append(h)
                            if d>notch: seg[i]=(seg[i][0],*seg[i][1:-1],pt(notch*.9,0))
                dash={'dash':(4,3),'1 1':(1,1),'solid':None}.get(g('dashstyle','solid'),(4,3))
                if g('linestyle')=='thinThin':      # двойная линия: чёрная с белой серединой
                    s.stroke([seg],w,SC); s.stroke([seg],w/3,255)
                else: s.stroke([seg],w,SC,dash)
                for h in heads: s.fill([h],SC)
        tb=e.find(V+'textbox')
        if tb is not None and k!='line':
            c=app(mb,(x,y)); d=app(mb,(x+W0,y+H0)); s.tbox(tb,min(c[0],d[0]),min(c[1],d[1]),abs(c[0]-d[0]),abs(c[1]-d[1]),sty(e))
    def image(s,im,x,y,w,h):
        """WMF/EMF -> контуры (через SVG LibreOffice)"""
        rid=im.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id'); rel=open('/home/claude/w2/x/word/_rels/document.xml.rels',encoding='utf8').read()
        f=next(re.search('Target="([^"]+)"',z).group(1) for z in re.findall('<Relationship [^>]*>',rel) if f'Id="{rid}"' in z); base=os.path.basename(f); d=open('/home/claude/w2/x/word/'+f,'rb').read()
        r=etree.parse('/home/claude/w2/sch/'+base.rsplit('.',1)[0]+'.svg').getroot(); SV='{http://www.w3.org/2000/svg}'
        els=[e for e in r.iter(SV+'path',SV+'text') if not any(a.tag==SV+'defs' for a in e.iterancestors())]
        # рамка картинки = невидимый BoundingBox всего метафайла
        bb=[e for e in r.iter(SV+'rect') if e.get('class')=='BoundingBox'][-1]; X,Y,Wd,H=[float(bb.get(a)) for a in('x','y','width','height')]
        k=(w/Wd,h/H); T=lambda p:(x+(p[0]-X)*k[0],y+(p[1]-Y)*k[1])
        for e in els:
            assert not any(a.get('transform') for a in e.iterancestors())
            if e.tag==SV+'path':
                g=[tuple([q[0]]+[T(p) for p in q[1:]]) for q in path(e.get('d'))]; f_,st_=e.get('fill'),e.get('stroke')
                if f_ and f_!='none': s.fill([g],255 if '255,255,255' in f_ else 0)
                if st_ and st_!='none': s.stroke([g],float(e.get('stroke-width') or 0)*min(abs(k[0]),abs(k[1])),0)
            else:
                for tp in e.iter(SV+'tspan'):
                    if tp.get('class')!='TextPosition': continue
                    c=tp[0]
                    if base.startswith(('image6','image7')) and c.text in('r','0'): s.nowhite=True; continue      # у автора «r0» закрыто надписью R_L
                    z=float(c.get('font-size')[:-2])*k[1]; px,py=T((float(tp.get('x')),float(tp.get('y')))); F=TTFont('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf')
                    for ch in c.text or '':
                        g=F.getBestCmap().get(ord(ch)); 
                        if ch.strip():
                            pen=DecomposingRecordingPen(F.getGlyphSet()); F.getGlyphSet()[g].draw(pen); s.fill([glyph(pen.value,lambda q:(px+q[0]*z/2048,py-q[1]*z/2048))],0)
                        px+=F['hmtx'][g][0]/2048*z
    # ---- текст
    def tbox(s,tb,x,y,w,h,st):
        ins=(tb.get('inset') or ',,,').split(','); ins=[num(q) if q else d for q,d in zip(ins+['']*4,(7.2,3.6,7.2,3.6))]
        ps=tb.findall(W+'txbxContent/'+W+'p'); cap=next((i for i,p in enumerate(ps) if re.match(r'\s*Рис',''.join(q.text or '' for q in p.iter(W+'t')))),None)
        yy=y+ins[1]
        for i,p in enumerate(ps):
            if i==cap: s.text.append((x,yy,w,ps[i:],ins)); break
            for q in p.iter(V+'shape'):
                if q.find(V+'imagedata') is not None:      # вложенная в абзац векторная картинка
                    z=sty(q); f=p.find(W+'pPr/'+W+'ind'); f=float(f.get(W+'firstLine') or 0)/20 if f is not None else 0
                    yy+=.15*num(z['height']); s.image(q.find(V+'imagedata'),x+ins[0]+f,yy,num(z['width']),num(z['height'])); yy+=num(z['height'])-9
            yy=s.para(p,x+ins[0],yy,w-ins[0]-ins[2],y+h)
    def para(s,p,x,y,w,bot=1e9):
        pr=eff(p); gv=lambda pth,a,d:(lambda e:float(e.get(W+a)) if e is not None and e.get(W+a) else d)(pr.find(pth) if pr is not None else None)
        bef,aft=gv(W+'spacing','before',0)/20,gv(W+'spacing','after',200)/20; line=gv(W+'spacing','line',276)
        rule=pr.find(W+'spacing').get(W+'lineRule','auto') if pr is not None and pr.find(W+'spacing') is not None else 'auto'
        L,Rr=gv(W+'ind','left',0)/20,gv(W+'ind','right',0)/20; fi=gv(W+'ind','firstLine',0)/20-gv(W+'ind','hanging',0)/20
        jc=pr.find(W+'jc').get(W+'val') if pr is not None and pr.find(W+'jc') is not None else 'left'
        def props(rp):
            on=lambda t:rp is not None and rp.find(W+t) is not None and rp.find(W+t).get(W+'val','1') not in('0','false')
            q=lambda t:rp.find(W+t).get(W+'val') if rp is not None and rp.find(W+t) is not None else None
            return dict(sz=float(q('sz') or 22)/2,k=(int(on('b')),int(on('i'))),va=q('vertAlign'),pos=float(q('position') or 0)/2,sp=float(q('spacing') or 0)/20)
        ch=[]
        for r in p.iter(W+'r'):
            pp=props(r.find(W+'rPr'))
            for t in r:
                for c in ((t.text or '') if t.tag==W+'t' else '\t' if t.tag==W+'tab' else '\n' if t.tag==W+'br' else ''): ch.append((c,pp))
        mark=props(pr.find(W+'rPr') if pr is not None else None)
        def adv(c,pp):
            if c=='\t': return 35.4
            z=pp['sz']*(.63 if pp['va'] else 1); f=FONT[pp['k']]; g=CM[pp['k']].get(ord(c),CM[pp['k']].get(ord('Σ')) if c=='Ʃ' else '.notdef'); return f['hmtx'][g][0]/2048*z+pp['sp']
        lines=[];cur=[];wd=0;i=0
        while i<len(ch):          # слово + хвостовые пробелы
            j=i
            while j<len(ch) and ch[j][0] not in ' \n': j+=1
            ww=sum(adv(*c) for c in ch[i:j]); av=w-L-Rr-(fi if not lines else 0)
            if cur and wd+ww>av+.01 and j>i: lines.append(cur);cur=[];wd=0
            while j<len(ch) and ch[j][0]==' ': j+=1
            cur+=ch[i:j]; wd+=sum(adv(*c) for c in ch[i:j])
            if j<len(ch) and ch[j][0]=='\n': lines.append(cur);cur=[];wd=0;j+=1
            i=j
        lines.append(cur); y+=bef
        for n,l in enumerate(lines):
            z=max([c[1]['sz'] for c in l] or [mark['sz']]); nat=1.149*z; lh=nat*line/240 if rule=='auto' else line/20 if rule=='exact' else max(nat,line/20)
            base=y+(lh-nat)+.891*z if rule=='auto' else y+lh*.8
            vis=list(l)
            while vis and vis[-1][0]==' ': vis.pop()
            tw=sum(adv(*c) for c in vis); f0=fi if n==0 else 0; X=x+L+f0; av=w-L-Rr-f0
            if jc=='center': X+=(av-tw)/2
            elif jc in('right','end'): X+=av-tw
            X+=s.tweak.get(''.join(c[0] for c in vis).strip(),0)
            for c,pp in vis:
                z=pp['sz']*(.63 if pp['va'] else 1); dy=(-.14 if pp['va']=='subscript' else .35 if pp['va']=='superscript' else 0)*pp['sz']+pp['pos']
                if c.strip() and base<=bot+1:      # Word обрезает строки ниже рамки
                    f=FONT[pp['k']]; g=CM[pp['k']].get(ord('Σ' if c=='Ʃ' else c)); assert g,c
                    pen=DecomposingRecordingPen(f.getGlyphSet()); f.getGlyphSet()[g].draw(pen); d=glyph(pen.value,lambda q:(X+q[0]*z/2048,base-dy-q[1]*z/2048))
                    s.fill([d],0)
                X+=adv(c,pp)
            y+=lh
        return y+aft
# ---- вывод
def pts(o): return [p for g in o[1] for q in g for p in q[1:]]
def dashes(o):
    """пунктир -> отдельные штрихи"""
    if o[0]!='S' or not o[4]: return [o]
    on,off=[k*max(o[2],.75) for k in o[4]]; res=[]
    for g in o[1]:
        P=[];c=None
        for q in g:
            if q[0]=='M': P=[q[1]];c=q[1]
            elif q[0]=='L': P.append(q[1]);c=q[1]
            elif q[0]=='C':
                for i in range(1,25): t=i/24;u=1-t; P.append(tuple(u**3*c[k]+3*u*u*t*q[1][k]+3*u*t*t*q[2][k]+t**3*q[3][k] for k in(0,1)))
                c=q[3]
        pos=0;d=[('M',P[0])];up=True;rem=on
        for a,b in zip(P,P[1:]):
            L=math.dist(a,b);s=0
            while L-s>rem: 
                s+=rem;p=(a[0]+(b[0]-a[0])*s/L,a[1]+(b[1]-a[1])*s/L)
                if up: d.append(('L',p));res.append(d);d=[]
                else: d=[('M',p)]
                up=not up;rem=on if up else off
            rem-=L-s
            if up and L>0: d.append(('L',b))
        if up and len(d)>1: res.append(d)
    return [('S',res,o[2],o[3],None)]
def shift(O,dx,dy): return [(o[0],[[tuple([q[0]]+[(p[0]+dx,p[1]+dy) for p in q[1:]]) for q in g] for g in o[1]],*o[2:]) for o in O]
def pdf2(O,w,h):
    f=lambda p:'%.3f %.3f'%(p[0],h-p[1]); c=[]
    for o in O:
        c.append(f'{o[2]/255 if o[0]=="F" else o[3]/255:g} '+('g' if o[0]=='F' else 'G')); 
        if o[0]=='S': c.append(f'{o[2]:.3f} w 0 J 0 j')
        for g in o[1]:
            for q in g: c.append(f(q[1])+' m' if q[0]=='M' else f(q[1])+' l' if q[0]=='L' else ' '.join(map(f,q[1:]))+' c' if q[0]=='C' else 'h')
        c.append('f' if o[0]=='F' else 'S')
    return c
def write_pdf(O,w,h,fn):
    b=pdf([[('M',(0,0))]],w,h); st=zlib.compress('\n'.join(pdf2(O,w,h)).encode())
    i=b.index(b'4 0 obj'); o=[b'<</Type/Catalog/Pages 2 0 R>>',b'<</Type/Pages/Kids[3 0 R]/Count 1>>',b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.3f %.3f]/Contents 4 0 R/Resources<<>>>>'%(w,h),b'<</Length %d/Filter/FlateDecode>>stream\n'%len(st)+st+b'\nendstream']
    b=b'%PDF-1.4\n';x=[]
    for i,q in enumerate(o,1): x.append(len(b)); b+=b'%d 0 obj'%i+q+b'\nendobj\n'
    n=len(b); b+=b'xref\n0 5\n0000000000 65535 f \n'+b''.join(b'%010d 00000 n \n'%q for q in x)+b'trailer<</Size 5/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF'%n; open(fn,'wb').write(b)
def write_emf(O,w,h,fn):
    U=200;Rr=[];rec=lambda t,b:Rr.append(struct.pack('<II',t,8+len(b))+b);I=lambda *v:struct.pack('<%di'%len(v),*v);pt=lambda p:(round(p[0]*U),round(p[1]*U))
    pw,ph=round(w*1200/72),round(h*1200/72)
    rec(17,I(8));rec(9,I(round(w*U),round(h*U)));rec(10,I(0,0));rec(11,I(pw,ph));rec(12,I(0,0));rec(18,I(1));rec(19,I(2)); J=lambda i:rec(37,struct.pack('<I',i))
    for o in O:
        F=o[0]=='F';c=(o[2] if F else o[3])*0x010101
        if F: rec(39,struct.pack('<IIII',1,0,c,0));J(1);J(0x80000008)
        else: rec(95,struct.pack('<IIIII',1,52,0,52,0)+struct.pack('<IIIIII',0x10000|0x200|0x2000,max(1,round(o[2]*U)),0,c,0,0));J(1);J(0x80000005)
        rec(59,b'')
        for g in o[1]:
            for q in g:
                if q[0]=='M': rec(27,I(*pt(q[1])))
                elif q[0]=='L': rec(54,I(*pt(q[1])))
                elif q[0]=='C': rec(5,I(0,0,pw,ph)+struct.pack('<I',3)+I(*[c for p in q[1:] for c in pt(p)]))
                else: rec(61,b'')
        rec(60,b'');rec(62 if F else 64,I(0,0,pw,ph)); J(0x80000000 if F else 0x80000007); rec(40,struct.pack('<I',1))
    rec(14,struct.pack('<III',0,0x10,20)); body=b''.join(Rr)
    head=I(0,0,pw-1,ph-1)+I(0,0,round(w*2540/72),round(h*2540/72))+struct.pack('<IIIIHHIII',0x464D4520,0x10000,0,len(Rr)+1,2,0,0,0,0)+I(12000,12000)+I(254,254)+struct.pack('<III',0,0,0)
    head=struct.pack('<II',1,8+len(head))+head; head=head[:48]+struct.pack('<I',len(head)+len(body))+head[52:]; open(fn,'wb').write(head+body)
def scheme(pict,types,tweak={}):
    """-> (O,w,h,x0,captions[(x,y,w,paras)], группа)"""
    r=R(types); r.tweak=tweak; g=pict.find(V+'group'); r.group(g,(1,0,0,1,0,0),True); st=sty(g); gw,gh=num(st['width']),num(st['height'])
    if getattr(r,'nowhite',False): r.o=[o for o in r.o if not(o[0]=='F' and o[2]==255)]
    O=[q for o in r.o for q in dashes(o)]; vis=[]
    for o in O:
        if (o[2] if o[0]=='F' else o[3])==0: d=0 if o[0]=='F' else o[2]/2; vis+=[(p[0]+a,p[1]+b) for p in pts(o) for a,b in((-d,-d),(d,d))]
    bb=(min(p[0] for p in vis),min(p[1] for p in vis),max(p[0] for p in vis),max(p[1] for p in vis))
    x0=min(0,bb[0]-.5);y0=min(0,bb[1]-.5);x1=bb[2]+.5;y1=bb[3]+.5
    # белые подложки надписей обрезаем границами картинки
    W_,H_=x1-x0,y1-y0; O=shift(O,-x0,-y0)
    cl=lambda p:(min(max(p[0],0),W_),min(max(p[1],0),H_))
    O=[(o[0],[[tuple([q[0]]+[cl(p) for p in q[1:]]) for q in g] for g in o[1]],*o[2:]) if (o[0]=='F' and o[2]==255) else o for o in O]
    return O,W_,H_,x0,y0,r.text,g

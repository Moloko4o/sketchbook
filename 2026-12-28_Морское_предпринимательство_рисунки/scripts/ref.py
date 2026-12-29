# точная подгонка: кегль по классу, трекинг и место с долями пикселя
import sys; sys.path.insert(0,'r')
import json,cv2,numpy as np,cairocffi as C
from collections import defaultdict
from scipy.optimize import minimize
from fontTools.ttLib import TTFont
F={s:TTFont(f'/usr/share/fonts/truetype/liberation/LiberationSans-{s}.ttf') for s in('Regular','Bold','Italic')}
def adv(ch,st): f=F[st]; return f['hmtx'][f.getBestCmap()[ord(ch)]][0]/f['head'].unitsPerEm
KR={}
for _s,_f in F.items():
    KR[_s]={}
    if 'kern' in _f:
        for _t in _f['kern'].kernTables: KR[_s].update({k:v/_f['head'].unitsPerEm for k,v in _t.kernTable.items()})
def kern(a,b,st):
    cm=F[st].getBestCmap(); return KR[st].get((cm.get(ord(a)),cm.get(ord(b))),0)
def kl(t,st): return [kern(a,b,st) for a,b in zip(t,t[1:])]+[0]
print({k:len(v) for k,v in KR.items()},file=sys.stderr)
def draw(c,t,st,s,tr,x,y):
    c.select_font_face('Liberation Sans',C.FONT_SLANT_ITALIC if st=='Italic' else C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD if st=='Bold' else C.FONT_WEIGHT_NORMAL); c.set_font_size(s)
    o=C.FontOptions(); o.set_hint_style(C.HINT_STYLE_NONE); o.set_hint_metrics(C.HINT_METRICS_OFF); o.set_antialias(C.ANTIALIAS_GRAY); c.set_font_options(o)
    for ch,k in zip(t,kl(t,st)): c.move_to(x,y); c.show_text(ch); x+=(adv(ch,st)+k)*s+tr
    return x
def width(t,st,s,tr): return sum(adv(c,st)*s+tr for c in t)+s*sum(kl(t,st))
def rast(t,st,s,tr,x,y,box):
    x0,y0,w,h=box; S=C.ImageSurface(C.FORMAT_A8,w,h); c=C.Context(S); draw(c,t,st,s,tr,x-x0,y-y0); S.flush()
    return np.frombuffer(bytes(S.get_data()),np.uint8).reshape(h,S.get_stride())[:,:w].astype(float)
if __name__=='__main__':
    J=json.load(open('r/fit.json')); 
    # верхняя строка рис. 2 – по частям
    out={}
    for n in J:
        im=255-cv2.imread(f'risunki/im{n}.png',0).astype(float); H,W=im.shape; cl=defaultdict(list)
        for r in J[n]: cl[(r[1],round(r[5]))].append(r[5])
        res=[]
        for t,st,g,al,v,s,x,y in J[n]:
            xx=x; 
            def cost(p,full=False):
                S,tr,X,Y=p; w=width(t,st,S,tr); b=(max(0,int(x-14)),max(0,int(y-s-4)),0,0); b=(b[0],b[1],min(W-b[0],int(width(t,st,s,0)+34)),min(H-b[1],int(s*1.5+8)))
                a=rast(t,st,S,tr,X,Y,b); q=im[b[1]:b[1]+b[3],b[0]:b[0]+b[2]]; a0=a-a.mean(); q0=q-q.mean()
                return -(a0*q0).sum()/np.sqrt((a0**2).sum()*(q0**2).sum()+1e-9)
            best=None
            for tr0 in(-.25,0,.25):
              for dx in(-3,0,3):
                r=minimize(cost,[s,tr0,x+dx,y],method='Nelder-Mead',options=dict(initial_simplex=[[s,tr0,x+dx,y],[s+.5,tr0,x+dx,y],[s,tr0+.2,x+dx,y],[s,tr0,x+dx+1.5,y],[s,tr0,x+dx,y+1]],xatol=.01,fatol=1e-4,maxiter=160))
                if best is None or r.fun<best.fun: best=r
            res.append([t,st,g,al,-best.fun,*best.x]); print(n,'%.3f'%-best.fun,'s=%.2f tr=%.2f x=%.1f y=%.1f'%tuple(best.x),st,t[:36],flush=True)
        out[n]=res
    json.dump(out,open('r/ref.json','w'),ensure_ascii=False,indent=0)

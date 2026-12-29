import sys; sys.path.insert(0,'r')
from lab import L
import cv2,numpy as np,cairocffi as C,json
FD=C  # cairo toy face через fontconfig
def rend(t,st,s,dx=0,dy=0,pad=6):
    S=C.ImageSurface(C.FORMAT_A8,8,8); c=C.Context(S)
    def face(c):
        c.select_font_face('Liberation Sans',C.FONT_SLANT_ITALIC if st=='Italic' else C.FONT_SLANT_NORMAL,C.FONT_WEIGHT_BOLD if st=='Bold' else C.FONT_WEIGHT_NORMAL); c.set_font_size(s)
        o=C.FontOptions(); o.set_hint_style(C.HINT_STYLE_NONE); o.set_hint_metrics(C.HINT_METRICS_OFF); o.set_antialias(C.ANTIALIAS_GRAY); c.set_font_options(o)
    face(c); xb,yb,w,h,ax,ay=c.text_extents(t)
    W,H=int(w)+2*pad+2,int(h)+2*pad+2; S=C.ImageSurface(C.FORMAT_A8,W,H); c=C.Context(S); face(c)
    ox,oy=pad-int(np.floor(xb))+dx,pad-int(np.floor(yb))+dy; c.move_to(ox,oy); c.show_text(t); S.flush()
    a=np.frombuffer(bytes(S.get_data()),np.uint8).reshape(H,S.get_stride())[:,:W]; return a,ox,oy,ax
if __name__=='__main__':
    out={}
    for n in L:
        im=cv2.imread(f'risunki/im{n}.png',0); k=im.shape[1]/1700; inv=255-im; res=[]
        for t,x,y,al,st,g in L[n]:
            best=None
            def go(sizes,sub,cen=None):
                global best
            for s in np.arange(15,46,.5):
                a,ox,oy,ax=rend(t,st,s)
                w=ax; x0=x*k-(0 if al=='l' else w/2 if al=='c' else w); X0=int(max(0,x0-ox-14)); Y0=int(max(0,y*k-a.shape[0]/2-14))
                R=inv[Y0:Y0+a.shape[0]+28,X0:X0+a.shape[1]+28]
                R=cv2.copyMakeBorder(R,0,max(0,a.shape[0]+28-R.shape[0]),0,max(0,a.shape[1]+28-R.shape[1]),cv2.BORDER_CONSTANT,value=0)
                m=cv2.matchTemplate(R,a,cv2.TM_CCOEFF_NORMED); _,v,_,p=cv2.minMaxLoc(m)
                if best is None or v>best[0]: best=(v,s,X0+p[0]+ox,Y0+p[1]+oy)
            res.append([t,st,g,al,*map(float,best)])
        out[n]=res
        for r in res: print(n,round(r[4],3),r[5],round(r[6],1),round(r[7],1),r[1],r[0][:40])
    json.dump(out,open('r/fit.json','w'),ensure_ascii=False)

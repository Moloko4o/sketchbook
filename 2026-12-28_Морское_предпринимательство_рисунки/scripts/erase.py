import sys; sys.path.insert(0,'r')
import json,cv2,numpy as np
from collections import defaultdict
from ref import rast,width,adv
J=json.load(open('r/ref.json')); 
CL=[26.2,28.3,31.25,35.3,29.85,27.9,29.25,30.75,31.4]
SZ={'1R':(26.25,28.3),'1I':(26.0,),'2I':(31.3,27.9),'2B':(35.2,),'2R':(29.8,),'3B':(35.3,30.8),'3R':(29.2,28.3),'3I':(29.1,),'4R':(29.3,31.3),'4I':(29.3,)}
out={}
for n in J:
    im=cv2.imread(f'risunki/im{n}.png',0); H,W=im.shape; m=np.zeros((H,W),np.uint8); T=[]
    for i,(t,st,g,al,v,s,tr,x,y) in enumerate(J[n]):
        S=min(SZ[n+st[0]],key=lambda q:abs(q-(s+tr*1.7))); w=width(t,st,s,tr); k=len(t)
        TR=(w-width(t,st,S,0))/k if k>1 else 0
        flat=n in '23' or (n=='1' and y>1440) or (n=='4' and y>1280)
        if flat:
            y0,y1=max(0,int(y-S*.72)),int(y+1); xa,xb=max(0,int(x-14)),min(W,int(x+w+14)); q=im[y0:y1,xa:xb].astype(float); bgc=np.bincount(im[y0:y1,xa:xb].ravel()).argmax()
            c_=np.where((bgc-q).max(0)>(bgc-g)*.45)[0]; lo,hi=xa+c_[0],xa+c_[-1]+1
            X0_,T0_=x,TR
            for _ in range(5):
                bb=(xa-10,max(0,int(y-S)-3),xb-xa+20,int(S*1.5)+6); a_=rast(t,st,S,TR,x,y,bb); k_=np.where(a_[y0-bb[1]:y1-bb[1]].max(0)>115)[0]; l2,h2=bb[0]+k_[0],bb[0]+k_[-1]+1
                if k>1: TR+=((hi-lo)-(h2-l2))/(k-1)
                x+=(lo-l2)
                if (hi-lo)==(h2-l2) and lo==l2: break
            if abs(x-X0_)>7 or abs(TR-T0_)>.35: print('оставлено по корреляции:',n,t,round(x-X0_,1),round(TR-T0_,2)); x,TR=X0_,T0_
        T.append([t,st,g,al,round(S,3),round(TR,3),round(x,2),round(y,2)])
        b=(int(x-8),max(0,int(y-S-3)),int(w+16),int(S*1.4+6)); b=(b[0],b[1],min(W-b[0],b[2]),min(H-b[1],b[3]))
        a=rast(t,st,S,TR,x,y,b); m[b[1]:b[1]+b[3],b[0]:b[0]+b[2]]|=(a>8).astype(np.uint8)*255
    m=cv2.dilate(m,np.ones((5,5),np.uint8))
    e=cv2.inpaint(im,m,4,cv2.INPAINT_TELEA) if n in'14' else im.copy()
    if n in '23':
        # сплошная заливка: ближайший фон вокруг надписи
        for t,st,g,al,S,TR,x,y in T:
            x0,x1,y0,y1=int(x-6),int(x+width(t,st,S,TR)+6),max(0,int(y-S)),int(y+S*.35); r=e[y0:y1,x0:x1]; r[:]=np.bincount(r.ravel()).argmax()
    cv2.imwrite(f'r/bg{n}.png',e); out[n]=T
json.dump(out,open('r/T.json','w'),ensure_ascii=False,indent=0)
for n in T and out:
    print(n,sorted({(q[1],q[4]) for q in out[n]}),max(abs(q[5]) for q in out[n]))

# ---- карты: чистый фон под надписями (море/суша/берег) и маршруты, проведённые заново
import cairocffi as C
from scipy.optimize import minimize
SEG={'1':[((1288,477),(1500,434),8,128,None),((1497,580),(1657,580),8,0,None),((1657,580),(1785,608),8,0,None),((1785,608),(1823,632),8,0,None),((1460,510),(1375,684),5.6,0,(20,9)),
 ((2029,670),(2230,850),4,0,(25,6,4,6)),((2230,850),(2360,853),8,0,None),((2360,853),(2416,881),8,0,None),((2436,891),(2490,816),8,0,None),((2490,816),(2550,709),8,0,None),((2550,709),(2587,626),8,0,None),((2652,588),(2790,538),6,0,(12,7)),((2615,815),(2574,950),4,128,(14,4,4,4,4,4))],
'4':[((466,252),(520,288),7,0,None),((520,288),(582,341),7,0,None),((910,535),(1018,447),4.6,0,(17,8)),((1640,377),(1785,313),4.6,0,(17,8)),((2045,320),(1913,438),7,0,None),((1660,500),(1758,501),7,0,None),((1758,501),(1913,438),7,0,None),((2073,29),(2302,56),4,0,(4,4))]}
def ln(p0,p1,w,dash,ph,box):
    x0,y0,W,H=box; S=C.ImageSurface(C.FORMAT_A8,W,H); c=C.Context(S); c.set_line_width(w)
    if dash: c.set_dash(dash,ph)
    c.move_to(p0[0]-x0,p0[1]-y0); c.line_to(p1[0]-x0,p1[1]-y0); c.stroke(); S.flush()
    return np.frombuffer(bytes(S.get_data()),np.uint8).reshape(H,S.get_stride())[:,:W]/255.
for n in '14':
    im=cv2.imread(f'risunki/im{n}.png',0); H,W=im.shape; m=np.zeros((H,W),np.uint8)
    for t,st,g,al,S,TR,x,y in out[n]:
        b=(int(x-8),max(0,int(y-S-3)),int(width(t,st,S,TR)+16),int(S*1.4+6)); b=(b[0],b[1],min(W-b[0],b[2]),min(H-b[1],b[3]))
        m[b[1]:b[1]+b[3],b[0]:b[0]+b[2]]|=(rast(t,st,S,TR,x,y,b)>8).astype(np.uint8)
    m=(m>0)|((cv2.dilate(m,np.ones((5,5),np.uint8))>0)&(im<112))
    # линии маршрутов: подгонка по видимым участкам
    fits=[]
    for p0,p1,w,g,d in SEG[n]:
        bx=(int(min(p0[0],p1[0])-14),max(0,int(min(p0[1],p1[1])-14))); bx=(*bx,int(abs(p0[0]-p1[0])+28),int(abs(p0[1]-p1[1])+28)); sl=np.s_[bx[1]:bx[1]+bx[3],bx[0]:bx[0]+bx[2]]
        q=im[sl].astype(float); L_=np.hypot(p1[0]-p0[0],p1[1]-p0[1]); u=((p1[0]-p0[0])/L_,(p1[1]-p0[1])/L_)
        Y,X=np.mgrid[bx[1]:bx[1]+q.shape[0],bx[0]:bx[0]+q.shape[1]]; al=(X-p0[0])*u[0]+(Y-p0[1])*u[1]; pr=abs((X-p0[0])*u[1]-(Y-p0[1])*u[0])
        ok=(~m[sl])&(al>14)&(al<L_-14)&(pr<11); tgt=(q<(60 if g==0 else 165)).astype(float); tgt=np.clip((217-q)/(217-g),0,1)
        def cost(z):
            e0,e1,ww=z[:3]; k=z[3] if d else 1; ph=z[4] if d else 0
            if ww<2 or k<.5: return 9
            a=ln((p0[0]-u[1]*e0,p0[1]+u[0]*e0),(p1[0]-u[1]*e1,p1[1]+u[0]*e1),ww,[v*k for v in d] if d else None,ph,(bx[0],bx[1],q.shape[1],q.shape[0]))
            return ((a-tgt)[ok]**2).mean()
        best=None
        if d:
            P=sum(d); G=[(cost([0,0,w,k,ph]),k,ph) for k in np.arange(.7,1.45,.02) for ph in np.arange(0,P*k,1.5)]; G.sort(); st_=[[0,0,w,k,ph] for _,k,ph in G[:4]]
        else: st_=[[0,0,w],[1.5,-1.5,w],[-1.5,1.5,w]]
        for z in st_:
            r=minimize(cost,z,method='Nelder-Mead',options=dict(maxiter=500,initial_simplex=[z]+[[v+(1.2 if j==i and i<3 else .03 if j==i and i==3 else 2 if j==i else 0) for i,v in enumerate(z)] for j in range(len(z))]))
            if best is None or r.fun<best.fun: best=r
        print(n,p0,p1,'%.4f'%best.fun,np.round(best.x,2)); fits.append((p0,p1,u,g,d,best.x))
    # море/суша
    base=im.copy(); dark=(base<205)|((base>222)&(base<250))
    base[dark]=0; kn=(~dark)&(~m); lab=(im>=250).astype(np.float32)
    a=cv2.GaussianBlur(lab*kn,(0,0),2.2); b=cv2.GaussianBlur(kn.astype(np.float32),(0,0),2.2); a2=cv2.GaussianBlur(lab*kn,(0,0),7); b2=cv2.GaussianBlur(kn.astype(np.float32),(0,0),7)
    p=(a+.02*a2)/(b+.02*b2+1e-6); p=cv2.GaussianBlur(p.astype(np.float32),(0,0),1.6); sea=p>.5
    e=im.copy(); e[m]=np.where(sea,255,217)[m]
    ed=cv2.morphologyEx(sea.astype(np.uint8),cv2.MORPH_GRADIENT,np.ones((2,2),np.uint8))>0; ed=cv2.GaussianBlur(ed.astype(np.float32),(0,0),.6)
    co=np.clip(ed*1.1,0,1); f=e.astype(float); 
    # берег только там, где граница внутри маски; у линий маршрутов не рисуется
    rt=np.zeros((H,W))
    # стык соседних отрезков маршрута – в точке пересечения
    ND=[]
    for p0,p1,u,g,d,z in fits: ND.append([np.array([p0[0]-u[1]*z[0],p0[1]+u[0]*z[0]]),np.array([p1[0]-u[1]*z[1],p1[1]+u[0]*z[1]])])
    for i in range(len(fits)-1):
        if fits[i][1]==fits[i+1][0]:
            A,B_=ND[i]; Q,D=ND[i+1]; X_=np.linalg.solve(np.array([B_-A,-(D-Q)]).T,Q-A); c_=A+X_[0]*(B_-A)
            if np.hypot(*(c_-B_))<6: ND[i][1]=c_; ND[i+1][0]=c_
    f=np.where(m,f*(1-co)+128*co,f)
    if n=='1':
        def poly(P,ox,oy,oh,v,lines):
            q=lambda K:np.round((np.array(K)/4.+[ox,oy-oh/4.])*16).astype(np.int32)
            g_=f.astype(np.uint8).copy(); cv2.fillPoly(g_,[q(P)],v,cv2.LINE_AA,4)
            for l_ in lines: cv2.polylines(g_,[q(l_)],False,128,2,cv2.LINE_AA,4)
            f[m]=g_[m]
        N_=[(320,145),(372,165),(395,182),(565,142),(585,172),(612,182)]; S_=[(612,182),(540,207),(470,192),(390,215)]
        g2=f.copy(); f[270+26:270+60,1650+75:1650+185]=np.where(m[270+26:270+60,1650+75:1650+185],217,f[270+26:270+60,1650+75:1650+185])
        poly([(305,145)]+N_+S_+[(300,215)],1650,270,0,255,[N_,S_]); poly([(605,115),(645,88),(710,140),(655,178)],1650,270,0,255,[[(605,115),(645,88),(710,140),(655,178),(605,115)]])
        L1=[(435,165),(449,159),(478,203),(500,252),(515,310)]; L2=[(465,130),(485,130),(502,187),(525,205),(600,262)]
        poly(L1+L2[::-1],2280,790,0,217,[L1,L2])
    for (p0,p1,u,g,d,z),(n0,n1) in zip(fits,ND):
        r=ln(n0-(0 if d else 1.5)*np.array(u),n1+(0 if d else 1.5)*np.array(u),z[2],[v*z[3] for v in d] if d else None,z[4] if d else 0,(0,0,W,H)); f=np.where(m,f*(1-r)+g*r,f)
    for t,st,g,al,S,TR,x,y in out[n]:
        if y>(1440 if n=='1' else 1280): f[int(y-S):int(y+S*.35),int(x-6):int(x+width(t,st,S,TR)+6)]=255
    b8=np.round(f).astype(np.uint8); cv2.imwrite(f'r/bg{n}.png',b8)
    # фон для PDF: убрать мелкие следы старых букв (берег и маршруты – крупные связные области, остаются)
    ring=cv2.dilate(m.astype(np.uint8),np.ones((7,7),np.uint8))>0
    for th in (3,14):
        odd=((np.abs(b8.astype(int)-255)>th)&(np.abs(b8.astype(int)-217)>th)).astype(np.uint8)
        k_,l_,s_,_=cv2.connectedComponentsWithStats(odd,connectivity=8); inr=np.bincount(l_.ravel(),(~ring).ravel(),k_)
        bad=np.zeros(k_,bool)
        for q in range(1,k_):
            if s_[q][4]<45 and inr[q]<=2: bad[q]=True
        z=bad[l_]; seaL=cv2.medianBlur(np.where(odd>0,0,np.where(b8>236,255,217)).astype(np.uint8),9); seaL=np.where(seaL>236,255,217)
        b8=np.where(z,np.where(sea,255,217),b8).astype(np.uint8)
    # тонкие вертикальные следы от стоек букв (в 1 px), в том числе примыкающие к берегу
    v=b8.astype(int); base_=(np.abs(v-255)<=6)|(np.abs(v-217)<=6); thin=ring&~base_&(v>70)&np.roll(base_,1,1)&np.roll(base_,-1,1)
    run=cv2.morphologyEx(thin.astype(np.uint8),cv2.MORPH_OPEN,np.ones((6,1),np.uint8))>0
    b8=np.where(run,np.minimum(np.roll(b8,1,1),np.roll(b8,-1,1)),b8).astype(np.uint8); print('стойки',int(run.sum()))
    cv2.imwrite(f'r/bgp{n}.png',b8); print('след',n,int(z.sum()))

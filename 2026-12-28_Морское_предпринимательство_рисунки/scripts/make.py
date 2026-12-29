import sys; sys.path.insert(0,'r')
import json,cv2,os,subprocess,numpy as np
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from ref import width,kl,rast
D='/usr/share/fonts/truetype/liberation/'
for s in('Regular','Bold','Italic'): pdfmetrics.registerFont(TTFont('LiberationSans-'+s,D+f'LiberationSans-{s}.ttf'))
J=json.load(open('r/T.json')); O='risunki_perenabor'; os.makedirs(O,exist_ok=True); K=72/300
NM={'1':'Risunok_1','2':'Risunok_2','3':'Risunok_3','4':'Risunok_4'}
for n in J:
    im=Image.open(f'r/bg{n}.png').convert('L'); W,H=im.size; f=f'{O}/{NM[n]}'
    c=canvas.Canvas(f+'.pdf',pagesize=(W*K,H*K),initialFontName='LiberationSans-Regular'); c.setTitle(NM[n]); c.drawImage(f'r/bgp{n}.png' if n in '14' else f'r/bg{n}.png',0,0,W*K,H*K)
    for t,st,g,al,S,TR,x,y in J[n]:
        o=c.beginText(x*K,(H-y)*K); o.setFont('LiberationSans-'+st,S*K); o.setFillGray(g/255.); b='' ; cs=None
        for ch,k in zip(t,kl(t,st)):          # кернинг – межбуквенным пробелом, строка остаётся одним текстовым объектом
            b+=ch
            if k: 
                if len(b)>1: o.setCharSpace(TR*K); o.textOut(b[:-1])
                o.setCharSpace((TR+k*S)*K); o.textOut(ch); b=''
        if b: o.setCharSpace(TR*K); o.textOut(b)
        c.drawText(o)
    c.save()
    A=np.asarray(im,float).copy()
    for t,st,g,al,S,TR,x,y in J[n]:
        a=rast(t,st,S,TR,x,y,(0,max(0,int(y-S-4)),W,min(H,int(y+S*.6))-max(0,int(y-S-4))))/255.; r=A[max(0,int(y-S-4)):min(H,int(y+S*.6))]; r[:]=r*(1-a)+g*a
    a=Image.fromarray(np.round(A).astype(np.uint8)); a.save(f+'.tif',dpi=(300,300),compression='tiff_lzw'); a.save(f'r/o{n}.png')
    subprocess.run(f'pdftoppm -r 300 -scale-to-x {W} -scale-to-y {H} -gray -singlefile {f}.pdf r/p{n}',shell=True,check=True)
    q=lambda v:np.asarray(Image.open(v).convert('L'),int); d=np.abs(q(f'r/o{n}.png')-q(f'risunki/im{n}.png')); d2=np.abs(q(f'r/o{n}.png')-q(f'r/p{n}.pgm')); print(n,W,H,'к исходному >90:',(d>90).sum(),'pdf/tif >130:',(d2>130).sum())

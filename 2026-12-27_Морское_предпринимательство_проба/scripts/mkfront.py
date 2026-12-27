from mktex import *; import front
p1,p2=front.get(M)
B={'Заголовок основной':'\\bfseries\\centering','Заголовок':'\\bfseries\\centering','ЦЕНТР':'\\centering','Основной ЭТОТ':''}
def fr(f,dx=0):
    x,y,w,h,v,ps=f; x-=dx; o=''
    for i,(st,R,a) in enumerate(ps):
        s,l=a.get('size',11.5 if st!='Заголовок основной' else 14),a.get('lead',14 if st!='Заголовок основной' else 15)
        o+=('\\vspace{%gbp}'%a['sb'] if a.get('sb') and i else '')+'{\\fs{%g}{%g}%s %s%s\\par}'%(s,l,{'l':'\\raggedright','c':'\\centering\\hyphenpenalty10000 '}.get(a.get('al'),B[st]),'\\parindent0pt ' if a.get('fi')==0 or st!='Основной ЭТОТ' else '\\parindent14.173bp ',tr(R,False))
    return '\\node[anchor=%s,inner sep=0pt] at (%gmm,%gmm) {\\begin{minipage}[%s]{%gmm}%s\\end{minipage}};\n'%('north west' if v=='t' else 'south west',x,-y if v=='t' else -(y+h),v,w,o)
pg=lambda fs,dx=0:'\\begin{tikzpicture}[remember picture,overlay,shift={(current page.north west)}]\n'+''.join(fr(z,dx) for z in fs)+'\\end{tikzpicture}'
open('front.tex','w').write(PRE+'\\thispagestyle{empty}\\mbox{}'+pg(p1)+'\\newpage\\thispagestyle{empty}\\mbox{}'+pg(p2,3)+'\\end{document}')

import pickle,re,sys
M=pickle.load(open('model.pkl','rb')); F=pickle.load(open('formulas.pkl','rb')); FI=pickle.load(open('fidx.pkl','rb'))
SC=0.89; SI=0.82; TW=317.48
import pyphen
HY=pyphen.Pyphen(lang='ru_RU',left=2,right=3)
_h={}
def hyw(m):
    w=m.group()
    if w not in _h: _h[w]=HY.inserted(w,'\x01')
    return _h[w]
def esc(t):
    t=re.sub(r'[а-яёА-ЯЁ]{5,}',lambda m: m.group() if m.group().isupper() else hyw(m),t)
    t=t.replace('\\','\\textbackslash{}')
    for c in '&%$#{}': t=t.replace(c,'\\'+c)
    t=t.replace('~','\\textasciitilde{}').replace('^','\\textasciicircum{}').replace('_','\\_')
    return t.replace('\x01','\\-').replace('\u00a0','~').replace('·','\\cdotx{}')
stat=[]
def fml(n,s,inline):
    f=F[n]; h=f['bot']*s; H=-f['top']*s
    w=f['w']*s
    if inline and w>TW: s*=TW/w; w=TW
    b='\\raisebox{%.2fbp}{\\includegraphics[page=%d,scale=%.4f]{F.pdf}}'%(-f['bot']*s,FI[n],s)
    b='\\kern.4bp'+b+'\\kern.6bp '
    if inline and H<=10.8 and h<=5: b='\\smash{%s}'%b.strip()
    elif inline: stat.append((n,round(H,1),round(h,1)))
    return b
def rn(o,scale=SI,inline=True):
    r=''
    for i,(k,t) in enumerate(o):
        if k=='f': r+='{}'+fml(t,scale,inline)+'{}'
        elif k=='sub': r+='\\sbb{%s}'%esc(t)
        elif k=='bd': r+='{\\fB %s}'%esc(t)
        elif k=='sup': r+='\\spp{%s}'%esc(t)
        else: r+=esc(t)
    return r
def dispscale(o,n):
    w=sum(F[t]['w'] for k,t in o if k=='f'); return min(SC,(TW-14)/w) if n==1 else SC
ST={'Основной текст!!!':'BO','Скобки':'NO','Подзаголовок':'PZ','Заголовок':'ZG','Центр':'CE','Сноска+':'FN','Сноска центр':'SC','сноска':'FL'}
def widths(t):
    g=t['g']
    if t['hour']:
        return [21.5]+[(TW-21.5)/(len(g)-1)]*(len(g)-1)
    s=sum(g); w=[x*TW/s for x in g]
    if t['id']==4077: w[2]+=5; w[0]-=5
    return w
def ctext(ce,hour):
    a=[]
    for o,j in ce['p']: a.append(rn(o,0.75,False))
    return a
def table(t):
    w=widths(t); n=len(w); hr=t['hour']; ins=1.2 if hr else 3.97
    L=['\\begingroup\\TAB\\setlength{\\tabcolsep}{%.2fbp}'%ins]
    L.append('\\begin{longtable}{|'+'|'.join('M{%.2fbp}'%(x-2*ins-0.5) for x in w)+'|}\\hline')
    occ={}
    for ri,row in enumerate(t['rows']):
        c=0; cs=[]; byc={x['c']:x for x in row}
        while c<n:
            if c in byc:
                x=byc[c]; ww=sum(w[c:c+x['s']])-2*ins-0.5
                hd=ri<t['hdr']; tx=ctext(x,hr); al='\\centering ' if hd or x['c']>0 or hr else '\\raggedright '
                if hr and re.match(r'^\d+:00',''.join(q for _,q in (x['p'][0][0] if x['p'] else [])) ):
                    body='\\rotatebox{90}{\\small\\hbox{\\,\\,%s\\,\\,}}'%tx[0]
                elif hr and ri<t['hdr'] and c==0: body='\\rotatebox{90}{%s}'%tx[0] if tx else ''
                else: body='\\par '.join(tx)
                if x['rs']>1:
                    body='\\multirow{%d}{%.2fbp}{%s%s}'%(x['rs'],ww,al,body)
                    for r2 in range(ri+1,ri+x['rs']): occ[(r2,c)]=x['s']
                body='\\TT '+al+body+'\\BB' if tx else '\\TT~\\BB'
                if x['s']>1: cs.append('\\multicolumn{%d}{%sM{%.2fbp}|}{%s}'%(x['s'],'|' if c==0 else '',ww,body))
                else: cs.append(body)
                c+=x['s']
            else:
                s=occ.get((ri,c),1); cs.append('\\multicolumn{%d}{%sc|}{}'%(s,'|' if c==0 else '')); c+=s
        L.append(' & '.join(cs)+'\\tabularnewline')
        cov=[False]*n
        for (r2,c0),s in occ.items():
            if r2==ri+1:
                for k in range(c0,c0+s): cov[k]=True
        # горизонтальные линии кроме объединённых
        if not any(cov): L.append('\\hline')
        else:
            k=0
            while k<n:
                if not cov[k]:
                    e=k
                    while e+1<n and not cov[e+1]: e+=1
                    L.append('\\cline{%d-%d}'%(k+1,e+1)); k=e+1
                else: k+=1
        if ri+1<len(t['rows']) and (len(t['rows'])<=8 or ri<2 or ri==t['hdr']-1): L[-1]='\\nopagebreak'+L[-1]+'\\nopagebreak'
        if ri==t['hdr']-1 and t['hdr'] and len(t['rows'])>t['hdr']: L.append('\\endhead')
    L.append('\\end{longtable}\\endgroup')
    s='\n'.join(L)
    if len(t['rows'])<=8:  # короткая таблица не рвётся
        s=s.replace('\\begin{longtable}','\\par\\nobreak\\vskip10bp\\noindent\\hbox{\\begin{tabular}').replace('\\end{longtable}','\\end{tabular}}\\par\\vskip10bp').replace('\\endhead','').replace('\\nopagebreak','')
    return s
def build(M):
    out=[]; k=0; prev=None
    for i,x in enumerate(M):
        if x['t']=='b':
            nx=M[i+1] if i+1<len(M) else None
            both=nx and nx.get('formula') and M[i-1].get('formula')
            keep= not both and i and M[i-1].get('keep') or (nx and nx.get('formula')) or (nx and nx['t']=='t')
            if nx and nx['t']=='t' or M[i-1]['t']=='t': continue
            if nx and nx['t']=='fr': keep=1
            out.append(('\\nobreak' if keep else '')+'\\vskip12.6bp'+(' plus0bp\\relax')); continue
        if x['t']=='t': out.append('\\nobreak'+table(x)); continue
        if x['t']=='fr':
            if x['kind']=='note':
                out.append('\\FRN{\\noindent %s\\par %s}'%(esc(x['txt'][0]),' \\par '.join('\\noindent '+esc(z) for z in x['txt'][1:])))
            else:
                n=len(x['txt']); L=['{\\offinterlineskip\\FRS{4}\\nobreak']
                for a,z in enumerate(x['txt']): L.append('\\FRL{%s}'%esc(z).replace('\\-','')+('\\nobreak' if a<2 or a>=n-2 else ''))
                L.append('\\nobreak\\FRS{5}}'); out.append('\n'.join(L))
            continue
        c=ST[x['st']]
        pre='';tm=''
        if x.get('newpage'): pre='\\clearpage '
        if x.get('toc'): x['tid']=k; tm='\\leavevmode\\tocm{%d}'%k; k+=1
        if x.get('ln'):
            b='';fs='\\sz{7}{8.5}' if x['st']=='сноска' else '\\sz{10.7}{15}'
            for g in x['ln']:
                if g[0]=='t': b+=esc(g[1])
                elif g[0]=='c': b+='\\rlap{\\hbox to0pt{\\kern%.1fbp\\hbox to0pt{\\hss %s\\hss}\\hss}}'%(g[1],esc(g[2]))
                else: b='\\hbox to%.1fbp{%s%s}'%(g[1],b,'\\leaders\\hrule height-1.2bp depth1.7bp\\hfill' if g[0]=='_' else '\\hfil')
            out.append('{%s\\noindent\\hbox{%s}\\par}\\nobreak%s'%(fs,b,'\\vskip2bp' if x['st']=='сноска' else '')); continue
        o=x['r']
        if x.get('formula'):
            n=sum(a=='f' for a,_ in o); s=dispscale(o,n)
            tail=''.join(b for a,b in o if a!='f') if n==1 else ''
            m=re.match(r'^([,;.]?)\s*(\(\d+\))$',tail)
            if m and n==1:
                f=[b for a,b in o if a=='f'][0]; s=min(SC,(TW-68)/F[f]['w']); x['num']=m.group(2); x['punct']=m.group(1)
                if s<0.8:
                    s=min(SC,(TW-6)/F[f]['w']); x['fs']=s; x['two']=1
                    out.append('\\DF{\\hbox to\\textwidth{\\hfil %s%s\\hfil}}\\nobreak\\vskip2bp\\RI{%s}'%(fml(f,s,False),m.group(1),m.group(2))); continue
                body='\\hbox to\\textwidth{\\hbox to26bp{}\\hfil %s%s\\hfil\\hbox to26bp{\\hfil %s}}'%(fml(f,s,False),m.group(1),m.group(2))
                out.append('\\DF{%s}'%body); x['num']=m.group(2); x['fs']=s; x['punct']=m.group(1); continue
            x['fs']=s
            out.append('\\DC{%s}'%rn(o,s,False)); continue
        body=tm+re.sub(r'\S+$',lambda z:z.group().replace('\\-',''),rn(o))
        if x.get('right'): c='RI'
        if x.get('center'): c='NC'
        if x.get('noind'): c='BN'
        if c=='CE' and x.get('keep'): body='\\interlinepenalty10000 '+body
        out.append('%s\\%s{%s}%s'%(pre,c,body,'\\nobreak' if x.get('keep') else ''))
    pickle.dump(M,open('model2.pkl','wb'))
    return '\n'.join(out)
def toc():
    import json,os
    pg=json.load(open('pages.json')) if os.path.exists('pages.json') else {}
    r=['\\clearpage\\write-1{TOCSTART \\thepage}\\PZ{СОДЕРЖАНИЕ}\\vskip8bp','\\BN{Постановление Правительства РФ от~04.05.2012 N~442}','\\BN{%s}\\vskip6bp'%esc(DOCNAME).replace('\\-','')]
    for x in M:
        if x.get('toc'):
            l,s=x['toc']; p=pg.get(str(x['tid']),'000')
            r.append('\\TL{%s%s}{%s}'%('\\fB ' if l==0 else '',esc(s),p))
    return '\n'.join(r)
DOCNAME='«О функционировании розничных рынков электрической энергии, полном и (или) частичном ограничении режима потребления электрической энергии»'
PRE=r'''\documentclass[10pt]{article}
\usepackage{geometry}\geometry{paperwidth=419.53bp,paperheight=595.28bp,left=51.02bp,right=51.02bp,top=51.02bp,textheight=505.5bp,headheight=14bp,headsep=8.5bp,footskip=0bp,twoside}
\usepackage{xcolor,fontspec,graphicx,array,longtable,multirow,fancyhdr}
\newcommand\mf[3]{\newfontfamily#1[Path=fonts/,#3]{#2}}
\setmainfont{KC-Regular.ttf}[Path=fonts/,LetterSpace=0.5]\mf\fT{KC-Regular.ttf}{FakeStretch=0.95,LetterSpace=0.5}
\mf\fB{KC-Bold.ttf}{LetterSpace=0.5}\mf\fI{KC-Italic.ttf}{LetterSpace=-0.5}\mf\fH{KC-Bold.ttf}{}\mf\fR{KC-Regular.ttf}{}
\lefthyphenmin=2 \righthyphenmin=3
\newcommand\sz[2]{\fontsize{#1bp}{#2bp}\selectfont}
\parskip0pt \parindent14.17bp \widowpenalty10000 \clubpenalty10000 \brokenpenalty4000 \displaywidowpenalty10000 \interlinepenalty0
\tolerance1500 \emergencystretch30bp \hyphenpenalty60 \finalhyphendemerits100000000 \doublehyphendemerits20000 \hfuzz0.6bp
\parfillskip0pt plus0.86\hsize
\frenchspacing\raggedbottom \topskip8.2bp \lineskiplimit-1.2bp \lineskip1.5bp \maxdepth5bp
\setlength\LTpre{10bp}\setlength\LTpost{10bp}\setlength\LTleft{0pt}\setlength\LTright{0pt}\arrayrulewidth0.5bp
\newcolumntype{M}[1]{>{\centering\arraybackslash}m{#1}}
\newcommand\cdotx{·}
\newcommand\uline[1]{\hskip0pt\hbox{\vrule width\dimexpr#1\dimexpr9.4bp\relax\relax height-1bp depth1.5bp}\hskip0pt }
\newcommand\sbb[1]{\raisebox{-2.2bp}{\fontsize{6.8bp}{8bp}\selectfont #1}}\newcommand\spp[1]{\raisebox{3.6bp}{\fontsize{6.8bp}{8bp}\selectfont #1}}
\newcommand\BO[1]{{\sz{10.7}{12.6}#1\par}}\newcommand\BN[1]{{\sz{10.7}{12.6}\noindent#1\par}}
\newcommand\NO[1]{{\fI\sz{10.7}{12.6}\rightskip0pt plus60bp\emergencystretch0pt #1\par}}
\newcommand\cc{\leftskip0pt plus1fil\rightskip0pt plus1fil\parfillskip0pt\parindent0pt\hyphenpenalty10000\exhyphenpenalty10000 }
\newcommand\NC[1]{{\fI\sz{10.7}{12.6}\cc#1\par}}
\newcommand\PZ[1]{{\fH\sz{11.5}{16}\cc\interlinepenalty10000 #1\par}}\newcommand\ZG[1]{{\fB\sz{10.7}{12.6}\cc\interlinepenalty10000 #1\par}}
\newcommand\CE[1]{{\sz{10.7}{12.6}\cc#1\par}}\newcommand\SC[1]{{\sz{7}{7}\cc#1\par\vskip2bp}}\newcommand\FL[1]{{\sz{7}{7}\noindent#1\par\vskip2bp}}
\newcommand\RI[1]{{\sz{10.7}{12.6}\parindent0pt\leftskip0pt plus1fil\parfillskip0pt #1\par}}
\newcommand\TL[2]{\par\noindent\sz{10.7}{12.6}\parbox[b]{281bp}{\hyphenpenalty10000\exhyphenpenalty10000\rightskip0pt plus1fil\parfillskip0pt #1}\hfill\hbox to30bp{\hfil #2\hfil}\par\vskip6bp}
\newcommand\FN[1]{{\sz{7}{7}#1\par}}
\newcommand\DF[1]{{\sz{10.7}{12.6}\lineskiplimit0pt\noindent#1\par}}\newcommand\DC[1]{{\sz{10.7}{12.6}\lineskiplimit0pt\cc#1\par}}
\definecolor{frA}{RGB}{206,211,241}\definecolor{frB}{RGB}{244,243,248}
\newcommand\bgs[2]{\rlap{\color{frA}\vrule height#1 depth#2 width3bp\color{frB}\vrule height#1 depth#2 width314.48bp}}
\newcommand\FRS[1]{\hbox{\bgs{#1bp}{0bp}}}\newcommand\FRL[1]{\hbox to\textwidth{\bgs{9.6bp}{3bp}\kern7bp\sz{10.7}{12.6}\hfil #1\hfil\kern6bp}}
\newsavebox\frb\newcommand\FRN[1]{\setbox\frb\vbox{\hsize304.4bp\parindent0pt\sz{10.7}{12.6}#1}\dimen0=\dimexpr\ht\frb+\dp\frb+9bp\relax\par\hbox to\textwidth{\bgs{\dimen0}{0bp}\kern7bp\raisebox{\dimexpr5bp+\dp\frb\relax}{\box\frb}\hfil}\par}
\newcommand\TAB{\fT\sz{9}{10}\parfillskip0pt plus1fil\tolerance9000\hbadness10000 }\newcommand\TT{\rule{0pt}{12.2bp}}\newcommand\BB{\rule[-6.5bp]{0pt}{0pt}}\renewcommand\small{\sz{7.5}{8}}
\newcommand\tocm[1]{\write-1{TOCM #1 \thepage}}
\pagestyle{fancy}\fancyhf{}\renewcommand\headrulewidth{0.75bp}
\newcommand\hd[1]{\sz{9.5}{11}#1}
\fancyhead[LE]{\sz{10.7}{12}\thepage}\fancyhead[RO]{\sz{10.7}{12}\thepage}\fancyhead[CE]{\hd{Основные положения функционирования}}\fancyhead[CO]{\hd{розничных рынков электрической энергии}}
\hbadness10000\vbadness10000
\fancypagestyle{first}{\fancyhf{}\fancyhead[RO]{\sz{10.7}{12}\thepage}}
\begin{document}\setcounter{page}{3}\thispagestyle{first}
'''
if __name__=='__main__':
    s=PRE+build(M)+toc()+'\n\\end{document}\n'
    open('tex/book.tex','w').write(s); print(len(stat),stat[:20])

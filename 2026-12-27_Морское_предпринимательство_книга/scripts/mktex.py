# -*- coding: utf-8 -*-
import pickle,re,json,sys,os
M,FN=pickle.load(open('model.pkl','rb'))
nb='\u00a0'
TIGHT=set(json.load(open('tight.json')))
S={'\\':r'\textbackslash{}','{':r'\{','}':r'\}','%':r'\%','&':r'\&','#':r'\#','$':r'\$','_':r'\_','^':r'\^{}','~':r'\~{}',nb:'~','\u2011':'\\mbox{-}','\u200b':'\\allowbreak '}
def esc(t):
    t=''.join(S.get(c,c) for c in t)
    return re.sub(r'(?<=\w)-(?=\w\w)',r'-\\hspace{0pt}',t) if 0 else t
import pyphen
def LASTR(R):
    q=[(t,f) for t,f in R if f!='fn' and re.search(r'\w',t)]
    return q[-1] if q else None
_ru=pyphen.Pyphen(lang='ru_RU',left=2,right=2); _en=pyphen.Pyphen(lang='en_GB',left=2,right=3); _hc={}
def hyw(w):
    if w not in _hc:
        z=(_ru if re.match('[А-Яа-яЁё]',w) else _en).inserted(w,'\x01')
        z=re.sub('\x01(?=[ьъйЬЪЙ])','',z); z=re.sub('(?<=^.)\x01','',z); z=re.sub('\x01(?=.$)','',z)
        _hc[w]=z
    return _hc[w]
def hyp(t,last=False):
    ws=list(re.finditer(r'[А-Яа-яЁё]{5,}|[A-Za-zÀ-ÿ]{6,}',t)); o='';p=0
    end=len(t.rstrip(' .,;:!?»)…'))
    for m in ws:
        o+=t[p:m.start()]; w=m[0]; pre=t[max(0,m.start()-1):m.start()]
        o+= w if w.isupper() or (last and m.end()>=end) or re.search(r'[/.@]',pre) else hyw(w); p=m.end()
    return o+t[p:]
def tr(R,foot=True,cell=False):
    o=''
    for t,f in R:
        if f=='fn': o+='\\footnote{%s}'%('\\par '.join(tr(p,False) for p in FN[t])) if foot else ''
        else:
            z=esc(hyp(t,not cell and (t,f)==LASTR(R))).replace('\x01','\\-')
            z=re.sub('[\u3400-\u9fff]+',lambda m:'{\\CJK '+m[0]+'}',z)
            if 's' in f: z='\\textsuperscript{%s}'%z
            if 'i' in f: z='\\textit{%s}'%z
            if 'b' in f: z='\\textbf{%s}'%z
            o+=z
    return o
IMG={875:'im1',1576:'im2',1914:'im3',2618:'im4'}; ASP={875:1602/3091,1576:1787/2524,1914:1672/2618,2618:1402/2597}
for i,x in enumerate(M):
    if x['t']=='t':
        j=i-1; g=[]
        while j>=0 and M[j]['t']=='p' and not M[j].get('h') and len(g)<4 and (M[j]['al'] in('center','right') or re.match('Таблица',M[j]['tx']) or (x['k']<306 and j==i-1)):
            g.insert(0,M[j]); j-=1
            if re.match('Таблица',g[0]['tx']): break
        for q,y in enumerate(g): y['cap']=q+1; y['capl']=q==len(g)-1; y['tb']=x; y['al']='right' if y['al']=='right' else 'center'; y['r']=[[a,f.replace('i','')] if f!='fn' else [a,f] for a,f in y['r']]
    if x['t']=='p' and x['k'] in IMG: x['img']='risunki/'+IMG[x['k']]+'.png'; x['ih']=433.7*ASP[x['k']]
    if x['t']=='p' and re.match(r'Рисунок \d+\.\d+\. ',x['tx']) and M[i-1].get('img'): x['figcap']=1
def key(t): return re.sub(r'\W','',t).upper()
# содержание из Word
TOC=[]
for x in M:
    if x['t']=='p' and 43<x['k']<263:
        t=''.join(a for a,_ in x['r']); m=re.match(r'(.*?)\s*\t?\s*(\d+)$',t.strip(),re.S)
        if not m: print('TOC?',t); continue
        from model_norm import norm
        s=''.join(a for a,_ in norm([[m[1],'']])); 
        s=re.sub(r'(?i)\b(вне|при|над|под|без|для|или) ',lambda q:q[1]+nb,s)
        s=re.sub(r'^§[ \u00a0]*',"§\u00a0",s)
        l=0 if re.match('Раздел',s) else 1 if re.match('Глава',s) else 2 if s[0]=='§' else 3
        TOC.append([l,s,int(m[2])])
PRE=r'''\documentclass{article}
\usepackage[paperwidth=190mm,paperheight=270mm,left=20mm,right=17mm,top=15mm,textheight=660.47bp,twoside,footskip=20.4bp,headheight=0pt,headsep=0pt]{geometry}
\usepackage{fontspec,longtable,array,needspace,tikz,graphicx}
\usepackage{polyglossia}\setdefaultlanguage{russian}\setotherlanguage{english}
\usepackage[bottom,perpage,hang]{footmisc}
\defaultfontfeatures{}
\setmainfont{KD-Regular.ttf}[Path=fonts/,BoldFont=KD-Bold.ttf,ItalicFont=KD-Italic.ttf,BoldItalicFont=KD-BoldItalic.ttf,WordSpace={1,1.2,0.75}]
\newfontfamily\cyrillicfont{KD-Regular.ttf}[Path=fonts/,BoldFont=KD-Bold.ttf,ItalicFont=KD-Italic.ttf,BoldItalicFont=KD-BoldItalic.ttf,WordSpace={1,1.2,0.75}]
\newfontfamily\KE{KE-Regular.ttf}[Path=fonts/,BoldFont=KE-Bold.ttf,ItalicFont=KE-Italic.ttf,BoldItalicFont=KE-BoldItalic.ttf,WordSpace={1,1.2,0.75}]
\newcommand\fs[2]{\fontsize{#1bp}{#2bp}\selectfont}
\renewcommand\normalsize{\fs{11.5}{14}}\renewcommand\footnotesize{\fs{9}{9.8}}
\normalsize
\setlength\parindent{14.173bp}\setlength\parskip{0pt}\setlength\topskip{10.9bp}
\setlength\footnotesep{7.5bp}\setlength{\skip\footins}{12bp plus 0pt}\setlength\footnotemargin{0pt}
\renewcommand\footnoterule{\kern-4bp\hrule width 72bp height 0.5bp\kern 3.5bp}
\makeatletter
\renewcommand\@makefntext[1]{\parindent14.173bp\noindent\hspace*{14.173bp}\@makefnmark\kern2.5bp #1}
\def\ps@fol{\def\@oddhead{}\def\@evenhead{}\def\@oddfoot{\hfil\fs{11.5}{14}—\ \ \ \thepage\ \ \ —\hfil}\let\@evenfoot\@oddfoot}
\makeatother
\pagestyle{fol}\makeatletter\def\@textbottom{\vskip0pt plus9bp}\let\@texttop\relax\makeatother\topsep0pt
\widowpenalty=10000\clubpenalty=0\brokenpenalty=3000\interfootnotelinepenalty=10000
\tolerance=2500\emergencystretch=16bp\finalhyphendemerits=20000\doublehyphendemerits=60000\hbadness=10000\vbadness=10000\hfuzz=0.3bp
\lefthyphenmin=2\righthyphenmin=3
\newcommand\RR{\rightskip0pt plus 80bp\hyphenpenalty1500\parindent0pt\tolerance9000\emergencystretch10bp\hfuzz.4bp\arraybackslash}
\newfontfamily\CJK{NotoSerifCJK-Regular.ttc}[Path=/usr/share/fonts/opentype/noto/,FontIndex=2]
\newcommand\BL{\par\nopagebreak\vspace{14bp}\nopagebreak}
\newcommand\GL[1]{\clearpage{\centering\hyphenpenalty10000\fs{14}{15}\bfseries #1\par}\BL}
\newcommand\GLL[1]{{\centering\hyphenpenalty10000\fs{14}{15}\bfseries #1\par}\BL}
\newcommand\PG[1]{\par\Needspace{98bp}\vspace{14bp}{\centering\hyphenpenalty10000\bfseries #1\par}\BL}
\newcommand\PGA[1]{{\centering\hyphenpenalty10000\bfseries #1\par}\BL}
\newcommand\LB[1]{\hbox to0pt{\write-1{}}\immediate\write16{}}
\makeatletter\renewcommand\LB[1]{\write\@auxout{\string\gdef\string\zz{#1}\string\typeout{PG:#1=\thepage}}}\makeatother
\newcommand\TE[4]{{\leftskip#1bp\rightskip28bp\parfillskip-28bp\tolerance9999\emergencystretch40bp\hyphenpenalty10000\exhyphenpenalty50\parindent0pt\hyphenpenalty10000\ifnum#4>0 \bfseries\fi\noindent #2\nobreak\leaders\hbox to 4bp{\hss.\hss}\hfill\nobreak\hbox to 24bp{\hfil #3}\par}}
\begin{document}\setcounter{footnote}{0}
'''
def cellR(c): return [R for R,_ in c['P']]
def abbr(x):
    tw=sum(x['w']); o='\\par{\\fs{11}{13}\\tabcolsep0pt\\LTpre0pt\\LTpost6bp\\begin{longtable}{@{}>{\\raggedright\\arraybackslash}p{\\dimexpr%.4f\\linewidth-8bp\\relax}@{\\hspace{8bp}}p{%.4f\\linewidth}@{}}\n'%(x['w'][0]/tw,x['w'][1]/tw)
    for r in x['rows']: o+=' & '.join('\\par '.join(tr(R,False) for R in cellR(c)) for c in r)+'\\\\[1.5bp]\n'
    return o+'\\end{longtable}}\n'
TW=433.7008
def widths(x):
    """ширины граф: пропорции Word, но не уже самого длинного неделимого куска слова"""
    n=len(x['w']); mn=[0]*n
    for r in x['rows']:
        for c in r:
            if c['cs']>1: continue
            for R in cellR(c):
                for t,f in R:
                    for w in re.split(r'[\s\-\u2013/]+',t):
                        for q in hyp(w).split('\x01'): mn[c['c']]=max(mn[c['c']],len(q)*(6.5 if 'b' in f or w.isupper() else 6.0)+9.5)
    mn=[min(m,130) for m in mn]
    k=TW/sum(x['w']); w=[v*k for v in x['w']]
    for _ in range(20):
        lo=[i for i in range(n) if w[i]<mn[i]]
        if not lo: break
        need=sum(mn[i]-w[i] for i in lo); hi=[i for i in range(n) if w[i]>mn[i]+1]
        if not hi: break
        sp=sum(w[i]-mn[i] for i in hi)
        for i in lo: w[i]=mn[i]
        q=min(1,need/sp)
        for i in hi: w[i]-=(w[i]-mn[i])*q
    k=TW/sum(w); return [v*k for v in w]
def need(x):
    # высота подписи, шапки и первой строки тела – чтобы подпись не оставалась одна
    if x['k']<306: return 64
    w=widths(x); h=60
    for r in x['rows'][:x['hdr']+1]:
        h+=13*max(sum(max(1,-(-sum(len(t) for t,f in R)*6.1//(sum(w[c['c']:c['c']+c['cs']])-14))) for R in cellR(c)) if c['P'] else 1 for c in r)+6
    return min(int(h+13),480)
def table(x):
    if x['k']<306: return abbr(x)
    w=widths(x); n=len(w); ps='\\tabcolsep4bp\\LTpre3bp\\LTpost7bp\\arrayrulewidth0.5bp\\extrarowheight2bp'
    o='\\par{\\fs{11}{13}%s\\begin{longtable}{|%s}\\hline\n'%(ps,''.join('>{\\RR}p{%.2fbp}|'%(v-8.5) for v in w))
    cov={}; cspan={}
    def row(r,ri):
        q=[]; c=0; st={y['c']:y for y in r}; op=set()
        while c<n:
            if c in st:
                y=st[c]; z='\\par '.join(('\\centering\\arraybackslash %s' if j=='center' or ri<x['hdr'] else '%s')%tr(R,False,True) for R,j in y['P'])
                if y['cs']>1: z='\\multicolumn{%d}{%s>{\\RR}p{%.2fbp}|}{%s}'%(y['cs'],'|' if c==0 else '',sum(w[c:c+y['cs']])-8.5,z)
                if y['rs']>1:
                    for d in range(c,c+y['cs']): cov[d]=y['r']+y['rs']-1
                    cspan[c]=y['cs']
                q.append(z); c+=y['cs']
            else:
                d=cspan.get(c,1); q.append('' if d==1 else '\\multicolumn{%d}{%sp{%.2fbp}|}{}'%(d,'|' if c==0 else '',sum(w[c:c+d])-8.5)); c+=d
        open_=[d for d in range(n) if cov.get(d,-1)>ri]
        free=[d for d in range(n) if d not in open_]
        if not open_: line='\\hline'
        else:
            line='';i=0
            while i<len(free):
                j=i
                while j+1<len(free) and free[j+1]==free[j]+1: j+=1
                line+='\\cline{%d-%d}'%(free[i]+1,free[j]+1); i=j+1
        return ' & '.join(q)+'\\\\'+('*' if open_ else '')+'[1.5bp]'+line+'\n'
    R=x['rows']; H=''.join(row(r,i) for i,r in enumerate(R[:x['hdr']]))
    if H: o+=H+'\\endhead\n'
    o+=''.join(row(r,i) for i,r in enumerate(R) if i>=x['hdr'])
    o+='\\end{longtable}}\n'
    if x['notes']: o+='{\\nopagebreak\\vspace{-4bp}\\fs{9}{9.8}'+''.join('\\noindent\\hspace*{14.173bp}\\textsuperscript{%d)}~%s\\par '%(i+1,'\\par '.join(tr(p,False) for p in FN[t])) for i,t in enumerate(x['notes']))+'\\vspace{7bp}}\n'
    return o
def two(R):
    # «РАЗДЕЛ I.» / «ГЛАВА 1.» отдельной строкой
    t=''.join(a for a,f in R if f!='fn'); m=re.match(r'((?:РАЗДЕЛ [IVX]+|ГЛАВА[ \u00a0]\d+)\.)\s*(.*)$',t,re.S)
    return (m[1],m[2]) if m else None
def pg(PG,s):
    k=key(s)
    if k in PG: return PG[k]
    m=re.match(r'§\D*([\d.]+)',s)
    if m:
        c=[v for a,v in PG.items() if a.startswith(m[1].replace('.',''))]
        return c[0] if c else '??'
    return '??'
def body(lo,hi):
    o=[]; prev=None; hs=0
    for x in M:
        if not lo<=x['k']<=hi: continue
        if x['t']=='t': o.append(table(x)); prev='t'; continue
        z=tr(x['r']); h=x.get('h')
        if h=='g' and prev=='g' and not re.match('ГЛАВА|РАЗДЕЛ|ЗАКЛ|СПИС|СВЕД',x['tx']): o[-1]=re.sub(r'\\par\}?\}?$','',o[-1]); o.append('\\GLL{%s}'%z)
        elif h=='g' and two(x['r']): a,b=two(x['r']); o.append('\\GL{\\LB{%s}%s\\\\%s}'%(key(x['tx']),esc(a),esc(b)))
        elif h=='g': o.append('\\LB{%s}\\GL{\\LB{%s}%s}'%('x',key(x['tx']),z) if 0 else '\\GL{\\LB{%s}%s}'%(key(x['tx']),z)); 
        elif h=='p': o.append('%s{\\LB{%s}%s}'%('\\PGA' if prev=='g' else '\\PG',key(x['tx']),z))
        else:
            if x.get('num'): z=x['num']+'~'+z
            if x.get('img'): o.append('\\par\\Needspace{%dbp}{\\centering\\vspace{8bp}\\includegraphics[width=%.2fbp]{%s}\\par}\\nopagebreak\\vspace{4bp}\\nopagebreak'%(x['ih']+45,TW,x['img'])); prev='x'; continue
            if x['k'] in TIGHT: z='{\\KE '+z+'\\par}'
            if x.get('cap'):
                z=('\\centering ' if x['al']=='center' or x['k']<306 else '\\raggedleft ' if x['al']=='right' else '')+z
                o.append(('\\par\\vspace{%dbp}\\Needspace{%dbp}'%(8,need(x['tb'])) if x['cap']==1 else '\\par\\nopagebreak')+'{\\hyphenpenalty10000%s\\par}\\nopagebreak'%z+('\\vspace{3bp}\\nopagebreak' if x['capl'] else '')); prev='x'; continue
            if x.get('figcap'): o.append('{\\centering\\hyphenpenalty10000 %s\\par}\\vspace{8bp}'%z); prev='x'; continue
            if x['al']=='center': z='{\\centering %s\\par}'%z
            elif x['al']=='right': z='{\\raggedleft %s\\par}'%z
            o.append('\\leavevmode %s'%z if 0 else z)
        prev=h or 'x'
    return '\n\n'.join(o)

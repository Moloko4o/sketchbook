# -*- coding: utf-8 -*-
import pickle,re,json,sys,os
M,FN=pickle.load(open('model.pkl','rb'))
if os.path.exists('fixes.json'):
    for a,b,wh in json.load(open('fixes.json')): 
        n=0
        for x in M:
            if x['t']=='p' and 374<=x['k']<=481:
                for r in x['r']:
                    if r[1]!='fn' and a in r[0]: r[0]=r[0].replace(a,b); n+=1
        for i in FN:
            if int(i)<=60:
                for p in FN[i]:
                    for r in p:
                        if a in r[0]: r[0]=r[0].replace(a,b); n+=1
        if n!=1: print('ПРАВКА',n,a)
nb='\u00a0'
TIGHT=set(json.load(open('tight.json')))
S={'\\':r'\textbackslash{}','{':r'\{','}':r'\}','%':r'\%','&':r'\&','#':r'\#','$':r'\$','_':r'\_','^':r'\^{}','~':r'\~{}',nb:'~','\u2011':'-'}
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
def tr(R,foot=True):
    o=''
    for t,f in R:
        if f=='fn': o+='\\footnote{%s}'%('\\par '.join(tr(p,False) for p in FN[t])) if foot else ''
        else:
            z=esc(hyp(t,(t,f)==LASTR(R))).replace('\x01','\\-')
            if 's' in f: z='\\textsuperscript{%s}'%z
            if 'i' in f: z='\\textit{%s}'%z
            if 'b' in f: z='\\textbf{%s}'%z
            o+=z
    return o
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
\usepackage[paperwidth=190mm,paperheight=270mm,left=20mm,right=17mm,top=15mm,textheight=660.47bp,twoside,footskip=30bp,headheight=0pt,headsep=0pt]{geometry}
\usepackage{fontspec,longtable,array,needspace,tikz}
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
\def\ps@fol{\def\@oddhead{}\def\@evenhead{}\def\@oddfoot{\hfil\fs{11.5}{14}\thepage\hfil}\let\@evenfoot\@oddfoot}
\makeatother
\pagestyle{fol}\makeatletter\def\@textbottom{\vskip0pt plus9bp}\let\@texttop\relax\makeatother\topsep0pt
\widowpenalty=10000\clubpenalty=0\brokenpenalty=3000\interfootnotelinepenalty=10000
\tolerance=2500\emergencystretch=16bp\finalhyphendemerits=20000\doublehyphendemerits=60000\hbadness=10000\vbadness=10000\hfuzz=0.3bp
\lefthyphenmin=2\righthyphenmin=3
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
def abbr(x):
    tw=sum(x['w']); o='\\par{\\fs{11}{13}\\tabcolsep0pt\\LTpre0pt\\LTpost6bp\\begin{longtable}{@{}>{\\raggedright\\arraybackslash}p{%.4f\\linewidth}p{%.4f\\linewidth}@{}}\n'%(x['w'][0]/tw,x['w'][1]/tw)
    for r in x['rows']: o+=' & '.join(tr(R,False) for R,s in r)+'\\\\[1.5bp]\n'
    return o+'\\end{longtable}}\n'
def table(x):
    if x['k']<306: return abbr(x)
    n=len(x['w']); tw=sum(x['w']) or 1
    c=''.join('|>{\\raggedright\\arraybackslash}p{\\dimexpr%.4f\\linewidth-2\\tabcolsep\\relax}'%(w/tw) for w in x['w'])+'|'
    o='\\par\\vspace{6bp}{\\fs{11}{13}\\tabcolsep4bp\\LTpre0pt\\LTpost8bp\\begin{longtable}{%s}\\hline\n'%c
    for r in x['rows']:
        q=[]; j=0
        for R,s in r:
            z=tr(R,False)
            q.append(z if s==1 else '\\multicolumn{%d}{%sp{%.3f\\linewidth}|}{%s}'%(s,'|' if j==0 else '',sum(x['w'][j:j+s])/tw-0.02,z)); j+=s
        q+=['']*max(0,n-j) if j<n else []
        o+=' & '.join(q)+'\\\\\\hline\n'
    return o+'\\end{longtable}}\n'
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
            i=M.index(x)
            if 264<x['k']<306 and M[i+1]['t']=='t': z='\\vspace{8bp}\\Needspace{56bp}{\\centering %s\\par}\\nopagebreak\\vspace{3bp}'%z
            if x['k'] in TIGHT: z='{\\KE '+z+'\\par}'
            if x['al']=='center': z='{\\centering %s\\par}'%z
            elif x['al']=='right': z='{\\raggedleft %s\\par}'%z
            o.append('\\leavevmode %s'%z if 0 else z)
        prev=h or 'x'
    return '\n\n'.join(o)

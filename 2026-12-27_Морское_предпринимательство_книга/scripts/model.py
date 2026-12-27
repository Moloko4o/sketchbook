# -*- coding: utf-8 -*-
import docx,re,pickle,collections
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table
d=docx.Document('src.docx')
from docx.oxml import parse_xml
fnx=parse_xml(open('dx/word/footnotes.xml','rb').read())
nb='\u00a0'
def clean(t):
    t=t.replace('&#x2019;','\u2019').replace('\u2014','\u2013').replace('\u2212','\u2212')
    return t
def norm(R):
    # [ [text,flags] ] flags: set из b,i,s ; ('fn',id)
    out=[]
    for i in range(1,len(R)):
        if R[i][0].isdigit() and len(R[i][0])<3 and R[i][1]=='i' and R[i-1][1]!='fn' and R[i-1][0][-1:].isdigit(): R[i]=[R[i][0],R[i-1][1]]
        elif R[i][0].isdigit() and len(R[i][0])<3 and 'i' in R[i][1] and R[i-1][1]!='fn' and R[i-1][0].strip()[-1:] in '\u2014\u2013' and i>1: R[i]=[R[i][0],R[i-1][1]]
    for t,f in R:
        if f!='fn': t=clean(t)
        if not t: continue
        if out and f!='fn' and out[-1][1]==f: out[-1][0]+=t
        else: out.append([t,f])
    # пробелы на стыках
    prev=''
    for x in out:
        if x[1]=='fn': prev='\u0001'; continue
        x[0]=re.sub(r'\t',' ',x[0]) if x[1]!='fn' else x[0]
        x[0]=re.sub(r' {2,}',' ',x[0]); x[0]=re.sub(' ?\u00a0 ?','\u00a0',x[0])
        if prev and prev[-1] in' \u00a0' : x[0]=x[0].lstrip(' ')
        x[0]=re.sub(r'(?<=\S) (?=\u2013 )',nb,x[0])            # неразрывный перед тире
        x[0]=re.sub(r'(?<![\w\u00a0-])([А-Яа-яЁё]{1,2}) (?=[\w«(„])',lambda m:m[1]+nb,x[0])
        x[0]=re.sub(r'(?<=\d) (?=(?:г|гг|в|вв|ст|руб|тыс|млн|млрд|км|м|тонн|DWT|TEU)\b)',nb,x[0])
        x[0]=re.sub(r'(тыс\.|млн|млрд|кв\.|куб\.|рег\.|долл\.) (?=\w)',lambda m:m[1]+nb,x[0])
        x[0]=re.sub(r'(№|§|ст\.|п\.|пп\.|гл\.|с\.|С\.|т\.|Т\.|P\.|p\.|pp\.|Vol\.|No\.|Ch\.|ch\.|Art\.|art\.) (?=[\dIVXLC])',lambda m:m[1]+nb,x[0])
        x[0]=re.sub(r'\b([А-ЯЁA-Z]\.)[ \u00a0](?=[А-ЯЁA-Z]\.)',lambda m:m[1]+nb,x[0])
        x[0]=re.sub(r'([А-ЯЁ][а-яё]+(?:-[А-ЯЁ][а-яё]+)?|[A-Z][a-z]+)[ \u00a0](?=[А-ЯЁA-Z]\.(?:[ \u00a0]?[А-ЯЁA-Z]\.)?(?:,|[ \u00a0]\S|;|$))',lambda m:m[1]+nb if len(m[1])>3 else m[0],x[0])
        def ini(m):
            pre=x[0][:m.start()].rstrip(' \u00a0'); w=re.search(r'([\w-]+)([,;:(]?)$',pre)
            sur=w and w[1][:1].isupper() and not w[2] and len(w[1])>1 and not pre.endswith('.')
            return m[1]+(' ' if sur else nb)+m[2]
        x[0]=re.sub(r'\b((?:[А-ЯЁA-Z]\.[ \u00a0]?){1,2}(?<=\.))[ \u00a0]?([А-ЯЁA-Z][а-яёa-z])',lambda m:ini(m),x[0])
        x[0]=re.sub(r'\.  ','. ',x[0]).replace('\u00a0\u00a0',nb).replace('\u00a0 ',' ')
        x[0]=re.sub(r'(ГОСТ[^.;]{0,24}\d)\u2013(\d{4})\b',r'\1-\2',x[0])
        def yr(m):
            c=x[0][max(0,m.start()-26):m.start()]
            return m[0] if int(m[2])<=int(m[1]) or re.search(r'ISSN|ISBN|ГОСТ|ИСО|ISO|IEC|МЭК|№|No\.|URL|http',c) else m[1]+'\u2013'+m[2]
        x[0]=re.sub(r'(?<![\d\u2011-])(\d{4})-(\d{4})(?![\d-])',yr,x[0])
        x[0]=re.sub(r'(КТМ|ГК|КВВТ) (?=РФ)',lambda m:m[1]+nb,x[0]); x[0]=re.sub(r'(?i)\(lex maritima',lambda m:m[0].replace(' ',nb),x[0]); x[0]=re.sub(r'\bт\.(?=[пдек]\.)','т.'+nb,x[0]); x[0]=re.sub(r'\b([A-ZА-ЯЁ]\.)(?=[A-ZА-ЯЁ]\.)',lambda m:m[1]+nb,x[0]); x[0]=re.sub(r'(?<=гл\.\u00a0\d,) (?=\d)',nb,x[0])
        x[0]=re.sub(r'(?<=\d)-(?=(?:ФЗ|ФКЗ|р|П|О|ст|КГ|ЭС)\b)','\u2011',x[0])
        x[0]=re.sub(r'(?:https?://|www\.|10\.\d{4,}/)[^\s\u00a0]{18,}',lambda m:re.sub(r'(?<=[/._?=&%-])(?=[^\u200b/\s]{2})','\u200b',m[0].replace('\u200b','')).replace(':\u200b',':'),x[0])
        x[0]=x[0].replace('( http','(http')
        x[0]=re.sub(r'(?i)\b(таблиц[аеуы]|табл\.|рисунк[аеу]|рисунок|рис\.|глав[аеуы]|главой|раздел[ае]?|стать[яеию]|статьёй|пункт[ае]?) (?=\d)',lambda m:m[1]+nb,x[0]); x[0]=re.sub(r'(?<=[А-ЯA-Z]{2})-(?=\d)','\u2011',x[0])
        prev=x[0] or prev
    out=[x for x in out if x[0] or x[1]=='fn']
    if out and out[0][1]!='fn': out[0][0]=out[0][0].lstrip(' \u00a0')
    if out and out[-1][1]!='fn': out[-1][0]=out[-1][0].rstrip(' \u00a0')
    return [x for x in out if x[0] or x[1]=='fn']
def runs(pel,doc):
    R=[]; depth=0
    p=Paragraph(pel,doc)
    from docx.text.run import Run
    for r in pel.iter(qn('w:r')):
        run=Run(r,p); f=''
        if run.bold: f+='b'
        if run.italic: f+='i'
        va=r.find('.//'+qn('w:vertAlign'))
        if va is not None and va.get(qn('w:val'))=='superscript': f+='s'
        for c in r:
            g=c.tag.split('}')[1]
            if g=='t': R.append([c.text or '',f])
            elif g=='tab': R.append(['\t',f])
            elif g=='br' and c.get(qn('w:type'))!='page': R.append([' ',f])
            elif g=='noBreakHyphen': R.append(['\u2011',f])
            elif g=='footnoteReference': R.append([c.get(qn('w:id')),'fn'])
            elif g in('drawing','pict','object'): R.append(['[рис]',f])
    return R
FN={}
for f in fnx.findall(qn('w:footnote')):
    ps=[norm(runs(p,d.part)) for p in f.findall(qn('w:p'))]
    FN[f.get(qn('w:id'))]=[p for p in ps if p]
num=docx.Document('src.docx').part.numbering_part._element
absf={a.get(qn('w:abstractNumId')):(a.find(qn('w:lvl')).find(qn('w:numFmt')).get(qn('w:val'))) for a in num.findall(qn('w:abstractNum'))}
nf={n.get(qn('w:numId')):absf[n.find(qn('w:abstractNumId')).get(qn('w:val'))] for n in num.findall(qn('w:num'))}
M=[]; cnt=collections.Counter(); k=-1
for e in d.element.body:
    if e.tag==qn('w:p'):
        k+=1; R=runs(e,d.part); tx=''.join(t for t,f in R if f!='fn').strip()
        if not tx: continue
        pr=e.pPr; al=pr.find(qn('w:jc')) if pr is not None else None
        n=pr.find(qn('w:numPr')) if pr is not None else None
        x=dict(k=k,r=R if k<263 else norm(R),al=al.get(qn('w:val')) if al is not None else '',t='p',tx=tx)
        if n is not None and n.find(qn('w:numId')) is not None and n.find(qn('w:numId')).get(qn('w:val')) in nf:
            i=n.find(qn('w:numId')).get(qn('w:val')); cnt[i]+=1; x['num']=('%d)'%cnt[i]) if nf[i]=='decimal' else '–'; x['bul']=nf[i]
        allb=all('b' in f for t,f in R if f!='fn' and t.strip())
        if re.match(r'(РАЗДЕЛ [IVX]+|ГЛАВА \d+)\.',tx) and k>300: x['h']='g'
        elif allb and re.match(r'§\s*\d+\.\d+',tx) and k>300: x['h']='p'
        elif tx in('ПРЕДИСЛОВИЕ РЕДАКТОРА','ВВЕДЕНИЕ','ЗАКЛЮЧЕНИЕ') or (allb and tx.isupper() and k>220 and x['al']=='center' and len(tx)>8): x['h']='g'
        M.append(x)
    elif e.tag==qn('w:tbl'):
        rows=[]; act={}; notes=[]; nr=0
        for tr in e.findall(qn('w:tr')):
            row=[]; c=0
            for tc in tr.findall(qn('w:tc')):
                p=tc.tcPr; g=p.find(qn('w:gridSpan')) if p is not None else None; v=p.find(qn('w:vMerge')) if p is not None else None
                cs=int(g.get(qn('w:val'))) if g is not None else 1
                P=[]
                for q in tc.findall(qn('w:p')):
                    R=norm(runs(q,d.part)); j=q.pPr.find(qn('w:jc')) if q.pPr is not None else None
                    for z in R:
                        if z[1]=='fn': notes.append(z[0]); z[0]='%d)'%len(notes); z[1]='s'
                    if R: P.append((R,j.get(qn('w:val')) if j is not None else ''))
                if v is not None and v.get(qn('w:val'))!='restart' and c in act:
                    act[c]['rs']+=1; act[c]['P']+=P
                else:
                    cell=dict(c=c,r=nr,cs=cs,rs=1,P=P); row.append(cell)
                    if v is not None: act[c]=cell
                    else: act.pop(c,None)
                c+=cs
            rows.append(row); nr+=1
        th=sum(1 for _ in e.iter(qn('w:tblHeader')))
        M.append(dict(k=k,t='t',rows=rows,w=[int(g.get(qn('w:w'))) for g in e.find(qn('w:tblGrid'))],hdr=th,notes=notes))
for i in range(len(M)-1,0,-1):
    if M[i].get('h')=='g' and M[i-1].get('h')=='g' and not re.match('ГЛАВА|РАЗДЕЛ|ЗАКЛ|СПИСОК|СВЕД|ВВЕД|ПРЕД',M[i]['tx']):
        M[i-1]['r']=norm(M[i-1]['r']+[[' ','b']]+M[i]['r']); M[i-1]['tx']+=' '+M[i]['tx']; del M[i]
for n,x in enumerate(M): x['n']=n
import json,glob,os
def flat(R): return ''.join(t if f!='fn' else '\x01'*len(t) for t,f in R).replace(nb,' ').replace('\u2011','-').replace('\u200b','\u200b')
def fixR(R,a,b):
    """замена a->b в абзаце, может проходить через границы начертаний"""
    i=flat(R).find(a); e=i+len(a); p=0; first=True
    # общие начало и конец не трогаем
    j=0
    while j<min(len(a),len(b)) and a[j]==b[j]: j+=1
    q=0
    while q<min(len(a),len(b))-j and a[-1-q]==b[-1-q]: q+=1
    s0,e0,ins=i+j,e-q,b[j:len(b)-q]
    for z in R:
        L=len(z[0]); x0,x1=max(s0,p),min(e0,p+L)
        if z[1]!='fn' and (x0<x1 or (first and s0==e0 and p<=s0<=p+L) or (first and x0<=x1 and p<=s0<p+L)):
            z[0]=z[0][:x0-p]+(ins if first else '')+z[0][max(x1,x0)-p:]; first=False
        p+=L
    assert not first
FX=[]
for f in sorted(glob.glob('red2/fix*.json')): FX+=[[os.path.basename(f)]+q for q in json.load(open(f)) if not (q[0]=='2215' and q[2].startswith('Ценность')) and not (q[0],q[2][:12]) in {('455','особой право'),('557','в федерально'),('1806','задержание с'),('T487','Перевозчик о')}]
for q in FX:
    if q[1]=='2754' and 'отличимо' in q[2]: q[3]='копирование неотличимо от оригинала'
LOG=[]
if os.path.exists('fixes.json'):
    for a,b,w in json.load(open('fixes.json')):
        for x in M:
            if x['t']=='p' and 374<=x['k']<=481 and flat(x['r']).count(a.replace(nb,' ')): FX.append(['0',str(x['k']),a.replace(nb,' '),b.replace(nb,' '),w])
        for i in FN:
            if int(i)<=60 and any(a.replace(nb,' ') in flat(p) for p in FN[i]): FX.append(['0','^'+i,a.replace(nb,' '),b.replace(nb,' '),w])
byk={str(x['k']):x for x in M if x['t']=='p'}
FT={}   # сноски таблиц
for src,pl,a,b,w in FX:
    a=a.replace('\u2014','\u2013').replace(nb,' ').replace('\u2011','-').replace('( http','(http'); b=b.replace('\u2011','-');
    b=b.replace('\u2014','\u2013').replace(nb,' ')
    if pl[0]=='^': C=FN.get(pl[1:].strip('^'),[])
    elif pl[0]=='T': C=[R for r in M[int(pl[1:])]['rows'] for c in r for R,_ in c['P']]
    else: C=[byk[pl]['r']] if pl in byk else []
    hit=[R for R in C if a in flat(R)]
    if '(http' in a: continue
    if len(hit)!=1 or flat(hit[0]).count(a)!=1: LOG.append(('НЕТ',src,pl,a)); continue
    fixR(hit[0],a,b); R2=norm([list(z) for z in hit[0]]); hit[0][:]=R2; LOG.append(('ок',src,pl,a,b,w))
    if pl in byk: byk[pl]['tx']=''.join(t for t,f in byk[pl]['r'] if f!='fn')
pickle.dump(LOG,open('fixlog.pkl','wb'))
# таблица 2.2: в Word разрезана вручную на три – собираем в одну с повтором шапки
T=[x for x in M if x['t']=='t' and 526<=x['k']<=530]
if len(T)==3:
    for q in T[1:]:
        for r in q['rows'][1:]:
            for c in r: c['r']=len(T[0]['rows'])
            T[0]['rows'].append(r)
    M=[x for x in M if x not in T[1:] and not (x['t']=='p' and x['tx'].startswith('Продолжение таблицы'))]
    T[0]['hdr']=2
for x in M:
    if x['t']=='p' and re.match(r'Таблица\W\d+\.\d+\.$',x['tx']):
        z=[q for q in x['r'] if q[1]!='fn' and q[0].strip()][-1]; z[0]=z[0].rstrip().rstrip('.'); x['tx']=x['tx'].rstrip('.'); LOG.append(('ок','вёрстка',str(x['k']),x['tx']+'.',x['tx'],'единообразие: номер таблицы без точки'))
    if x['k']==3606 and x['t']=='p' and not any('b' in f for _,f in x['r']):
        a,b=x['r'][0][0].split('Коротков Виталий Валерьевич',1); x['r'][0:1]=[['Коротков Виталий Валерьевич','b'],[b,'']]
    if x['t']=='t' and x['k']==555:      # табл. 2.4: лишняя графа-ступенька в сетке Word
        for r in x['rows']:
            for c in r:
                if c['c']==1: c['cs']=2
                elif c['c']>=2: c['c'],c['cs']=3,1
        for r in x['rows']:              # три графы вместо четырёх
            for c in r:
                if c['c']==1: c['cs']=1
                elif c['c']==3: c['c']=2
        x['w']=[x['w'][0],x['w'][1]+x['w'][2],x['w'][3]]
pickle.dump(LOG,open('fixlog.pkl','wb'))
i=[j for j,x in enumerate(M) if x['k']==1914][0]   # рисунок 18.1 – после следующего абзаца, чтобы не было пустоты
M[i:i+3]=[M[i+2],M[i],M[i+1]]
for x in M:
    if x['t']=='t' and x['k']>306 and not x['hdr'] and len(x['w'])>1: x['hdr']=2 if flat(x['rows'][1][0]['P'][0][0])=='1' and flat(x['rows'][1][1]['P'][0][0])=='2' else 1
pickle.dump((M,FN),open('model.pkl','wb'))
if __name__=='__main__':
    print(len(M),len(FN),collections.Counter(x.get('h') for x in M)); 
    for x in M:
        if x.get('h')=='g': print(x['k'],x['tx'][:80])
    print([ (i,''.join(t for t,_ in q)) for i in list(FN)[2:8] for q in FN[i]])
    print([ (i,''.join(t for t,_ in q)[:90]) for i in FN for q in FN[i] if re.search(r'сноск|прим\. \d|note \d|n\. \d',''.join(t for t,_ in q))][:10])
    print([x['tx'][:90] for x in M if x['t']=='p' and re.search(r'сноск',x['tx'])][:10])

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
        x[0]=re.sub(r'(?<=\b\d{4})-(?=\d{4}\b)','\u2013',x[0])
        x[0]=re.sub(r'(КТМ|ГК|КВВТ) (?=РФ)',lambda m:m[1]+nb,x[0]); x[0]=re.sub(r'(?i)\(lex maritima',lambda m:m[0].replace(' ',nb),x[0]); x[0]=re.sub(r'\bт\.(?=[пдек]\.)','т.'+nb,x[0]); x[0]=re.sub(r'\b([A-ZА-ЯЁ]\.)(?=[A-ZА-ЯЁ]\.)',lambda m:m[1]+nb,x[0]); x[0]=re.sub(r'(?<=гл\.\u00a0\d,) (?=\d)',nb,x[0])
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
        t=Table(e,d.part); rows=[]
        for tr in e.findall(qn('w:tr')):
            rows.append([(norm([y for p in tc.findall(qn('w:p')) for y in runs(p,d.part)+[[' ','']]]),int((tc.tcPr.find(qn('w:gridSpan')).get(qn('w:val'))) if tc.tcPr is not None and tc.tcPr.find(qn('w:gridSpan')) is not None else 1)) for tc in tr.findall(qn('w:tc'))])
        M.append(dict(k=k,t='t',rows=rows,w=[int(g.get(qn('w:w'))) for g in e.find(qn('w:tblGrid'))]))
for i in range(len(M)-1,0,-1):
    if M[i].get('h')=='g' and M[i-1].get('h')=='g' and not re.match('ГЛАВА|РАЗДЕЛ|ЗАКЛ|СПИСОК|СВЕД|ВВЕД|ПРЕД',M[i]['tx']):
        M[i-1]['r']=norm(M[i-1]['r']+[[' ','b']]+M[i]['r']); M[i-1]['tx']+=' '+M[i]['tx']; del M[i]
pickle.dump((M,FN),open('model.pkl','wb'))
if __name__=='__main__':
    print(len(M),len(FN),collections.Counter(x.get('h') for x in M)); 
    for x in M:
        if x.get('h')=='g': print(x['k'],x['tx'][:80])
    print([ (i,''.join(t for t,_ in q)) for i in list(FN)[2:8] for q in FN[i]])
    print([ (i,''.join(t for t,_ in q)[:90]) for i in FN for q in FN[i] if re.search(r'сноск|прим\. \d|note \d|n\. \d',''.join(t for t,_ in q))][:10])
    print([x['tx'][:90] for x in M if x['t']=='p' and re.search(r'сноск',x['tx'])][:10])

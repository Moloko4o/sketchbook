import pickle,re,glob
from pypdf import PdfReader
from docx import Document
from docx.shared import Pt,Mm
from docx.enum.section import WD_ORIENT
M,FN=pickle.load(open('model.pkl','rb')); L=pickle.load(open('fixlog.pkl','rb'))
n=lambda t:re.sub(r'[\W_]+','',t.replace('\u00ad','')).lower()
T=[n(p.extract_text() or '') for p in PdfReader('kniga/Morskoe_predprinimatelstvo.pdf').pages]
J=''.join(T); off=[0]
for t in T: off.append(off[-1]+len(t))
import bisect
def page(s,frm=0):
    s=n(s)
    for L_ in (60,35,20):
        i=J.find(s[:L_],off[min(frm,len(T))])
        if i>=0 and len(s[:L_])>8: return bisect.bisect_right(off,i)
    return None
tx=lambda R:''.join(t for t,f in R if f!='fn')
PG={}; last=9
for x in M:
    if x['k']<263: continue
    p=page((x['tx'] if x['t']=='p' else tx(x['rows'][min(x['hdr'],len(x['rows'])-1)][-1]['P'][0][0] if x['rows'][-1][-1]['P'] else '')),last-1)
    if p and p-last<8: last=p
    PG[str(x['k']) if x['t']=='p' else 'T%d'%x['n']]=last
    src=[x['r']] if x['t']=='p' else []
    for R in src:
        for t,f in R:
            if f=='fn': PG['^'+t]=next((q for q in [page(tx(FN[t][0]) if FN[t] else '',last-1)] if q and q-last<4),last)
    for t in x.get('notes',[]): PG['^'+t]=last
def lab(k):
    p=PG.get(k)
    if not p and k[0]=='T' and k[1:].isdigit():
        c=[int(q[1:]) for q in PG if q[0]=='T' and int(q[1:])<int(k[1:])]; p=PG['T%d'%max(c)] if c else None
    return ('с. %d'%p if p else '')+(', сноска' if k[0]=='^' else ', таблица' if k[0]=='T' else '')
d=Document(); s=d.sections[0]; s.page_width,s.page_height=Mm(210),Mm(297)
for a in('left_margin','right_margin','top_margin','bottom_margin'): setattr(s,a,Mm(18))
d.styles['Normal'].font.name='Cambria'; d.styles['Normal'].font.size=Pt(11)
for i,z in((1,16),(2,13)): h=d.styles['Heading %d'%i]; h.font.name='Cambria'; h.font.size=Pt(z)
d.add_heading('Морское предпринимательство: правки и вопросы автору',1)
d.add_paragraph('Страницы указаны по PDF книги. В правках – только явные опечатки, пунктуация и согласование. Спорные места не тронуты и собраны в вопросах.')
V=[]
for f in sorted(glob.glob('red2/vop*.md')):
    for l in open(f):
        l=l.strip().lstrip('- ').strip()
        if not l or '8.121' in l or '«статьёй 1771' in l: continue
        V.append(l)
old=open('out/Pravki_i_voprosy_avtoru.md').read().split('# Вопросы автору')[1]
O=[re.sub(r'^\d+\. |^- ','',l) for l in old.split('\n') if re.match(r'\d+\. |- ',l)]
def sub(l):
    def one(q):
        c=[w.strip() for w in re.split(r'[,/]| и ',q[1])]
        r=[]
        for w in c:
            w=w.strip('^[] ') if not w.startswith('^') else '^'+w.strip('^[] ')
            if w in PG or 'T' in w: r.append(lab(w) or w)
            elif w.isdigit() and int(w)<263: r.append('оборот титула')
            else: r.append(w)
        return ('('+'; '.join(dict.fromkeys(r))+')')
    l=re.sub(r'\[([\^T\d][^\]]*)\]',one,l); return re.sub(r'(?<![\w^])\^(\d+)',lambda q:lab('^'+q[1]) or 'сноска',l)
def subo(l):
    l=re.sub(r'Абзац[ыеа]? ([\d, и]+?)(?=[:.»)]| и сноск|, |$)',lambda q:'; '.join(dict.fromkeys(lab(w) if w in PG else 'титул и оборот' for w in re.findall(r'\d+',q[1]))),l)
    l=re.sub(r'\bабзац[еаы]* (\d+)',lambda q:'('+(lab(q[1]) or 'титул и оборот')+')',l)
    l=re.sub(r'Сноски (\d+)–(\d+)',lambda q:'Сноски на с. %s–%s'%(PG.get('^'+q[1]),PG.get('^'+q[2])),l)
    return re.sub(r'[Сс]носк[аеи] (\d+)(?!\d*–)',lambda q:lab('^'+q[1]) if '^'+q[1] in PG else q[0],l)
key=lambda t:int((re.search(r'(?i)с\. (\d+)',t) or [0,0])[1])
Q=[sub(l) for l in V]+[subo(l) for l in O]
Q+=['(%s) «в федеральной собственности, которое переходит юридическим и физическим лицам» – фраза не согласована. Имелось в виду право собственности?'%lab('557'),'(%s) «задержание судна государством портового контроля» – обычно «государством порта». Заменить термин?'%lab('1806'),'(%s) сноска пустая: в Word у неё нет текста. Пришлите текст или удалим знак сноски.'%lab('^280'),'(%s) «Практическая ценность такой квалификации не теоретическая» – противоречие в самой фразе. Как надо?'%lab('2215')]
Q=[q for q in Q if 'сноска пустая – ' not in q and 'какая формула верна' not in q and 'первыми названы Амелько' not in q]
Q+=['Титул и оборот: «Под редакцией» на титуле и «Под общей редакцией» на обороте. Какая формула верна?','Оборот титула: в описании первыми названы Амелько, Беляков, Годованик, но по алфавиту третий – Володин. Так и надо?']
Q=[re.sub(r'\(T(\d+)\)',lambda m:'('+(lab('T'+m[1]))+')',q) for q in Q]
Q=[q.replace('– потерян надстрочный индекс;','– в Word потерян надстрочный индекс, поставлено «XVIII.1»;') for q in Q]
Q=[q[:1].upper()+q[1:] for q in Q]
Q.sort(key=key)
d.add_heading('Вопросы автору (%d)'%len(Q),2)
for q in Q: d.add_paragraph(q,style='List Number')
E_=[l for l in L if l[0]=='ок']
rows=[]
for _,src,pl,a,b,w in E_: rows.append((PG.get(pl,0),lab(pl),a,b,w))
rows.append((PG['446'],lab('446'),'Lloyd&#x2019;s','Lloyd’s','код вместо апострофа')); rows.sort(key=lambda r:r[0])
d.add_heading('Внесённые правки (%d)'%len(rows),2)
t=d.add_table(rows=1,cols=4); t.style='Table Grid'; t.autofit=False; W=[24,56,56,38]
H=('Место','Было','Стало','Основание')
for c,v in zip(t.rows[0].cells,H): c.text=''; c.paragraphs[0].add_run(v).bold=True
from docx.oxml import OxmlElement
t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
for r in rows:
    cs=t.add_row().cells
    for c,v in zip(cs,r[1:]): c.text=v[:1].upper()+v[1:] if v is r[4] else v
for r in t.rows:
    for c,w in zip(r.cells,W):
        c.width=Mm(w)
        for p in c.paragraphs:
            for u in p.runs: u.font.size=Pt(9.5)
d.add_paragraph('')
d.add_paragraph('По всей книге: длинное тире заменено коротким, расставлены неразрывные пробелы, «т.п.» и «т.е.» набраны с пробелом. Таблица 2.2, разрезанная в Word на три части, собрана в одну с повтором шапки. Рисунок 18.1 стоит после следующего абзаца, чтобы не было пустоты на полосе. Сноски пронумерованы сквозно, 1–1155, как в Word; сноски из таблицы – № 50–54.')
d.save('kniga/Pravki_i_voprosy_avtoru.docx'); print(len(Q),len(rows)); print('\n'.join(Q[:6]+Q[60:70])); print([q for q in Q if not key(q)])

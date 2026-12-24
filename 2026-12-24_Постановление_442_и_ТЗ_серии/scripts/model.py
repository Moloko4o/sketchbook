import docx,re,pickle,json
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
A='{http://schemas.openxmlformats.org/drawingml/2006/main}'; R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
D=docx.Document('b.docx'); B=list(D.element.body); rel={k:v.target_ref.split('/')[-1] for k,v in D.part.rels.items() if 'image' in v.reltype}
NB='\u00a0'
def runs(p):
    o=[]
    for r in p.iter(W+'r'):
        v=r.find(W+'rPr/'+W+'vertAlign'); k={'subscript':'sub','superscript':'sup'}.get(v.get(W+'val') if v is not None else '','')
        for t in r:
            n=t.tag.split('}')[1]
            if n=='t': o.append([k,t.text or ''])
            elif n=='tab': o.append([k,' '])
            elif n=='br': o.append([k,' '])
            elif n=='drawing':
                b=t.find('.//'+A+'blip'); o.append(['f',rel[b.get(R+'embed')]])
    return o
def norm(o,cent=False,note=False,tail=False):
    """типографика: кавычки-ёлочки, короткое тире, неразрывные пробелы; слияние соседних фрагментов"""
    m=[]
    for k,t in o:
        if k!='f' and not t: continue
        if m and m[-1][0]==k and k!='f': m[-1][1]+=t
        else: m.append([k,t])
    prev=' '
    for x in m:
        if x[0]=='f': prev='x'; continue
        s=x[1]; r=''
        for i,c in enumerate(s):
            if c=='"':
                p=(r[-1] if r else prev)
                r+='«' if (p in ' («[–-/'+NB) else '»'
            else: r+=c
        s=re.sub(r' {2,}',' ',r)
        s=re.sub(r' «(?=[ ;.)]|$)','»',s)
        if s=='«.': s='».'
        s=re.sub(r'(\d{1,2}) (?=(?:январ|феврал|март|апрел|ма[йя]|июн|июл|август|сентябр|октябр|ноябр|декабр))',r'\1'+NB,s)
        s=s.replace('—','–').replace(' - ',' – '); s=re.sub(r'^- ','– ',s); s=re.sub(r' -$',' –',s)
        s=re.sub(r'\bN (?=[\dА-ЯA-Z_])','N'+NB,s); s=re.sub(r'(?<=\d) (?=г\.|гг\.|кВт|МВт|кВ\b|процент)',NB,s); s=re.sub(r'(?<![а-яА-Я.])(п|пп|ст|см|абз|пос|ул|подп|разд|прил)\. (?=[\dа-яА-ЯIVX])',r'\1.'+NB,s); s=re.sub(r'(?<=[а-я] )г\. (?=[А-Я])','г.'+NB,s)
        if not note or cent: s=re.sub(r'\bот (?=\d\d?[. \u00a0])','от'+NB,s)
        if note: s=re.sub(r'(\d{2}\.\d{2}\.\d{4}) N',r'\1'+NB+'N',s)
        if cent: s=re.sub(r'(?<![а-яА-Я])(в|на|по|и|с|к|о|об|от|за|из|для|при|не|или|В|На|По|И|С|К|О|Об|От|За|НА|ОТ|ИЛИ) ',r'\1'+NB,s)
        if x is m[-1] and tail and not cent: s=re.sub(r' (\S{1,4})$',NB+r'\1',s)
        s=re.sub(r' –',NB+'–',s)
        x[1]=s; prev=s[-1] if s else prev
    if m and m[0][0]!='f': m[0][1]=m[0][1].lstrip(' ')
    if m and m[-1][0]!='f': m[-1][1]=m[-1][1].rstrip()
    return [x for x in m if x[1]]
def T(o): return ''.join('' if k=='f' else t for k,t in o)
out=[]
def P(st,o,**k):
    if isinstance(o,str): o=[['',o]]
    o=norm(o,tail=True,note=st=='Скобки' or bool(re.search(r'тратил[аи]? силу',''.join(z[1] for z in o if z[0]!='f'))),cent=st in('Центр','Заголовок','Подзаголовок') or bool(k.get('center')))
    if o and st=='Основной текст!!!' and not k.get('right'): o=mark(o)
    if o: out.append(dict(t='p',st=st,r=o,**k))
def blank():
    if out and out[-1]['t']!='b' : out.append(dict(t='b'))
BODY,NOTE,HEAD,HEAD2,CEN,FN,TAB='Основной текст!!!','Скобки','Подзаголовок','Заголовок','Центр','Сноска+','Таблица'
isnote=lambda s: bool(re.match(r'^\((в ред|абзац|абз|п\.|пп\.|подп|раздел|разд|введен|прил|пункт|наимен.* в ред|сноск|таблиц)',s)) and bool(re.search(r'Постановлени|ред\.|введен',s)) and s.endswith(')')
def joinlines(idx): 
    o=[]
    for i in idx: 
        if o: o.append(['',' '])
        o+=runs(B[i])
    return o
tx=lambda i:''.join(t.text or '' for t in B[i].iter(W+'t'))
al=lambda i:(lambda j:j.get(W+'val') if j is not None else '-')(B[i].find(W+'pPr/'+W+'jc'))
isp=lambda i:B[i].tag==W+'p'
toc=[]; anchor=0
def head(st,o,toclevel=None,toctext=None,**k):
    P(st,o,keep=1,**k)
    if toclevel is not None:
        out[-1]['toc']=(toclevel,toctext or T(norm(o)))
# ---------------- таблицы
def cells(i):
    t=B[i]; g=[int(x.get(W+'w')) for x in t.iter(W+'gridCol')]; rows=[]
    for tr in t.findall(W+'tr'):
        c=0; row=[]
        gb=tr.find(W+'trPr/'+W+'gridBefore'); c+=int(gb.get(W+'val')) if gb is not None else 0
        for tc in tr.findall(W+'tc'):
            s=tc.find(W+'tcPr/'+W+'gridSpan'); s=int(s.get(W+'val')) if s is not None else 1
            v=tc.find(W+'tcPr/'+W+'vMerge'); v=None if v is None else (v.get(W+'val') or 'continue')
            ps=[]
            for p in tc.findall(W+'p'):
                o=norm(runs(p))
                if o:
                    j=p.find(W+'pPr/'+W+'jc'); ps.append((o,j.get(W+'val') if j is not None else 'both'))
            row.append(dict(c=c,s=s,v=v,p=ps,rs=1)); c+=s
        rows.append(row)
    for a,row in enumerate(rows):
        for ce in row:
            if ce['v']=='restart':
                b=a+1
                while b<len(rows) and any(x['c']==ce['c'] and x['v']=='continue' for x in rows[b]): ce['rs']+=1; b+=1
    rows=[[x for x in r if x['v']!='continue'] for r in rows]
    if i in(3721,3726) and rows[1][0]['c']==0 and not rows[1][0]['p']:
        rows[1].pop(0); rows[0][0]['rs']=2
    return g,rows
HOUR=set([3738,3754,3775,3778,3780,3796,3799,3801,6063,6084,6111,6117,6119,6138,6144,6146])
SYMF={}  # картинки-знаки в таблице 3588 -> текст
FD=pickle.load(open('formulas.pkl','rb'))
def table(i,hdr=1):
    g,rows=cells(i)
    # слить соседние абзацы ячейки, разорванные вручную
    for r in rows:
        for ce in r:
            for o,_ in ce['p']:
                for x in o:
                    if x[1]=='-': x[1]='–'
                    if x[0]=='f' and FD[x[1]]['txt'] in('≤','≥','<','>'): x[0]='';x[1]=FD[x[1]]['txt']
    out.append(dict(t='t',id=i,g=g,rows=rows,hdr=hdr,hour=i in HOUR))
CW=pickle.load(open('cambria_w.pkl','rb'))['Cambria']
def tw(t): return sum(CW.get('N' if False else c,CW.get(c.lower(),550)*1.1)*0.0107+0.0535 for c in t.replace(NB,' '))
def chlist(i):
    """голубая рамка из Word: «Список изменяющих документов» или примечание"""
    ps=[o for o in (norm(runs(p)) for p in B[i].iter(W+'p')) if o]
    s=[T(o) for o in ps]
    if s[0].startswith('КонсультантПлюс'):
        out.append(dict(t='fr',kind='note',txt=['Примечание.']+[T(norm([['',x]],tail=True)) for x in s[1:]])); return
    x=T(norm([['',' '.join(s[1:])]],cent=True))
    x=re.sub(r'(\d{4}) (?=N[ \u00a0])',r'\1'+NB,x); L=[]
    for w in x.split(' '):
        if L and tw(L[-1]+' '+w)<=298: L[-1]+=' '+w
        else: L.append(w)
    out.append(dict(t='fr',kind='list',txt=[s[0]]+L)); blank()
SB='bd'; DEF=[0]
def mark(o):
    """полужирные номера пунктов и определяемые термины – как в макете N 937"""
    t0=T(o)
    if o[0][0]!='': return o
    a=o[0][1]
    m=re.match(r'^\d+(?:\(\d+\))?(?:[ \u00a0]–[ \u00a0]\d+(?:\(\d+\))?)*\.(?=[ \u00a0])',a)
    if m: DEF[0]=0
    if re.search(r'(означа(ют|ет) следующее|[Оо]пределени\w* означа\w* следующее|означают:|понимаются:|используются следующие (основные )?понятия:?|следующие понятия:?)\s*:?$',t0): DEF[0]=1
    if not m and DEF[0] and a.startswith('«'):
        k=a.find('»'+NB+'–')
        if k>0: m=re.match(re.escape(a[:k+1]),a)
    if m: return [[SB,m.group()]]+([['',a[m.end():]]] if a[m.end():] else [])+o[1:]
    return o
# ---------------- моноширинные формы
def mono(a,b):
    """склейка вручную разорванных строк"""
    L=[];cur=None
    def flush():
        nonlocal cur
        if cur: L.append(cur); cur=None
    for i in range(a,b+1):
        s=tx(i)
        if not s.strip(): flush(); continue
        ind=len(s)-len(s.lstrip()); t=re.sub(r' +',' ',s.strip())
        if set(t)=={'-'}: flush(); L.append(['fnrule','']); continue
        if t.startswith('<'): flush(); cur=['fn',t]; continue
        roman=bool(re.match(r'^(I|II|III|IV|V|VI)\. ',t))
        if t=='ФОРМА': flush(); L.append(['h',t]); continue
        if roman: flush(); L.append(['h2',t]); continue
        if (cur and cur[0]=='c') or (ind>=5 and not re.match(r'^\d+\.',t) and not (cur and cur[0] in('p','fn'))) :
            if cur and cur[0]=='c': cur[1]+=' '+t
            else: cur=['c',t]
            continue
        if cur and cur[0]=='fn' : 
            if ind>=4: flush()
            else: cur[1]+=' '+t; continue
        if (ind in(2,4) and cur and not cur[1].endswith(('на','и','с','для','к'))) or re.match(r'^[а-я]\) ',t): flush()
        if cur: cur[1]+=' '+t
        else: cur=['p',t]
    flush()
    for k,t in L:
        t=t.strip()
        if k=='h': blank(); head(HEAD2,t)
        elif k=='h2': blank(); head(HEAD2,t)
        elif t=='».': P(BODY,t,right=1)
        elif k=='c' and t.strip('"')=='.': P(BODY,'».',right=1)
        elif k=='c': P(CEN,t,keep=1); blank()
        elif k=='fnrule': blank(); P(FN,'__________________',keep=1)
        elif k=='fn': P(FN,t); blank()
        elif t in('».','».'): P(BODY,'».',right=1)
        else: P(BODY,t)
def LN(*seg,st=BODY,**k):
    # строка бланка: t – текст, _ – линейка до позиции, s – пробел до позиции, c – текст по центру позиции (pt)
    plain=''.join(x[1] if x[0]=='t' else x[2] if x[0]=='c' else '' for x in seg)
    out.append(dict(t='p',st=st,r=[['',plain or ' ']],ln=list(seg),keep=1,**k))
FULL=317.4
def VG(): LN(('t','в '),('_',95),('s',103),('_',140),('t',' г.')); LN(('c',52,'(месяц)'),('c',121,'(год)'),st='сноска')
def caption(t): LN(('c',158.7,t),st='сноска')
# ---------------- проход по документу
MONO=[(3640,3657),(3661,3719),(3723,3724),(3728,3736),(3741,3752),(3756,3761),(3765,3773),(3783,3794),(3804,3809),(5917,5932),(5937,6042),(6047,6048),(6052,6061),(6065,6082),(6086,6096),(6100,6109),(6113,6115),(6123,6136),(6140,6142),(6150,6156),(6159,6159)]
ms={a:b for a,b in MONO}
SPEC={}
H1=dict()  # outline
def ol(i):
    o=B[i].find(W+'pPr/'+W+'outlineLvl'); return None if o is None else int(o.get(W+'val'))
i=1; N=len(B)
def rightblock(i):
    idx=[i]; j=i+1
    while isp(j) and al(j)=='end' and tx(j).strip(): idx.append(j); j+=1
    return idx,j
def centerblock(i):
    idx=[i]; j=i+1
    while isp(j) and al(j)=='center' and tx(j).strip() and not re.match(r'\((в ред|введен)',tx(j)): idx.append(j); j+=1
    return idx,j
def notehead(j):
    """центрованная помета (в ред.) сразу под заголовком"""
    k=j
    while isp(k) and not tx(k).strip(): k+=1
    if isp(k) and al(k)=='center' and tx(k).startswith('('):
        idx=[k]; k+=1
        while not T(norm(joinlines(idx))).endswith(')'): idx.append(k); k+=1
        P(NOTE,joinlines(idx),center=1,keep=1); return k
    return j
TITLES={69:(0,'Основные положения функционирования розничных рынков электрической энергии'),4265:(0,'Правила полного и (или) частичного ограничения режима потребления электрической энергии'),
 5001:(0,'Изменения, которые вносятся в акты Правительства Российской Федерации по вопросам функционирования розничных рынков электрической энергии'),
 3478:'Показатели финансового состояния гарантирующего поставщика (лица, участвующего в конкурсе на присвоение статуса гарантирующего поставщика)',
 3609:'Формы предоставления информации о потребителях электрической энергии (мощности)',
 3826:'Расчетные способы учета электрической энергии (мощности) на розничных рынках электрической энергии',
 3887:'Формулы расчета рейтинга организаций, подавших заявки на участие в конкурсе на присвоение статуса гарантирующего поставщика',
 3932:'Условия создания, функционирования и развития активных энергетических комплексов',
 4095:'Стандарт качества обслуживания потребителей электрической энергии гарантирующим поставщиком',
 4972:'Категории потребителей электрической энергии (мощности), ограничение режима потребления электрической энергии которых может привести к экономическим, экологическим, социальным последствиям',
 6169:'Перечень утративших силу актов Правительства Российской Федерации'}
applabel=None
while i<N:
    e=B[i]
    if e.tag==W+'sectPr': break
    if e.tag==W+'tbl':
        first=T(norm(runs(e)))
        if len(e.findall(W+'tr'))==1 and ('Список изменяющих' in first or 'КонсультантПлюс' in first): chlist(i)
        elif 4035<=i<=4083:
            c=lambda i:[' '.join(T(o) for o,_ in x['p']) for r in cells(i)[1] for x in r]
            if i==4035: blank(); head(HEAD,'АКТ'); head(HEAD,'приема-передачи в эксплуатацию приборов учета'); P(CEN,'«__» _______________ 20__ г. N _____'); blank()
            elif i==4037: P(BODY,'Дата и время проведения передачи в эксплуатацию: «__» ___________ 20__ г. «__» часов «__» минут')
            elif i==4039:
                LN(('s',14.17),('t','Согласно настоящему акту '),('_',FULL)); LN(('c',232,'(наименование застройщика, ИНН)'),st='сноска'); LN(('_',FULL)); caption('(фамилия, имя, отчество, должность представителя застройщика)')
            elif i==4041:
                x=c(i); assert x[0]=='передал, а',x
                LN(('t','передал, а '),('_',FULL)); LN(('_',FULL)); caption(x[3]); LN(('_',FULL)); caption(x[5]); P(BODY,x[6],noind=1); 
            elif i in(4081,4083):
                x=c(i); blank(); P(BODY,x[0],noind=1,keep=1); LN(('_',100),('t',' / '),('_',300),('t',' /')); LN(('c',50,'(подпись)'),('c',206,'(ф.и.о. представителя)'),st='сноска')
            elif i in(4043,4047,4051,4055,4059,4063,4067,4071,4075,4079):
                blank()
                for p in cells(i)[1][0][0]['p']: P(BODY if p[1]!='center' else CEN,p[0],keep=1)
            else: table(i,hdr=1 if i in(4049,4057,4065,4073,4077) else 0)
        else: table(i,hdr={3659:2,3721:2,3726:2,3738:2,3754:2,3775:2,3778:2,3780:2,3796:2,3799:2,3801:2,6063:2,6084:2,6111:2,6117:2,6119:2,6138:2,6144:2,6146:2,5934:2,6044:2,6050:2,6098:3,6158:2,3781:0,3802:0,6148:0,3763:2,3811:2}.get(i,1))
        i+=1; continue
    if e.tag!=W+'p': i+=1; continue
    s=tx(i); im=e.findall('.//'+W+'drawing')
    if i in ms: 
        if i==3640:
            blank(); head(HEAD,'ФОРМА'); head(HEAD,'публикации значений конечных регулируемых цен на электрическую энергию (мощность) и составляющих конечных регулируемых цен на электрическую энергию (мощность)'); blank()
            P(BODY,'Предельные уровни регулируемых цен на электрическую энергию (мощность), поставляемую потребителям (покупателям)'); LN(('_',FULL)); caption('(наименование гарантирующего поставщика (энергосбытовой, энергоснабжающей организации)'); VG()
            mono(3653,3657)
        elif i==5917:
            blank(); head(HEAD,'ФОРМА'); head(HEAD,'публикации данных о предельных уровнях нерегулируемых цен на электрическую энергию (мощность) и составляющих предельных уровней нерегулируемых цен на электрическую энергию (мощность)'); blank()
            P(BODY,'Предельные уровни нерегулируемых цен на электрическую энергию (мощность), поставляемую потребителям (покупателям)'); LN(('_',FULL)); caption('(наименование гарантирующего поставщика)'); VG()
            mono(5928,5932)
        else: mono(i,ms[i])
        i=ms[i]+1; continue
    if not s.strip() and not im: i+=1; continue
    if i==2: head(HEAD2,s); blank(); i+=1; continue
    if i==4: head(HEAD2,s); i+=1; continue
    if i==5: head(HEAD2,s); blank(); i+=1; continue
    if i==7: head(HEAD,joinlines(range(7,11))); blank(); i=11; continue
    if al(i)=='end' and not im:
        idx,j=rightblock(i)
        if i==55:
            blank()
            for k in idx: P(BODY,runs(B[k]),right=1,keep=1)
            i=j; continue
        if i in(3582,3590,3612,3622): 
            blank(); P(BODY,runs(e),right=1,keep=1); i+=1; continue
        if i==4033: P(BODY,s,right=1); i=j; continue
        br=True
        lab=T(norm(joinlines([i])))
        for n,k in enumerate(idx): P(BODY,runs(B[k]),right=1,keep=1,**({'newpage':1} if n==0 and br else {}))
        if lab.startswith('Приложение') and i!=5908: applabel=(lab,out[-len(idx)])
        blank(); i=j
        if i<4000 and applabel and applabel[0].endswith('2(1)'): applabel[1]['toc']=(1,'Приложение N'+NB+'2(1). Форма публикации значений конечных регулируемых цен на электрическую энергию (мощность) и составляющих конечных регулируемых цен на электрическую энергию (мощность)'); applabel=None
        if applabel and applabel[0].endswith('N'+NB+'6'): applabel[1]['toc']=(1,'Приложение N'+NB+'6. Акт приема-передачи в эксплуатацию приборов учета (форма)'); applabel=None
        continue
    if al(i)=='center' and im:
        blank(); o=norm(runs(e)); P(CEN,runs(e),formula=1); blank(); i+=1; continue
    if al(i)=='center':
        if i==3839: blank(); P(CEN,runs(e),formula=1); blank(); i+=1; continue
        if i in TITLES:
            idx,j=centerblock(i); blank()
            head(HEAD,runs(B[i])); 
            if len(idx)>1: head(HEAD,joinlines(idx[1:]))
            t=TITLES[i]
            if isinstance(t,tuple): out[-1]['toc']=t
            else:
                lab,el=applabel; lvl=1 if i!=6169 else 0
                el['toc']=(lvl,(lab if i!=6169 else 'Приложение')+'. '+t); applabel=None
            j2=notehead(j); blank(); i=j2; continue
        idx,j=centerblock(i); o=ol(i)
        if o==1:
            blank(); t=T(norm(joinlines(idx))); head(HEAD,joinlines(idx),1); i=notehead(j); blank(); continue
        if o==2: blank(); head(HEAD2,joinlines(idx)); i=notehead(j); blank(); continue
        if i in(3584,3592): head(HEAD2,joinlines(idx)); blank(); i=j; continue
        if i in(3614,3624): head(HEAD2,joinlines(idx)); blank(); i=j; continue
        print('центр?',i,s[:80]); P(CEN,joinlines(idx)); i=j; continue
    if set(s.strip())=={'-'}: P(FN,'__________________',keep=1); i+=1; continue
    if re.match(r'<[\d*]+>',s.strip()): P(FN,runs(e)); i+=1; continue
    if isnote(s.strip()): P(NOTE,runs(e)); i+=1; continue
    P(BODY,runs(e),**({'keep':1} if s.strip()=='где:' else {})); i+=1
while out[-1]['t']=='b': out.pop()
# слияние двойных пустых; пустая строка перед таблицей и после
res=[]
for n,x in enumerate(out):
    if x['t'] in('t','fr'):
        if res and res[-1]['t']!='b': res.append(dict(t='b'))
        res.append(x)
        if n+1<len(out) and out[n+1]['t']!='b': res.append(dict(t='b'))
    elif x['t']=='b' and (not res or res[-1]['t']=='b'): continue
    else: res.append(x)
P_=[x for x in res if x['t']!='b']
for n,x in enumerate(P_):
    if x.get('formula') and n and not P_[n-1].get('formula'):
        k=n-1
        while P_[k]['t']=='p' and P_[k]['st']=='Скобки' and k: P_[k]['keep']=1; k-=1
        if P_[k]['t']=='p': P_[k]['keep']=1
    if x['t']=='p' and T(x['r']).startswith('Председатель Правительства') and x.get('right'): P_[n-1]['keep']=1
pickle.dump(res,open('model.pkl','wb'))
if __name__=='__main__':
    from collections import Counter
    print(len(res),Counter(x.get('st',x['t']) for x in res))
    for x in res:
        if x.get('toc'): print(x['toc'])
    print(sum(len(T(x['r'])) for x in res if x['t']=='p'))
    print([T(x['r'])[:90] for x in res if x['t']=='p' and x['st']==BODY and T(x['r']).startswith('(')][:40])
    with open('model.txt','w') as f:
        for x in res:
            f.write('['+x.get('st',x['t'])+'] '+(''.join('{F}' if k=='f' else t for k,t in x['r']) if x['t']=='p' else str(x.get('id','')))+'\n')

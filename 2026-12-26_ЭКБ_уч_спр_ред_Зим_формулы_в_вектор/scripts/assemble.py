from vmlr import *
import shutil,zipfile,csv,sys
X='/home/claude/w2/x'; R='/home/claude/w2'; NAME=f'{R}/ЭКБ_уч_спр_ред_Зим_формулы_в_векторе.docx'
for d in('emf','pdf'): shutil.rmtree(f'{R}/{d}',ignore_errors=True); os.makedirs(f'{R}/{d}')
t=etree.parse(f'{X}/word/document.xml',etree.XMLParser(huge_tree=True)); root=t.getroot(); body=root[0]
ms=list(root.iter(M+'oMath'))
SCH={3:'1_2',7:'1_6',8:'1_7',9:'1_8_1_9',14:'2_1',16:'2_2',25:'2_6',27:'3_1',28:'3_2',29:'3_3',188:'3_133'}
CUTS={33:[32],857:[13,25,37,49,63]}
WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing';A='http://schemas.openxmlformats.org/drawingml/2006/main';PIC='http://schemas.openxmlformats.org/drawingml/2006/picture'
RN='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
pid=[max([int(e.get('id')) for e in root.iter('{%s}docPr'%WP)]+[0])+1000]; rels=[];index=[]
VT={q.get('id'):q for q in root.iter(V+'shapetype')}; PI=list(root.iter(W+'pict',W+'object'))
def pic(nm,w,h,dep,sz,descr):
    pid[0]+=1; rid=f'rIdF{pid[0]}'; rels.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{nm}.emf"/>')
    cx,cy=round(w*12700),round(h*12700); d=esc(descr).replace('"','&quot;')
    s=f'''<w:r xmlns:w="{W[1:-1]}" xmlns:r="{RN}" xmlns:wp="{WP}" xmlns:a="{A}" xmlns:pic="{PIC}"><w:rPr><w:noProof/><w:position w:val="{-round(dep*2)}"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{pid[0]}" name="{nm}" descr="{d}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="{PIC}"><pic:pic><pic:nvPicPr><pic:cNvPr id="{pid[0]}" name="{nm}.emf"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'''
    return etree.fromstring(s)
def jcset(p,val):
    pp=p.find(W+'pPr')
    if pp is None: pp=etree.Element(W+'pPr'); p.insert(0,pp)
    j=pp.find(W+'jc')
    if j is None:
        j=etree.Element(W+'jc'); after=[W+k for k in('textDirection','textAlignment','textboxTightWrap','outlineLvl','divId','cnfStyle','rPr','sectPr','pPrChange')]
        pos=next((n for n,c in enumerate(pp) if c.tag in after),len(pp)); pp.insert(pos,j)
    j.set(W+'val',val)
    i=pp.find(W+'ind')
    if i is not None:
        for k in('firstLine','hanging','firstLineChars','hangingChars'):
            if i.get(W+k): del i.attrib[W+k]
        if int(i.get(W+'left') or 0)<0: i.set(W+'left','0')
        # отступ первой строки мог прийти из стиля
        i.set(W+'firstLine','0')
nspace=0; tight={}
for i,m in enumerate(ms,1):
    par=m.getparent(); disp=par.tag==M+'oMathPara'; host=par if disp else m
    new=[]
    for r in m.iter(M+'r'):          # привязанные рисунки (Рис. 3.52, 3.54) внутри формулы – вынести целыми
        for q in r.findall(W+'pict'):
            wr=etree.Element(W+'r'); rp=r.find(W+'rPr')
            if rp is not None: wr.append(copy.deepcopy(rp))
            wr.append(copy.deepcopy(q)); new.append(wr)
    sz=round(size(m)*2)
    if txt(m).strip():
        for a in make(i,m,CUTS.get(i,())): 
            new.append(pic(*a,sz,txt(m))); index.append([a[0],round(a[1],2),round(a[2],2),a[3],size(m),txt(m)])
    elif txt(m):
        nspace+=1
        wr=etree.Element(W+'r'); rp=etree.SubElement(wr,W+'rPr'); etree.SubElement(rp,W+'sz').set(W+'val',str(sz)); e=etree.SubElement(wr,W+'t'); e.text=' '; e.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); new.append(wr)
    if txt(m).strip() and i not in CUTS:
        wmax=int(new[-1].find('.//{%s}extent'%WP).get('cx'))/12700; kk,cw=container(m)
        if kk=='cell' and wmax>cw-.3:      # узкая ячейка: убавить её боковые поля, формулу не трогать
            tc=next(a for a in m.iterancestors() if a.tag==W+'tc'); tight[tc]=max(tight.get(tc,0),wmax)
    if disp:
        j=par.find(M+'oMathParaPr/'+M+'jc'); jv=j.get(M+'val') if j is not None else 'center'
        jcset(par.getparent(),{'left':'left','right':'right'}.get(jv,'center'))
    g=host.getparent(); at=g.index(host); assert not (host.tail or '').strip()
    g.remove(host)
    for k,e in enumerate(new): g.insert(at+k,e)
for tc,w in tight.items():
    pr=tc.find(W+'tcPr'); full=int(pr.find(W+'tcW').get(W+'w'))/20; mg=max(0,int((full-w)/2*20)-2)
    old=pr.find(W+'tcMar')
    if old is not None: pr.remove(old)
    e=etree.Element(W+'tcMar')
    for k in('left','right'): q=etree.SubElement(e,W+k); q.set(W+'w',str(mg)); q.set(W+'type','dxa')
    pos=next((n for n,c in enumerate(pr) if c.tag in[W+k for k in('textDirection','tcFitText','vAlign','hideMark')]),len(pr)); pr.insert(pos,e)
print('ячеек с убавленными полями',len(tight))
# ---------- схемы, нарисованные фигурами Word
def shiftcap(p,l,r,before):
    p=copy.deepcopy(p); pp=p.find(W+'pPr'); e=eff(p)
    ind=e.find(W+'ind'); sp=e.find(W+'spacing')
    for tag,vals in ((W+'ind',{'left':round((float(ind.get(W+'left') or 0) if ind is not None else 0)+l*20),'right':round((float(ind.get(W+'right') or 0) if ind is not None else 0)+r*20)}),(W+'spacing',{'before':round(before*20)})):
        q=pp.find(tag)
        if q is None:
            q=etree.Element(tag); order=[W+k for k in('pStyle','keepNext','keepLines','pageBreakBefore','framePr','widowControl','numPr','suppressLineNumbers','pBdr','shd','tabs','suppressAutoHyphens','kinsoku','wordWrap','overflowPunct','topLinePunct','autoSpaceDE','autoSpaceDN','bidi','adjustRightInd','snapToGrid','spacing','ind')]
            pos=len([c for c in pp if c.tag in order[:order.index(tag)]]); pp.insert(pos,q)
        for k,v in vals.items(): q.set(W+k,str(v))
    return p
for n,nm in SCH.items():
    pc=PI[n]; O,w_,h_,x0,y0,caps,g=scheme(pc,VT,{27:{'(nUКВ)':-1.6},28:{'Многоканальные':4.5},29:{'t':7}}.get(n,{})); nm='shema_ris_'+nm
    write_emf(O,w_,h_,f'{R}/emf/{nm}.emf'); write_pdf(O,w_,h_,f'{R}/pdf/{nm}.pdf')
    st=sty(g); gw=num(st['width']); W2=max(gw,w_)
    ml=num(st.get('margin-left','0'))+x0; mt=num(st.get('margin-top','0'))+y0
    st2=re.sub(r'margin-left:[^;]+',f'margin-left:{ml:.2f}pt',g.get('style')); st2=re.sub(r'margin-top:[^;]+',f'margin-top:{mt:.2f}pt',st2); st2=re.sub(r'(^|;)width:[^;]+',r'\1width:%.2fpt'%W2,st2)
    st2=re.sub(r'z-index:-\d+','z-index:251500000',st2)
    new=etree.Element(W+'pict')
    for q in pc.iter(V+'shapetype'): new.append(copy.deepcopy(q))
    sh=etree.SubElement(new,V+'shape'); sh.set('id',g.get('id')); sh.set('type','#_x0000_t202'); sh.set('style',st2); sh.set('filled','f'); sh.set('stroked','f')
    tb=etree.SubElement(sh,V+'textbox'); tb.set('style','mso-fit-shape-to-text:t'); tb.set('inset','0,0,0,0'); tx=etree.SubElement(tb,W+'txbxContent')
    p0=etree.SubElement(tx,W+'p'); p0.append(etree.fromstring(f'<w:pPr xmlns:w="{W[1:-1]}"><w:keepNext/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/><w:ind w:left="0" w:right="0" w:firstLine="0"/><w:jc w:val="left"/></w:pPr>'))
    p0.append(pic(nm,w_,h_,0,16,'Схема: рис. '+SCH[n].replace('_','.'))); p0[-1].find(W+'rPr').remove(p0[-1].find(W+'rPr/'+W+'position'))
    cap_text=[]
    if len(caps)==1:
        cx,cy,cw_,ps,ins=caps[0]
        for k,p in enumerate(ps): tx.append(shiftcap(p,max(0,cx-x0+ins[0]),max(0,W2-(cx-x0+cw_)),max(0,cy-y0-h_) if k==0 else 0))
    else:
        caps.sort(key=lambda c:c[0]); a=round((caps[1][0]-x0)*20); b=round(W2*20)-a
        tl=etree.fromstring(f'<w:tbl xmlns:w="{W[1:-1]}"><w:tblPr><w:tblW w:w="{a+b}" w:type="dxa"/><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="0" w:type="dxa"/><w:right w:w="0" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="{a}"/><w:gridCol w:w="{b}"/></w:tblGrid><w:tr>'+''.join(f'<w:tc><w:tcPr><w:tcW w:w="{z}" w:type="dxa"/></w:tcPr></w:tc>' for z in(a,b))+'</w:tr></w:tbl>')
        for tc,c in zip(tl.iter(W+'tc'),caps):
            for k,p in enumerate(c[3]): tc.append(shiftcap(p,c[4][0] if c is not caps[0] else max(0,c[0]-x0)+c[4][0],0,0))
        tx.append(tl); tx.append(etree.fromstring(f'<w:p xmlns:w="{W[1:-1]}"><w:pPr><w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/></w:pPr></w:p>'))
    for q in g:
        if q.tag.endswith('}wrap'): sh.append(copy.deepcopy(q))
    pc.getparent().replace(pc,new)
# надписи с таблицами, где строки формул не помещались: рамка растёт по содержимому
for pc in root.iter(W+'pict'):
    s_=''.join(q.text or '' for q in pc.iter(W+'t'))
    if re.match(r'\s*Таблица 3\.(22|24|25|61|65)\.',s_):
        for q in pc.findall(V+'shape'):
            tb=q.find(V+'textbox'); tb.set('style',(tb.get('style') or '')+';mso-fit-shape-to-text:t'); print('рамка',s_[:14])
# ---------- приложение
def P(text,sz=18,left=0,jc='left',before=0,after=0,first=0,keep=False,bold=False,bdr='',right=0):
    runs=''
    for n,s in enumerate(re.split(r'\^(\d)',text)):
        if s: runs+=f'<w:r><w:rPr>{"<w:b/>" if bold else ""}<w:color w:val="000000"/><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/>{"<w:vertAlign w:val=%ssuperscript%s/>"%(chr(34),chr(34)) if n%2 else ""}</w:rPr><w:t xml:space="preserve">{esc(s)}</w:t></w:r>'
    return f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}{bdr}<w:spacing w:before="{before}" w:after="{after}" w:line="{round(sz*10*1.11) if sz>10 else 60}" w:lineRule="exact"/><w:ind w:left="{left}" w:right="{right}" w:firstLine="{first}"/><w:jc w:val="{jc}"/><w:rPr><w:sz w:val="{sz}"/><w:szCs w:val="{sz}"/></w:rPr></w:pPr>{runs}</w:p>'
def table():
    C=(5250,1130); rows=[]
    bd=lambda **k:'<w:tcBorders>'+''.join(f'<w:{s} w:val="{"single" if k.get(s) else "nil"}"'+(f' w:sz="{k[s]}" w:space="0" w:color="000000"' if k.get(s) else '')+'/>' for s in('top','left','bottom','right'))+'</w:tcBorders>'
    def tr(a,b,pr='',va='top',**k):
        return f'<w:tr><w:trPr><w:cantSplit/>{pr}</w:trPr><w:tc><w:tcPr><w:tcW w:w="{C[0]}" w:type="dxa"/>{bd(right=4,**k)}<w:vAlign w:val="{va}"/></w:tcPr>{a}</w:tc><w:tc><w:tcPr><w:tcW w:w="{C[1]}" w:type="dxa"/>{bd(left=4,**k)}<w:vAlign w:val="{va}"/></w:tcPr>{b}</w:tc></w:tr>'
    rows.append(tr(P('Подгруппа и вид микросхем',jc='center',before=50,after=50),P('Обозначе\u00adние',jc='center',before=50,after=50),'<w:tblHeader/>','center',top=8,bottom=8))
    notes=[]; L=[l.rstrip('\n').split('\t') for l in open(f'{R}/h1/table.tsv',encoding='utf8')]
    body_=[l for l in L if l[1]!='N']; notes=[l[2] for l in L if l[1]=='N']
    for n,(_,ty,s,*c) in enumerate(body_):
        s=s.replace('—','–'); c=c[0] if c else ''
        if ty=='G': rows.append(tr(P(s,before=50 if n else 80,keep=True),P('',before=50,keep=True)))
        else: rows.append(tr(P(s,left=340,jc='left',keep=n==len(body_)-1),P(c,jc='center',keep=n==len(body_)-1)))
    line='<w:pBdr><w:top w:val="single" w:sz="4" w:space="3" w:color="000000"/></w:pBdr>'
    nt=P('',sz=6,bdr=line,right=4900,before=60)+''.join(P((x if x.startswith('^') else f'^{k} {x}').replace('—','–'),sz=16,left=0,first=340,jc='both',after=0) for k,x in enumerate(notes,1))
    rows.append(f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{sum(C)}" w:type="dxa"/><w:gridSpan w:val="2"/>{bd(bottom=8)}</w:tcPr>{nt}</w:tc></w:tr>')
    x=f'<w:tbl xmlns:w="{W[1:-1]}"><w:tblPr><w:tblW w:w="{sum(C)}" w:type="dxa"/><w:jc w:val="center"/><w:tblLayout w:type="fixed"/><w:tblCellMar><w:left w:w="70" w:type="dxa"/><w:right w:w="70" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="{C[0]}"/><w:gridCol w:w="{C[1]}"/></w:tblGrid>{"".join(rows)}</w:tbl>'
    return etree.fromstring(x)
ch=list(body); k=ch[2231]
assert ''.join(x.text or '' for x in k.iter(W+'t')).strip()=='Таблица буквенного бозначения ИМС'
for r in k.findall(W+'r'):
    if r.find(W+'drawing') is not None: k.remove(r)
k.addnext(table())
for n in (2232,2233,2234,2235): 
    assert not txt(ch[n]) and not ''.join(x.text or '' for x in ch[n].iter(W+'t')); 
    print(n,[e.get(W+'type') for e in ch[n].iter(W+'br')]); body.remove(ch[n])
h=next(p for p in ch[2236:] if ''.join(x.text or '' for x in p.iter(W+'t')).strip()); assert 'БИБЛИОГРАФ' in ''.join(x.text or '' for x in h.iter(W+'t')).upper()
print(etree.tostring(h.find(W+'pPr')).decode()[-300:])
for p in ch[2236:ch.index(h)]:      # пустые абзацы между приложением и списком давали чистую полосу
    assert p.tag==W+'p' and not list(p.iter(W+'sectPr',W+'drawing',W+'pict')) and not ''.join(x.text or '' for x in p.iter(W+'t')).strip(),etree.tostring(p)
    print('пустой абзац убран',[e.get(W+'type') for e in p.iter(W+'br')]); body.remove(p)
if h.find(W+'pPr/'+W+'pageBreakBefore') is None:
    pp=h.find(W+'pPr'); q=[c for c in pp if c.tag in(W+'pStyle',W+'keepNext',W+'keepLines')]; pp.insert(len(q),etree.Element(W+'pageBreakBefore'))
# ---------- запись
xml=etree.tostring(t,xml_declaration=True,encoding='UTF-8',standalone=True)
assert b'<m:oMath' not in xml
rl=open(f'{X}/word/_rels/document.xml.rels',encoding='utf8').read().replace('</Relationships>',''.join(rels)+'</Relationships>')
ct=open(f'{X}/[Content_Types].xml',encoding='utf8').read(); assert 'Extension="emf"' in ct
with zipfile.ZipFile(f'{R}/orig.docx') as src, zipfile.ZipFile(NAME,'w',zipfile.ZIP_DEFLATED) as z:
    for it in src.infolist():
        if it.filename.endswith('/'): continue
        d=src.read(it.filename)
        if it.filename=='word/document.xml': d=xml
        if it.filename=='word/_rels/document.xml.rels': d=rl.encode()
        z.writestr(it.filename,d)
    for f in sorted(os.listdir(f'{R}/emf')): z.write(f'{R}/emf/{f}',f'word/media/{f}')
json.dump(index,open(f'{R}/index.json','w'),ensure_ascii=False)
print('картинок',len(index),'пробелов',nspace)

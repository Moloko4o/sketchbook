# -*- coding: utf-8 -*-
import re,os,shutil,json,zipfile,sys
from xml.sax.saxutils import escape
from mktex import *; import front
SRC='torm'; D='idml'; shutil.rmtree(D,ignore_errors=True); shutil.copytree(SRC,D)
PG=json.load(open('pages.json')); S0=next(v for k,v in PG.items() if k.startswith('РАЗДЕЛIТЕОР'))
MMU=72/25.4; PW=190*MMU; PH=270*MMU; TW=153*MMU; FHH=233*MMU; IN=20*MMU; OUT=17*MMU; TOP=15*MMU
NAME='Морское предпринимательство 2027'; ITOGO=int(sys.argv[1]); ONE=len(sys.argv)>2; FNN=[]   # ONE – одна цепочка с автоматической нумерацией сносок
NOC='CharacterStyle/$ID/[No character style]'; BODY='Основной ЭТОТ'
num=lambda v:('%.4f'%v).rstrip('0').rstrip('.')
HD='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
PK='xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0"'
rd=lambda p:open(D+'/'+p,encoding='utf8').read()
def wr(p,t): open(D+'/'+p,'w',encoding='utf8').write(t)
# ---------- текст
def csr(inner,f='',lang=None,**a):
    st={'b':'Bold','i':'Italic','bi':'Bold Italic'}.get(f.replace('s',''))
    if st: a['FontStyle']=st
    if 's' in f: a['Position']='Superscript'
    if lang: a['AppliedLanguage']='$ID/English: USA'
    lead=a.pop('Leading',None)
    return '<CharacterStyleRange AppliedCharacterStyle="%s"%s>%s%s</CharacterStyleRange>'%(NOC,''.join(' %s="%s"'%k for k in a.items()),'<Properties><Leading type="unit">%s</Leading></Properties>'%num(lead) if lead else '',inner)
LAT=re.compile(r"[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ’'&.,:;()/ \u00a0\-\u2013\u2011«»\d]{12,}")
def text(t,f,a):
    o='';p=0
    for m in LAT.finditer(t):
        if len(re.findall('[A-Za-z]{5,}',m[0]))<2: continue
        if m.start()>p: o+=csr('<Content>%s</Content>'%escape(t[p:m.start()]),f,**a)
        o+=csr('<Content>%s</Content>'%escape(m[0]),f,'en',**a); p=m.end()
    if p<len(t): o+=csr('<Content>%s</Content>'%escape(t[p:]),f,**a)
    return o
BR='<Br />'
HID='CharacterStyle/Сноска автономер (скрыт)'; NUM='CharacterStyle/Номер сноски'
def cs_(st,t): return '<CharacterStyleRange AppliedCharacterStyle="%s"><Content>%s</Content></CharacterStyleRange>'%(st,t)
def fnote(i):
    ps=FN[i] or [[]]; o=''
    for j,p in enumerate(ps):
        pre=(csr('<Content><?ACE 4?></Content>',Position='Superscript') if ONE else cs_(HID,'<?ACE 4?>')+cs_(NUM,str(len(FNN)+1)))+csr('<Content> </Content>') if j==0 else ''
        o+='<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/сноска">%s%s</ParagraphStyleRange>'%(pre+runs(p,{}),csr(BR) if j+1<len(ps) else '')
    FNN.append(i)
    if ONE: return csr('<Footnote>%s</Footnote>'%o,Position='Superscript')
    return '<CharacterStyleRange AppliedCharacterStyle="%s"><Footnote>%s</Footnote></CharacterStyleRange>'%(HID,o)+cs_(NUM,str(len(FNN)))
def runs(R,a):
    o=''
    for t,f in R:
        if f=='fn': o+=fnote(t); continue
        for q in re.split('([\u3400-\u9fff]+)',t):
            if not q: continue
            if '\u3400'<=q[0]<='\u9fff': o+='<CharacterStyleRange AppliedCharacterStyle="%s" FontStyle="Regular"><Properties><AppliedFont type="string">SimSun</AppliedFont></Properties><Content>%s</Content></CharacterStyleRange>'%(NOC,q)
            else: o+=text(q,f,a)
    return o
def psr(st,inner,props='',**a):
    return '<ParagraphStyleRange AppliedParagraphStyle="ParagraphStyle/%s"%s>%s%s</ParagraphStyleRange>'%(st,''.join(' %s="%s"'%k for k in a.items()),'<Properties>%s</Properties>'%props if props else '',inner)
def story(sid,body):
    return HD+'<idPkg:Story %s>\n<Story Self="%s" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n"><StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection" /><InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false" />%s</Story>\n</idPkg:Story>\n'%(PK,sid,body)
EMP=lambda k:psr(BODY,csr(BR),KeepWithNext=str(k))
nt=[0]
def table(x):
    nt[0]+=1; T='u7%04x'%nt[0]; ab=x['k']<306; rows=x['rows']; w=widths(x) if not ab else [v*TW/sum(x['w']) for v in x['w']]; hd=x['hdr'] if x['hdr']<len(rows) else 0
    i4=(0.75,0,0.75,0) if ab else (3,4,3,4)
    ins='TextTopInset="%s" TextLeftInset="%s" TextBottomInset="%s" TextRightInset="%s" ClipContentToTextCell="false"'%i4
    L=['<Table Self="%s" HeaderRowCount="%d" FooterRowCount="0" TextTopInset="4" TextLeftInset="4" TextBottomInset="4" TextRightInset="4" ClipContentToTextCell="false" BodyRowCount="%d" ColumnCount="%d" AppliedTableStyle="TableStyle/$ID/[No table style]" TableDirection="LeftToRightDirection">'%(T,hd,len(rows)-hd,len(w))]
    L+=['<Row Self="%sRow%d" Name="%d" %s SingleRowHeight="16" MinimumHeight="3" AutoGrow="true" />'%(T,i,i,ins) for i in range(len(rows))]
    L+=['<Column Self="%sColumn%d" Name="%d" %s SingleColumnWidth="%.4f" />'%(T,i,i,ins,v) for i,v in enumerate(w)]
    if ab: e=''.join(' %sEdgeStrokeWeight="0"'%q for q in('Left','Right','Top','Bottom'))
    else: e=''.join(' %sEdgeStrokeWeight="0.5" %sEdgeStrokeColor="Color/Black" %sEdgeStrokeType="StrokeStyle/$ID/Solid" %sEdgeStrokeTint="100"'%((q,)*4) for q in('Left','Right','Top','Bottom'))
    n=0
    for i,r in enumerate(rows):
        for c in r:
            P=[]
            for j,(R,jc) in enumerate(c['P'] or [([],'')]):
                al='CenterAlign' if (jc=='center' or i<hd) and not ab else 'LeftJustified' if ab and c['c']==1 else 'LeftAlign'
                P.append(psr('Таблица',(runs(R,{}) or csr(''))+(csr(BR) if j+1<len(c['P']) else ''),FirstLineIndent='0',Justification=al))
            ic=ins.replace('TextRightInset="0"','TextRightInset="8"') if ab and c['c']==0 else ins
            L.append('<Cell Self="%si%d" Name="%d:%d" RowSpan="%d" ColumnSpan="%d" CellType="TextTypeCell" %s AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0"%s VerticalJustification="%s">%s</Cell>'%(T,n,c['c'],i,c['rs'],c['cs'],ic,e,'CenterAlign' if i<hd else 'TopAlign',''.join(P))); n+=1
    return ''.join(L)+'</Table>'
def image(x):
    from PIL import Image as PI
    f=os.path.basename(x['img']).replace('.png','.tif'); W_,H_=PI.open(x['img']).size; h=TW*H_/W_; k=TW/(W_*72/300.); nt[0]+=1; u='u7%04x'%nt[0]
    pts=lambda W,H:''.join('<PathPointType Anchor="%s %s" LeftDirection="%s %s" RightDirection="%s %s" />'%((num(a),num(b))*3) for a,b in((0,-H),(0,0),(W,0),(W,-H)))
    return ('<Rectangle Self="%s" ContentType="GraphicType" StoryTitle="$ID/" AppliedObjectStyle="ObjectStyle/$ID/[None]" Visible="true" Name="%s" FillColor="Swatch/None" StrokeColor="Swatch/None" StrokeWeight="0" ItemLayer="ua9" Locked="false" ItemTransform="1 0 0 1 0 0"><Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>%s</PathPointArray></GeometryPathType></PathGeometry></Properties>'
     '<AnchoredObjectSetting AnchoredPosition="InlinePosition" SpineRelative="false" LockPosition="false" PinPosition="true" AnchorPoint="BottomRightAnchor" HorizontalAlignment="LeftAlign" HorizontalReferencePoint="TextFrame" VerticalAlignment="BottomAlign" VerticalReferencePoint="LineBaseline" AnchorXoffset="0" AnchorYoffset="0" AnchorSpaceAbove="0" />'
     '<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None" />'
     '<Image Self="%si" ActualPpi="300 300" EffectivePpi="%d %d" ImageRenderingIntent="UseColorSettings" LocalDisplaySetting="Default" ImageTypeName="$ID/TIFF" AppliedObjectStyle="ObjectStyle/$ID/[None]" ItemTransform="%.8f 0 0 %.8f 0 %s" Visible="true" Name="$ID/"><Properties><Profile type="string">$ID/None</Profile><GraphicBounds Left="0" Top="0" Right="%s" Bottom="%s" /></Properties>'
     '<Link Self="%sl" AssetURL="$ID/" AssetID="$ID/" LinkResourceURI="file:Links/%s" LinkResourceFormat="$ID/TIFF" StoredState="Normal" LinkClassID="35906" LinkClientID="257" LinkResourceModified="false" LinkObjectModified="false" ShowInUI="true" CanEmbed="true" CanUnembed="true" CanPackage="true" ImportPolicy="NoAutoImport" ExportPolicy="NoAutoExport" /></Image></Rectangle>')%(u,f,pts(TW,h),u,round(300/k),round(300/k),k,k,num(-h),num(W_*.24),num(H_*.24),u,f),h
# ---------- одна цепочка: содержание, список сокращений, текст
CH=[]   # главы: (первая полоса, абзацы)
B=[psr('Заголовок основной',csr('<Content>ОГЛАВЛЕНИЕ</Content>')+csr(BR)),EMP(1)]
NW=22.0; CW=TW-NW
TAB='<TabList type="list"><ListItem type="record"><Alignment type="enumeration">RightAlign</Alignment><AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string">.</Leader><Position type="unit">%s</Position></ListItem></TabList>'%num(CW)
def toctable():
    T='u790000'; L=['<Table Self="%s" HeaderRowCount="0" FooterRowCount="0" TextTopInset="0" TextLeftInset="0" TextBottomInset="0" TextRightInset="0" ClipContentToTextCell="false" BodyRowCount="%d" ColumnCount="2" AppliedTableStyle="TableStyle/$ID/[No table style]" TableDirection="LeftToRightDirection">'%(T,len(TOC))]
    for i,(l,s,p) in enumerate(TOC): L.append('<Row Self="%sRow%d" Name="%d" SingleRowHeight="13" MinimumHeight="3" AutoGrow="true"%s />'%(T,i,i,' KeepWithNextRow="true"' if l<2 else ''))
    for i,w in enumerate((CW,NW)): L.append('<Column Self="%sColumn%d" Name="%d" SingleColumnWidth="%.4f" />'%(T,i,i,w))
    e=''.join(' %sEdgeStrokeWeight="0"'%q for q in('Left','Right','Top','Bottom'))
    for i,(l,s,p) in enumerate(TOC):
        b='' if l==2 else 'b'; ins='TextTopInset="%s" TextLeftInset="0" TextBottomInset="0" TextRightInset="0" ClipContentToTextCell="false"'%('3' if l==0 else '0')
        a=dict(FirstLineIndent='0',RightIndent='6',LastLineIndent='-6',Hyphenation='false',Justification='LeftJustified')
        if l==2: a['LeftIndent']='17'
        A=psr(BODY,csr('<Content>%s\t</Content>'%escape(s.replace('§\u00a0','§\u202f')),b,PointSize='11',Leading=13),TAB,**a)
        N=psr(BODY,csr('<Content>%s</Content>'%pg(PG,s),b,PointSize='11',Leading=13),FirstLineIndent='0',Hyphenation='false',Justification='RightAlign')
        for c,z in enumerate((A,N)):
            L.append('<Cell Self="%si%d" Name="%d:%d" RowSpan="1" ColumnSpan="1" CellType="TextTypeCell" %s AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0"%s VerticalJustification="BottomAlign">%s</Cell>'%(T,2*i+c,c,i,ins,e,z))
    return ''.join(L)+'</Table>'
B.append(psr(BODY,csr(toctable())+(csr(BR) if ONE else ''),FirstLineIndent='0',Justification='LeftAlign'))
kk={key(x['tx']):x['k'] for x in M if x.get('h')}; dest={}
for i,(l,s,p) in enumerate(TOC):
    k=kk.get(key(s))
    if not k:
        q=re.match(r'§\D*([\d.]+)',s); k=[x['k'] for x in M if x.get('h')=='p' and re.match(r'§\s*'+re.escape(q[1]),x['tx'])][0]
    dest[k]=i
assert len(dest)==len(TOC)
ST_=[3]; seq=[x for x in M if x['k']>=263]; prev=None
for i,x in enumerate(seq):
    last=i==len(seq)-1 or (not ONE and seq[i+1].get('h')=='g'); br='' if last else csr(BR)
    if x['t']=='t':
        B.append(psr(BODY,csr(table(x))+br,FirstLineIndent='0',Justification='LeftAlign',SpaceAfter='6',SpaceBefore='0' if x['k']<306 else '3',**({'KeepWithNext':'1'} if x['notes'] else {})))
        for q,t in enumerate(x['notes']):
            B.append(psr('сноска',csr('<Content>%d)</Content>'%(q+1),Position='Superscript')+csr('<Content> </Content>')+'\n'.join(runs(p,{}) for p in FN[t])+csr(BR),**({'SpaceAfter':'8'} if q==len(x['notes'])-1 else {'KeepWithNext':'1'})))
        prev='t'; continue
    if x.get('img'):
        z,h=image(x); B.append(psr(BODY,csr(z,Leading=h+2)+br,FirstLineIndent='0',Justification='CenterAlign',KeepWithNext='1',SpaceBefore='6')); prev='x'; continue
    R=[list(r) for r in x['r']]; h=x.get('h')
    if x.get('num'): R=[[x['num']+nb,'']]+R
    if h: R=[[t,''] for t,f in R if f!='fn']
    if h=='g' and two(x['r']): R=[['\u2028'.join(two(x['r'])),'']]
    mark=''
    if x['k'] in dest:
        nm='toc_%03d'%dest[x['k']]; mark=csr('<HyperlinkTextDestination Self="HyperlinkTextDestination/%s" Name="%s" Hidden="false" DestinationUniqueKey="%d" />'%(nm,nm,dest[x['k']]+1))
    if h=='g':
        (None if ONE else (CH.append(B),ST_.append(PG[key(x['tx'])]))); B=B if ONE else []
        B.append(psr('Заголовок основной',mark+runs(R,{})+br,**({'StartParagraph':'NextPage'} if ONE else {}))); B.append(EMP(2))
    elif h=='p':
        if prev!='g': B.append(EMP(3))
        B.append(psr('Заголовок',mark+runs(R,{})+br)); B.append(EMP(3))
    else:
        a={}
        if x.get('cap'):
            a=dict(KeepWithNext='1',Hyphenation='false')
            if x['cap']==1: a['SpaceBefore']='8'
            if x['capl']: a['SpaceAfter']='3'
            if x['k']<306 or x['al']=='center': a.update(FirstLineIndent='0',Justification='CenterAlign')
            elif x['al']=='right': a.update(FirstLineIndent='0',Justification='RightAlign')
        elif x.get('figcap'): a=dict(FirstLineIndent='0',Justification='CenterAlign',SpaceBefore='4',SpaceAfter='8',Hyphenation='false')
        elif x['al']=='center': a=dict(FirstLineIndent='0',Justification='CenterAlign')
        elif x['al']=='right': a=dict(FirstLineIndent='0',Justification='RightAlign')
        B.append(psr(BODY,runs(R,{'Tracking':'-12'} if x['k'] in TIGHT else {})+br,**a))
    prev=h or 'x'
for f in os.listdir(D+'/Stories'): os.remove(D+'/Stories/'+f)
CH.append(B)
assert ST_==sorted(ST_) and len(set(ST_))==len(CH)
stories=[]; own={}
for q,(s0,b_) in enumerate(zip(ST_,CH)):
    sid='u8b%03x'%q; stories.append(sid); wr('Stories/Story_%s.xml'%sid,story(sid,''.join(b_)))
    e0=ST_[q+1]-1 if q+1<len(ST_) else ITOGO
    for n in range(s0,e0+1): own[n]=(sid,n==s0,n==e0)
print('цепочек',len(CH),'самая длинная',max(b-a for a,b in zip(ST_,ST_[1:]+[ITOGO+1])),'полос')
# ---------- фреймы
def rect(x0,y0,x1,y1): return ''.join('<PathPointType Anchor="%s %s" LeftDirection="%s %s" RightDirection="%s %s" />'%((num(a),num(b))*3) for a,b in((x0,y0),(x0,y1),(x1,y1),(x1,y0)))
def frame(i,st,x0,y0,w,h,prev='n',nxt='n',vj='TopAlign'):
    return '<TextFrame Self="%s" ParentStory="%s" PreviousTextFrame="%s" NextTextFrame="%s" ContentType="TextType" StoryTitle="$ID/" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" Visible="true" Name="$ID/" StrokeWeight="0" StrokeColor="Swatch/None" FillColor="Swatch/None" ItemLayer="ua9" Locked="false" ItemTransform="1 0 0 1 0 0"><Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>%s</PathPointArray></GeometryPathType></PathGeometry></Properties><TextFramePreference TextColumnCount="1" TextColumnFixedWidth="%s" VerticalJustification="%s" /><TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None" /></TextFrame>'%(i,st,prev,nxt,rect(x0,y0,x0+w,y0+h),num(w),vj)
# мастер B-Шаблон: 190x270, поля 20/15/17/22, колонцифра снизу по центру
MARG=lambda left:'<MarginPreference ColumnCount="1" ColumnGutter="12" Top="%s" Bottom="%s" Left="%s" Right="%s" ColumnDirection="Horizontal" ColumnsPositions="0 %s" />'%(num(TOP),num(22*MMU),num(IN),num(OUT),num(TW))
def geom(p,left):
    p=re.sub(r'GeometricBounds="[^"]*"','GeometricBounds="0 0 %s %s"'%(num(PH),num(PW)),p,1)
    p=re.sub(r'ItemTransform="[^"]*"','ItemTransform="1 0 0 1 %s %s"'%(num(-PW) if left else '0',num(-PH/2)),p,1)
    p=re.sub(r'<MarginPreference[^>]*/>',MARG(left),p)
    return re.sub(r'\s*<Guide .*?</Guide>','',p,flags=re.S)
m=rd('MasterSpreads/MasterSpread_udd45.xml')
i=m.index('<TextFrame '); j=m.rindex('</MasterSpread>')
pgs=re.findall(r'<Page .*?</Page>',m,re.S); head=m[:m.index('<Page ')]
FY=251.9*MMU-PH/2
m=head+geom(pgs[0],True)+geom(pgs[1],False)+frame('u6001','u6101',-PW+OUT,FY,TW,8.3*MMU)+frame('u6002','u6102',IN,FY,TW,8.3*MMU)+m[j:]
wr('MasterSpreads/MasterSpread_udd45.xml',m)
for s in('u6101','u6102'):
    wr('Stories/Story_%s.xml'%s,story(s,psr('ЦЕНТР',csr('<Content>\u2014   <?ACE 18?>   \u2014</Content>')))); stories.append(s)
a_=rd('MasterSpreads/MasterSpread_ub3.xml'); k=0
def ga(mm):
    global k; k+=1; return geom(mm[0],k==1)
npa=len(re.findall('<Page ',a_)); a_=re.sub(r'<Page .*?</Page>',ga,a_,flags=re.S) if npa==2 else a_
i=a_.rindex('</Page>')+7; a_=a_[:i]+a_[a_.rindex('</MasterSpread>'):]
wr('MasterSpreads/MasterSpread_ub3.xml',a_)
# полосы 1-2
FR={1:'',2:''}; q=0
for n,fs in zip((1,2),front.get(M)):
    for (x,y,w,h,v,ps) in fs:
        q+=1; sid='u62%02x'%q; o=''
        for t,(st,R,a) in enumerate(ps):
            c={}; 
            if 'size' in a: c['PointSize']=num(a['size']); c['Leading']=a['lead']
            z={}
            if a.get('sb'): z['SpaceBefore']=num(a['sb'])
            if a.get('fi')==0: z['FirstLineIndent']='0'
            if a.get('al'): z['Justification']={'l':'LeftAlign','c':'CenterAlign'}[a['al']]
            if a.get('al'): z['Hyphenation']='false'
            o+=psr(st,runs(R,c)+(csr(BR,**c) if t+1<len(ps) else ''),**z)
        wr('Stories/Story_%s.xml'%sid,story(sid,o)); stories.append(sid)
        x0=x*MMU+(-PW if n==2 else 0)
        if n==2: x0=(x-3)*MMU-PW            # чётная полоса: наружное поле 17
        FR[n]+=frame('u63%02x'%q,sid,x0,y*MMU-PH/2,w*MMU,h*MMU,vj='TopAlign' if v=='t' else 'BottomAlign')
# развороты
sp=rd('Spreads/Spread_u3138e.xml'); pm=re.findall(r'<Page Self="u4872b".*?</Page>',sp,re.S)[0]; sh=re.search(r'<Spread Self="u3138e"[^>]*>.*?(?=<Page )',sp,re.S).group()
for f in os.listdir(D+'/Spreads'): os.remove(D+'/Spreads/'+f)
folio=list(range(0,ITOGO+1)); LAST=ITOGO; files=[]; k=0; STEP=PH+63.5*MMU
fid=lambda n:'u64%04x'%n if 3<=n<=LAST else 'n'; pid=lambda n:'u65%04x'%n
for grp in [[1]]+[[a,a+1] for a in range(2,LAST,2)]+[[LAST]]:
    sid='u66%04x'%grp[0]; h=sh.replace('Self="u3138e"','Self="%s"'%sid); h=re.sub(r'ItemTransform="[^"]*"','ItemTransform="1 0 0 1 0 %s"'%num(k*STEP),h,1)
    h=re.sub(r'PageCount="\d+"','PageCount="%d"'%len(grp),h,1); h=re.sub(r'BindingLocation="\d+"','BindingLocation="%d"'%(0 if grp[0]==1 else 1),h,1); b=''
    for n in grp:
        left=n%2==0; g=pm.replace('Self="u4872b"','Self="%s"'%pid(n)); g=re.sub(r' Name="3"',' Name="%d"'%folio[n],g,1); g=geom(g,left)
        g=re.sub(r'OverrideList="[^"]*"','OverrideList=""',g,1); g=g.replace('<ListItem type="long">3</ListItem>','<ListItem type="long">%d</ListItem>'%folio[n],1)
        if n<3: g=re.sub(r'AppliedMaster="[^"]*"','AppliedMaster="n"',g,1)
        b+=g
    for n in grp:
        b+=FR.get(n) or (frame(fid(n),own[n][0],-PW+OUT if n%2==0 else IN,TOP-PH/2,TW,FHH,'n' if own[n][1] else fid(n-1),'n' if own[n][2] else fid(n+1)).replace('Name="$ID/"','Name="OSN"',1))
    wr('Spreads/Spread_%s.xml'%sid,HD+'<idPkg:Spread %s>'%PK+h+b+'</Spread></idPkg:Spread>'); files.append(sid); k+=1
# ---------- стили: только стили макета, параметры сняты с .indd
import sty
guid={}
N_=sty.names(); 
for a,b_ in zip(N_,N_[1:]):
    mm=re.match(r'([0-9a-f]{8}-[0-9a-f-]{27})',b_[2])
    if mm: guid.setdefault(a[2],mm[1]) if a[0]>355000 or a[2][:2]=='10' else None
s=rd('Resources/Styles.xml'); i=s.index('<RootParagraphStyleGroup'); j=s.index('</RootParagraphStyleGroup>')
grp_=s[i:j]; np_=re.search(r'<RootParagraphStyleGroup[^>]*>\s*<ParagraphStyle Self="ParagraphStyle/\$ID/\[No paragraph style\]".*?</ParagraphStyle>',grp_,re.S).group()
nm_=re.search(r'<ParagraphStyle Self="ParagraphStyle/\$ID/NormalParagraphStyle".*?</ParagraphStyle>',grp_,re.S).group()
base=re.search(r'<ParagraphStyle Self="ParagraphStyle/10 Основной текст 1".*?</ParagraphStyle>',grp_,re.S).group()
base=base.replace('HyphenateLadderLimit="0"','HyphenateLadderLimit="4"').replace('PointSize="10.7"','PointSize="11.5"').replace('Tracking="5"','Tracking="10"').replace('>11.19<','>14<').replace('KeepLastLines="1"','KeepLastLines="2" KeepLinesTogether="true" HyphenateLastWord="false"')
ROOT='$ID/[No paragraph style]'; O10='10 Основной текст 1'
full=dict(re.findall(r'(\w+)="([^"]*)"',re.search(r'<ParagraphStyle ([^>]*)>',base)[1])); own={k_:full[k_] for k_ in full if k_ in('HyphenateLadderLimit','HyphenationZone','MaximumWordSpacing','MinimumWordSpacing','MaximumLetterSpacing','MinimumLetterSpacing','KeepFirstLines','KeepLastLines','KeepLinesTogether','HyphenateLastWord')}
def style(n,b0,lead=None,**a):
    root=b0==ROOT
    if root: a={**own,'FontStyle':'Regular','HorizontalScale':'95','Tracking':'5',**a}
    return '<ParagraphStyle Self="ParagraphStyle/{0}" Name="{0}" Imported="false" NextStyle="ParagraphStyle/{0}" SplitDocument="false" EmitCss="true" StyleUniqueId="{1}" IncludeClass="true" ExtendedKeyboardShortcut="0 0 0" EmptyNestedStyles="true" EmptyLineStyles="true" EmptyGrepStyles="true" KeyboardShortcut="0 0"{2}><Properties><BasedOn type="{3}">{4}</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor>{5}{6}</Properties></ParagraphStyle>'.format(n,guid.get(n,'$ID/'),''.join(' %s="%s"'%q for q in a.items()),'string' if root else 'object',b0 if root else 'ParagraphStyle/'+b0,'<Leading type="unit">%s</Leading>'%lead if lead else '','<AppliedFont type="string">Cambria</AppliedFont>' if root else '')
HK=dict(KeepLinesTogether='true',KeepAllLinesTogether='true',KeepWithNext='1',Hyphenation='false')
CE=dict(FirstLineIndent='0',Justification='CenterAlign')
ST=[style(BODY,O10),style('ЦИТАТА',BODY,'13',PointSize='11'),style('Стиль абзаца 1',BODY,LeftIndent='5.669291338582678'),
 style('Курсив заголовки',BODY,FontStyle='Bold Italic',Justification='RightAlign'),style('Подписи','Курсив заголовки','10',FontStyle='Regular',PointSize='8',**CE),
 style('Заголовок основной',BODY,'15',FontStyle='Bold',PointSize='14',**CE,**HK),
 style('Заголовок курсив',ROOT,'14',FontStyle='Bold Italic',PointSize='11.5',**CE),
 style('Заголовок',ROOT,'14',FontStyle='Bold',PointSize='11.5',**CE,**HK),
 style('ЦЕНТР',ROOT,'14',PointSize='11.5',**CE),style('Таблица',ROOT,'13',PointSize='11',Justification='LeftJustified'),
 style('Статья',ROOT,'11',FontStyle='Bold',PointSize='11.5',FirstLineIndent='14.173228346456694',Justification='LeftJustified',Hyphenation='false'),
 style('Подзаголовок',BODY,'16.8',FontStyle='Bold',PointSize='14',**CE),
 style('сноска',O10,'9.8',PointSize='9'),style('сноска ЦЕНТР',O10,'7',PointSize='7',**CE),
 style('Скобки',ROOT,'11.19',FontStyle='Italic',PointSize='10.7',FirstLineIndent='14.173228346456694',Justification='LeftJustified'),
 style('раздел',BODY,'17',PointSize='14'),style('подзаголовок',BODY,FontStyle='Italic'),
 style('курсив',O10,'10',FontStyle='Italic',PointSize='9',**CE),style('подпись рисунок',O10,'11',FontStyle='Italic',PointSize='9',**CE)]
s=s[:i]+np_+nm_+base+''.join(ST)+s[j:]
s=re.sub(r'(<TOCStyle [^>]*>).*?</TOCStyle>',lambda m_:m_[1][:-1]+' />' if not m_[1].endswith('/>') else m_[1],s,flags=re.S)
FS='<CharacterStyle Self="CharacterStyle/%s" Name="%s" Imported="false" SplitDocument="false" EmitCss="true" StyleUniqueId="$ID/" IncludeClass="true" ExtendedKeyboardShortcut="0 0 0" KeyboardShortcut="0 0" %s><Properties><BasedOn type="string">$ID/[No character style]</BasedOn><PreviewColor type="enumeration">Nothing</PreviewColor></Properties></CharacterStyle>'
KC=('$ID/[No character style]','Стиль символа 1','Стиль символа 2','Стиль символа 3','Стиль символа 4','Знак сноски','Гиперссылка')
s=re.sub(r'\s*<CharacterStyle Self="CharacterStyle/([^"]*)".*?</CharacterStyle>',lambda m_:m_[0] if m_[1] in KC else '',s,flags=re.S)
s=s.replace('</RootCharacterStyleGroup>',FS%('Сноска автономер (скрыт)','Сноска автономер (скрыт)','PointSize="0.1" FillColor="Swatch/None" Tracking="0" ')+FS%('Номер сноски','Номер сноски','Position="Superscript" ')+'</RootCharacterStyleGroup>')
wr('Resources/Styles.xml',s)
# ---------- настройки документа
p=rd('Resources/Preferences.xml')
p=re.sub(r'PageHeight="[^"]*" PageWidth="[^"]*"','PageHeight="%s" PageWidth="%s"'%(num(PH),num(PW)),p,1)
p=p.replace('FootnoteTextStyle="ParagraphStyle/Сноска+"','FootnoteTextStyle="ParagraphStyle/сноска"').replace('ParagraphStyle="ParagraphStyle/Центр"','ParagraphStyle="ParagraphStyle/$ID/[No paragraph style]"')
fo=re.search(r'<FootnoteOption [^>]*>',p).group(); f2=fo.replace('SpaceBetween="0"','SpaceBetween="2"').replace(' Spacer="0"',' Spacer="8"').replace(' RuleLineWeight="1"',' RuleLineWeight="0.5"')
p=p.replace(fo,f2); p=re.sub(r'(<RestartNumbering type="enumeration">)\w+',r'\1DontRestart',p)
if not ONE: p=re.sub(r'FootnoteMarkerStyle="[^"]*"','FootnoteMarkerStyle="%s"'%HID,p)
print('сносок',len(FNN)); wr('Resources/Preferences.xml',p)
# ---------- designmap
s=rd('designmap.xml')
s=re.sub(r'\s*<(Hyperlink|HyperlinkPageDestination|HyperlinkURLDestination|HyperlinkPageItemSource|Bookmark|HyperlinkExternalPageDestination|CrossReferenceFormat) Self=(?:[^>]*/>|.*?</\1>)','',s,flags=re.S)
s=re.sub(r'StoryList="[^"]*"','StoryList="%s"'%' '.join(stories+['u8f']),s,1); s=re.sub(r' Name="[^"]*\.indd"',' Name="%s.indd"'%NAME,s,1)
s=re.sub(r'\s*<idPkg:(Spread|Story) src="[^"]*" />','',s)
sec=re.search(r'<Section Self="ub2".*?</Section>',s,re.S).group()
s1=re.sub(r' Length="\d+" AlternateLayoutLength="\d+"',' Length="%d" AlternateLayoutLength="%d"'%(ITOGO,ITOGO),sec,count=1); s1=re.sub(r'AlternateLayout="[^"]*"','AlternateLayout="190x270"',s1,count=1); s1=re.sub(r'PageStart="[^"]*"','PageStart="%s"'%pid(1),s1,count=1)
s=s.replace(sec,s1)
i=re.search(r'\s*<idPkg:BackingStory',s).start()
s=s[:i]+''.join('\n\t<idPkg:Spread src="Spreads/Spread_%s.xml" />'%f for f in files)+s[i:]
s=s.replace('</Document>',''.join('\t<idPkg:Story src="Stories/Story_%s.xml" />\n'%f for f in stories)+'</Document>'); wr('designmap.xml',s)
md=rd('META-INF/metadata.xml'); md=re.sub(r'<dc:title>.*?</dc:title>','<dc:title><rdf:Alt><rdf:li xml:lang="x-default">%s</rdf:li></rdf:Alt></dc:title>'%NAME,md,flags=re.S); md=re.sub(r'<xmp:PageInfo>.*?</xmp:PageInfo>','',md,flags=re.S); md=re.sub(r'<(xmpMM:History|xmpMM:Ingredients|xmpMM:Pantry|xmpMM:Manifest|photoshop:DocumentAncestors|xmp:Thumbnails)>.*?</\1>','',md,flags=re.S); print('метаданные',len(md)); wr('META-INF/metadata.xml',md)
os.makedirs('kniga/Links',exist_ok=True); o='kniga/Morskoe_predprinimatelstvo%s.idml'%('_odna_cepochka' if ONE else '')
with zipfile.ZipFile(o,'w') as Z:
    Z.writestr(zipfile.ZipInfo('mimetype'),rd('mimetype').strip(),zipfile.ZIP_STORED)
    for r,_,fs in os.walk(D):
        for f in sorted(fs):
            q_=os.path.join(r,f); a=os.path.relpath(q_,D)
            if a!='mimetype': Z.write(q_,a,zipfile.ZIP_DEFLATED)
print(os.path.getsize(o)//1024,'КБ',len(guid),{x:guid.get(x) for x in('Заголовок основной','сноска',BODY)})

import pickle,re,os,shutil,json,zipfile,sys
from xml.sax.saxutils import escape
M=pickle.load(open('model2.pkl','rb')); F=pickle.load(open('formulas.pkl','rb')); PG=json.load(open('pages.json'))
from mktex import widths,DOCNAME
SRC='torm'; DST='idml'; shutil.rmtree(DST,ignore_errors=True); shutil.copytree(SRC,DST)
TW=317.4803149605118; FH=504.56692913367714; SC=0.89; SI=0.82
TOCS=int(PG['start']); LAST=int(sys.argv[1]); TOCE=int(sys.argv[2])
NAME='Постановление Правительства РФ от 04.05.2012 N 442'
R1,R2='Основные положения функционирования','розничных рынков электрической энергии'
PS='ParagraphStyle/'; NOC='CharacterStyle/$ID/[No character style]'
uid=[0x500000]
def U():
    uid[0]+=1; return 'u%x'%uid[0]
n3=lambda v:('%.3f'%v).rstrip('0').rstrip('.') if '%.3f'%v!='-0.000' else '0'
def poly(name,s):
    f=F[name]; b=f['bot']; out=[]
    for ct in f['c']:
        pts=[]
        for g in ct:
            q=[(x*s,(y-b)*s) for x,y in g[1:]]
            if g[0]=='M': pts.append([q[0],q[0],q[0]])
            elif g[0]=='L': pts.append([q[0],q[0],q[0]])
            else: pts[-1][2]=q[0]; pts.append([q[2],q[1],q[2]])
        if len(pts)>1 and abs(pts[0][0][0]-pts[-1][0][0])<1e-3 and abs(pts[0][0][1]-pts[-1][0][1])<1e-3:
            pts[0][1]=pts[-1][1]; pts.pop()
        out.append('<GeometryPathType PathOpen="false"><PathPointArray>'+''.join('<PathPointType Anchor="%s %s" LeftDirection="%s %s" RightDirection="%s %s" />'%tuple(n3(v) for p in t for v in p) for t in pts)+'</PathPointArray></GeometryPathType>')
    return ('<Polygon Self="%s" ContentType="Unassigned" StoryTitle="$ID/" AppliedObjectStyle="ObjectStyle/$ID/[None]" Visible="true" Name="formula %s" FillColor="Color/Black" StrokeColor="Swatch/None" StrokeWeight="0" ItemLayer="ua9" Locked="false" ItemTransform="1 0 0 1 0 0"><Properties><PathGeometry>%s</PathGeometry></Properties>'
      '<AnchoredObjectSetting AnchoredPosition="InlinePosition" SpineRelative="false" LockPosition="false" PinPosition="true" AnchorPoint="BottomRightAnchor" HorizontalAlignment="LeftAlign" HorizontalReferencePoint="TextFrame" VerticalAlignment="BottomAlign" VerticalReferencePoint="LineBaseline" AnchorXoffset="0" AnchorYoffset="%s" AnchorSpaceAbove="0" />'
      '<TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None" /></Polygon>')%(U(),name.replace('.wmf',''),''.join(out),n3(-b*s))
def content(t):
    # жёсткие переводы не используются; NBSP – U+00A0
    return '<Content>%s</Content>'%escape(t)
def csr(inner,**a):
    cs=a.pop('CS',NOC)
    lead=a.pop('Leading',None); font=a.pop('Font',None)
    pr=''
    if lead is not None or font: pr='<Properties>'+('<Leading type="unit">%s</Leading>'%n3(lead) if lead is not None else '')+('<AppliedFont type="string">%s</AppliedFont>'%font if font else '')+'</Properties>'
    return '<CharacterStyleRange AppliedCharacterStyle="%s"%s>%s%s</CharacterStyleRange>'%(cs,''.join(' %s="%s"'%kv for kv in a.items()),pr,inner)
def runs(o,s=SC,base=None,**attr):
    r=''
    for k,t in o:
        a=dict(attr)
        if k=='f':
            f=F[t]; ss=s
            if f['w']*ss>TW: ss=TW/f['w']
            H=-f['top']*ss
            if base and H+1.8>base: a['Leading']=H+2.6
            r+=csr(poly(t,ss),**a)
        elif k=='sub': r+=csr(content(t),Position='Subscript',**a)
        elif k=='bd': r+=csr(content(t),CS='CharacterStyle/Стиль символа 2',**a)
        elif k=='sup': r+=csr(content(t),Position='Superscript',**a)
        else: r+=csr(content(t),**a)
    return r
def psr(style,inner,props='',**a):
    return '<ParagraphStyleRange AppliedParagraphStyle="%s"%s>%s%s</ParagraphStyleRange>'%(PS+style if not style.startswith('$') else PS+style,''.join(' %s="%s"'%kv for kv in a.items()),'<Properties>%s</Properties>'%props if props else '',inner)
BR=csr('<Br />')
def cellp(paras,br):
    return paras
def table(t):
    w=widths(t); k=TW/sum(w); w=[x*k for x in w]; hr=t['hour']; T=U(); rows=t['rows']; hd=t['hdr'] if len(rows)>t['hdr'] else 0
    il,ir=(1.2,1.2) if hr else (3.968503937007874,)*2; tt,tb=(3,3) if hr else (4.535433070866142,5.669291338582678)
    L=['<Table Self="%s" HeaderRowCount="%d" FooterRowCount="0" TextTopInset="4" TextLeftInset="4" TextBottomInset="4" TextRightInset="4" ClipContentToTextCell="false" BodyRowCount="%d" ColumnCount="%d" AppliedTableStyle="TableStyle/$ID/[No table style]" TableDirection="LeftToRightDirection">'%(T,hd,len(rows)-hd,len(w))]
    ins='TextTopInset="%s" TextLeftInset="%s" TextBottomInset="%s" TextRightInset="%s" ClipContentToTextCell="false"'%(tt,il,tb,ir)
    for i,row in enumerate(rows):
        rot=hr and any(re.match(r'\d+:00',''.join(q for _,q in c['p'][0][0])) for c in row if c['p'])
        h=62 if rot else 20.2
        keep=len(rows)<=8 or i<2
        L.append('<Row Self="%sRow%d" Name="%d" %s SingleRowHeight="%s" MinimumHeight="%s" AutoGrow="%s"%s />'%(T,i,i,ins,h,h if rot else 18,'true',' KeepWithNextRow="true"' if keep and i+1<len(rows) else ''))
    for i,x in enumerate(w): L.append('<Column Self="%sColumn%d" Name="%d" %s SingleColumnWidth="%.6f" />'%(T,i,i,ins,x))
    st=''.join(' %sEdgeStrokeWeight="0.5" %sEdgeStrokeColor="Color/Black" %sEdgeStrokeType="StrokeStyle/$ID/Solid" %sEdgeStrokeTint="100"'%(e,e,e,e) for e in('Left','Right','Top','Bottom'))
    n=0
    for i,row in enumerate(rows):
        for c in row:
            txt=''.join(q for k_,q in c['p'][0][0]) if c['p'] else ''
            rot=hr and ((re.match(r'\d+:00',txt)) or (i<t['hdr'] and c['c']==0))
            j='CenterAlign' if (i<t['hdr'] or c['c']>0 or hr) else 'LeftAlign'
            ps=[psr('Таблица',runs(o,0.75,**({'PointSize':'7.5','Leading':8} if rot and i==1 else {}))+(BR if a+1<len(c['p']) else ''),Justification=j,Hyphenation='false') for a,(o,_) in enumerate(c['p'])] or [psr('Таблица',csr(''),Justification=j)]
            L.append('<Cell Self="%si%d" Name="%d:%d" RowSpan="%d" ColumnSpan="%d" CellType="TextTypeCell" %s AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" LeftInset="%s" TopInset="%s" RightInset="%s" BottomInset="%s"%s VerticalJustification="CenterAlign"%s>%s</Cell>'%(T,n,c['c'],i,c['rs'],c['s'],ins,il,tt,ir,tb,st,' RotationAngle="270"' if rot else '',''.join(ps))); n+=1
    L.append('</Table>'); return ''.join(L)
def frtab(x):
    # рамка: полоска R206 G211 B241 и заливка R244 G243 B248; длинный список – несколькими строками, чтобы рвался между полосами
    T=U(); X=x['txt']
    if x['kind']=='note': R=[[psr('Основной текст!!!',csr(content(X[0]))+BR,FirstLineIndent='0',KeepWithNext='1')+''.join(psr('Основной текст!!!',csr(content(y))+(BR if i+2<len(X) else ''),FirstLineIndent='0') for i,y in enumerate(X[1:]))]]
    else:
        Y=X[1:]; G=[Y] if len(Y)<=12 else [Y[i:i+4] for i in range(0,len(Y),4)]
        if len(G)>1 and len(G[-1])<2: G[-2:]=[G[-2]+G[-1]]
        R=[[(psr('Центр',csr(content(X[0]))+BR) if i==0 else '')+psr('Центр',csr(content('\u2028'.join(g))),Hyphenation='false')] for i,g in enumerate(G)]
    ins='TextTopInset="0" TextLeftInset="0" TextBottomInset="0" TextRightInset="0" ClipContentToTextCell="false"'
    L=['<Table Self="%s" HeaderRowCount="0" FooterRowCount="0" TextTopInset="4" TextLeftInset="4" TextBottomInset="4" TextRightInset="4" ClipContentToTextCell="false" BodyRowCount="%d" ColumnCount="2" AppliedTableStyle="TableStyle/$ID/[No table style]" TableDirection="LeftToRightDirection">'%(T,len(R))]
    L+=['<Row Self="%sRow%d" Name="%d" %s SingleRowHeight="20" MinimumHeight="3" AutoGrow="true" />'%(T,i,i,ins) for i in range(len(R))]
    L+=['<Column Self="%sColumn%d" Name="%d" %s SingleColumnWidth="%.4f" />'%(T,i,i,ins,w) for i,w in enumerate((3,TW-3))]
    e0=''.join(' %sEdgeStrokeWeight="0"'%e for e in('Left','Right','Top','Bottom')); n=0
    for i,(b,) in enumerate(R):
        t,bt=('4' if i==0 else '0'),('5' if i==len(R)-1 else '0')
        for c,(col,tx,li,ri,tt,bb) in enumerate((('Color/Word_R206_G211_B241',psr('Таблица',csr('',PointSize='1',Leading=1)),'0','0','0','0'),('Color/Word_R244_G243_B248',b,'4','6',t,bt))):
            L.append('<Cell Self="%si%d" Name="%d:%d" RowSpan="1" ColumnSpan="1" CellType="TextTypeCell" TextTopInset="%s" TextLeftInset="%s" TextBottomInset="%s" TextRightInset="%s" ClipContentToTextCell="false" AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" FillColor="%s" FillTint="100" LeftInset="%s" TopInset="%s" RightInset="%s" BottomInset="%s"%s>%s</Cell>'%(T,n,c,i,tt,li,bb,ri,col,li,tt,ri,bb,e0,tx)); n+=1
    return ''.join(L)+'</Table>'
def story(sid,body,toc='n'):
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<idPkg:Story xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">\n<Story Self="%s" AppliedTOCStyle="n" UserText="true" IsEndnoteStory="false" TrackChanges="false" StoryTitle="$ID/" AppliedNamedGrid="n"><StoryPreference OpticalMarginAlignment="false" OpticalMarginSize="12" FrameType="TextFrameType" StoryOrientation="Horizontal" StoryDirection="LeftToRightDirection" /><InCopyExportOption IncludeGraphicProxies="true" IncludeAllResources="false" />%s</Story>\n</idPkg:Story>\n'%(sid,body)
# ------------------------------------------------ основной текст
B=[]; dests=[]
for i,x in enumerate(M):
    if x['t']=='b': continue
    prevb=i and M[i-1]['t']=='b'; last=i==len(M)-1
    nxt=next((y for y in M[i+1:] if y['t']!='b'),None)
    a={}
    if prevb and not x.get('newpage'): a['SpaceBefore']='12.6'
    if x['t']=='fr':
        B.append(psr('Центр',csr(frtab(x))+BR,SpaceBefore='12.6')); continue
    if x['t']=='t':
        B.append(psr('Центр',csr(table(x))+('' if last else BR),SpaceBefore='10')); continue
    st=x['st']; o=x['r']
    if x.get('newpage'): a['StartParagraph']='NextPage'
    if x.get('right'): a.update(FirstLineIndent='0',Justification='RightAlign')
    if x.get('center'): a.update(FirstLineIndent='0',Justification='CenterAlign')
    if x.get('noind'): a['FirstLineIndent']='0'
    if x.get('keep') or (nxt and (nxt['t']=='t' or (nxt.get('formula') and not x.get('formula')))): a['KeepWithNext']='1'
    if st=='Центр' and x.get('keep'): a.update(KeepLinesTogether='true',KeepAllLinesTogether='true')
    s=SI; props=''
    if x.get('ln'):
        tb=[];tx=''
        for g in x['ln']:
            if g[0]=='t': tx+=g[1]
            else: tb.append(({'_':'RightAlign','s':'LeftAlign','c':'CenterAlign'}[g[0]],'_' if g[0]=='_' else '',g[1])); tx+='\t'+(g[2] if g[0]=='c' else '')
        pr='<TabList type="list">'+''.join('<ListItem type="record"><Alignment type="enumeration">%s</Alignment><AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string">%s</Leader><Position type="unit">%s</Position></ListItem>'%z for z in tb)+'</TabList>'
        a.update(FirstLineIndent='0',Justification='LeftAlign',KeepWithNext='1')
        if st=='сноска': a['SpaceAfter']='2'
        B.append(psr(st,csr(content(tx)+('' if last else '<Br />'),Leading=8.5 if st=='сноска' else 15),pr,**a)); continue
    if x.get('formula'):
        s=x.get('fs',SC); a['Hyphenation']='false'
        H=max([-F[t]['top']*s for k,t in o if k=='f'] or [0]); D=max([F[t]['bot']*s for k,t in o if k=='f'] or [0])
        a['SpaceBefore']='12.6'; a['SpaceAfter']=n3(max(0,D-2.4))
        if x.get('num'):
            two=x.get('two'); a['Justification']='CenterAlign' if two else 'LeftAlign'
            fr=[z for z in o if z[0]=='f'][0]
            if not two: props='<TabList type="list">'+''.join('<ListItem type="record"><Alignment type="enumeration">%s</Alignment><AlignmentCharacter type="string">.</AlignmentCharacter><Leader type="string"></Leader><Position type="unit">%s</Position></ListItem>'%z for z in(('CenterAlign',n3(TW/2)),('RightAlign',n3(TW-0.1))))+'</TabList>'
            o=[fr,['',x['punct']]] if two else [['','\t'],fr,['',x['punct']+'\t'+x['num']]]
    if x.get('num') and x.get('two'):
        sa=a.pop('SpaceAfter'); B.append(psr(st,runs([z for z in o if z[1]],s,12.6)+BR,'',KeepWithNext='1',SpaceAfter=sa,**{k:v for k,v in a.items() if k!='KeepWithNext'}))
        B.append(psr('Основной текст!!!',csr(content(x['num']))+BR,FirstLineIndent='0',Justification='RightAlign')); continue
    inner=runs(o,s,12.6 if st!='Подзаголовок' else None)
    if 'tid' in x:
        nm='toc_%02d'%x['tid']; dests.append((nm,x['toc'],x['tid']))
        inner=csr('<HyperlinkTextDestination Self="HyperlinkTextDestination/%s" Name="%s" Hidden="false" DestinationUniqueKey="%d" />'%(nm,nm,x['tid']+1))+inner
    B.append(psr(st,inner+('' if last else BR),props,**a))
open(DST+'/Stories/Story_u8bb2f.xml','w',encoding='utf8').write(story('u8bb2f',''.join(B)))
# ------------------------------------------------ содержание (таблица без линеек, как в шаблоне)
rows=[('h','СОДЕРЖАНИЕ',''),('d','Постановление Правительства РФ от\u00a004.05.2012 N\u00a0442 '+DOCNAME,'')]+[(l,s,PG[str(t)]) for _,(l,s),t in dests]
T='utocTable'; z='ClipContentToTextCell="false"'; ins='TextTopInset="3.8551181102362206" TextLeftInset="0" TextBottomInset="2.5" TextRightInset="4" '+z
X=['<Table Self="%s" HeaderRowCount="0" FooterRowCount="0" TextTopInset="4" TextLeftInset="4" TextBottomInset="4" TextRightInset="4" %s BodyRowCount="%d" ColumnCount="2" AppliedTableStyle="TableStyle/$ID/[Basic Table]" TableDirection="LeftToRightDirection">'%(T,z,len(rows))]
X+=['<Row Self="%sRow%d" Name="%d" %s SingleRowHeight="19" MinimumHeight="3" AutoGrow="true" />'%(T,i,i,ins) for i in range(len(rows))]
X+=['<Column Self="%sColumn%d" Name="%d" %s SingleColumnWidth="%.4f" />'%(T,i,i,ins,v) for i,v in enumerate((285,TW-285))]
e0=''.join(' %sEdgeStrokeWeight="0" %sEdgeStrokePriority="1"'%(e,e) for e in('Left','Right','Top','Bottom')); q=0
for i,(l,s,p) in enumerate(rows):
    sp=l in('h','d')
    X.append('<Cell Self="%si%d" Name="0:%d" RowSpan="1" ColumnSpan="%d" CellType="TextTypeCell" %s AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" LeftInset="0" TopInset="3.8551181102362206" BottomInset="2.5"%s>%s</Cell>'%(T,q,i,2 if sp else 1,ins,e0,
      psr('Подзаголовок' if l=='h' else 'Основной текст!!!',csr(content(s),**({'FontStyle':'Bold'} if l==0 else {})),Hyphenation='false',**({} if l=='h' else dict(FirstLineIndent='0',Justification='LeftAlign' if l!='d' else 'LeftJustified'))))); q+=1
    if not sp:
        X.append('<Cell Self="%si%d" Name="1:%d" RowSpan="1" ColumnSpan="1" CellType="TextTypeCell" %s AppliedCellStyle="CellStyle/$ID/[None]" AppliedCellStylePriority="0" LeftInset="0" TopInset="3.8551181102362206" BottomInset="2.5"%s VerticalJustification="BottomAlign">%s</Cell>'%(T,q,i,ins,e0,psr('Центр',csr(content(p))))); q+=1
X.append('</Table>')
open(DST+'/Stories/Story_uaeaeb.xml','w',encoding='utf8').write(story('uaeaeb',psr('Основной текст!!!',csr(''.join(X)),FirstLineIndent='0')))
# ------------------------------------------------ колонтитулы: по одному фрейму на полосу
def rh(sid,t): open(DST+'/Stories/Story_%s.xml'%sid,'w',encoding='utf8').write(story(sid,psr('Центр',csr(content(t),PointSize='9.5',Leading=11))))
rh('u89b6b',R1); rh('u500b6b',R2)
def rect(x0,y0,x1,y1): return ''.join('<PathPointType Anchor="%s %s" LeftDirection="%s %s" RightDirection="%s %s" />'%((a,b)*3) for a,b in((x0,y0),(x0,y1),(x1,y1),(x1,y0)))
def frame(i,st,x0,y0,w,h,prev='n',nxt='n',va=''):
    return ('<TextFrame Self="%s" ParentStory="%s" PreviousTextFrame="%s" NextTextFrame="%s" ContentType="TextType" StoryTitle="$ID/" AppliedObjectStyle="ObjectStyle/$ID/[Normal Text Frame]" Visible="true" Name="$ID/" StrokeWeight="0" StrokeColor="Swatch/None" FillColor="Swatch/None" ItemLayer="ua9" Locked="false" ItemTransform="1 0 0 1 0 0"><Properties><PathGeometry><GeometryPathType PathOpen="false"><PathPointArray>%s</PathPointArray></GeometryPathType></PathGeometry></Properties><TextFramePreference TextColumnCount="1" TextColumnFixedWidth="%s"%s /><TextWrapPreference Inverse="false" ApplyToMasterPageOnly="false" TextWrapSide="BothSides" TextWrapMode="None" /></TextFrame>'%(i,st,prev,nxt,rect(x0,y0,x0+w,y0+h),n3(w),va))
PH=595.275590551; PW=419.527559055; ML=51.023622047244096
p=DST+'/MasterSpreads/MasterSpread_udd45.xml'; s=open(p).read()
s,n=re.subn(r'<TextFrame Self="u89b68".*?</TextFrame>',lambda m:frame('u89b68','u89b6b',-PW+ML+46,31.6-PH/2,TW-92,11.8)+frame('u500b68','u500b6b',ML+46,31.6-PH/2,TW-92,11.8),s,flags=re.S); assert n==1
open(p,'w').write(s)
# ------------------------------------------------ титул и оборот
exec(open('front.py').read())
# ------------------------------------------------ развороты
sp=open(DST+'/Spreads/Spread_u3138e.xml').read(); s1=open(DST+'/Spreads/Spread_u16048.xml').read()
for f in os.listdir(DST+'/Spreads'):
    if f not in('Spread_u16048.xml','Spread_u3138e.xml'): os.remove(DST+'/Spreads/'+f)
fid={n:('u8bb41' if n==3 else 'u51%04x'%n) for n in range(3,TOCS)}; tid={n:'u52%04x'%n for n in range(TOCS,TOCE+1)}
def body(n):
    left=n%2==0; x=-PW+ML if left else ML
    for d,st in((fid,'u8bb2f'),(tid,'uaeaeb')):
        if n in d: return frame(d[n],st,x,ML-PH/2,TW,FH,d.get(n-1,'n'),d.get(n+1,'n'))
    return ''
sp,n=re.subn(r'<TextFrame Self="u8bb41".*?</TextFrame>',lambda m:body(3),sp,flags=re.S); assert n==1
assert 'OverrideList="u89b68 n"' in sp; sp=sp.replace('OverrideList="u89b68 n"','OverrideList="u500b68 n"'); open(DST+'/Spreads/Spread_u3138e.xml','w').write(sp)
pm=re.findall(r'<Page Self="u4872b".*?</Page>',sp,re.S)[0]; shead=re.search(r'<Spread Self="u3138e"[^>]*>.*?(?=<Page )',sp,re.S).group()
files=['u16048','u3138e']; k=2; y=775.275590551
for a in range(4,LAST+1,2):
    sid='u53%04x'%a; pages=[a]+([a+1] if a+1<=LAST else [])
    h=shead.replace('Self="u3138e"','Self="%s"'%sid); h=re.sub(r'ItemTransform="[^"]*"','ItemTransform="1 0 0 1 0 %s"'%repr(k*y),h,1); h=re.sub(r'PageCount="\d+"','PageCount="%d"'%len(pages),h,1)
    b=''
    for n in pages:
        g=pm.replace('Self="u4872b"','Self="u54%04x"'%n); g=re.sub(r' Name="3"',' Name="%d"'%n,g,1)
        g=re.sub(r'ItemTransform="[^"]*"','ItemTransform="1 0 0 1 %s -297.6377952755"'%('-419.527559055' if n%2==0 else '0'),g,1)
        g=re.sub(r'OverrideList="[^"]*"','OverrideList=""',g,count=1); g=g.replace('<ListItem type="long">3</ListItem>','<ListItem type="long">%d</ListItem>'%n,1)
        if n>TOCE: g=g.replace('UseMasterGrid="true"','UseMasterGrid="false"',1); g=re.sub(r'AppliedMaster="[^"]*"','AppliedMaster="n"',g,1)
        b+=g
    b=re.sub(r'<(GridDataInformation|Guide)[^>]*?Self="[^"]*"',lambda m:m.group(),b)
    for n in pages: b+=body(n)
    if LAST in pages:
        x=-PW+ML if LAST%2==0 else ML; b+=frame('u500c9f','uaec9f',x,PH/2-39.685-78,TW,78)
    open(DST+'/Spreads/Spread_%s.xml'%sid,'w').write('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<idPkg:Spread xmlns:idPkg="http://ns.adobe.com/AdobeInDesign/idml/1.0/packaging" DOMVersion="18.0">'+h+b+'</Spread></idPkg:Spread>'); files.append(sid); k+=1
# ------------------------------------------------ стили: запрет висячих строк
p=DST+'/Resources/Styles.xml'; s=open(p).read()
def setst(s,name,**a):
    m=re.search(r'<ParagraphStyle Self="ParagraphStyle/%s"[^>]*>'%re.escape(name),s); t=m.group()
    for k_,v in a.items():
        t=re.sub(r' %s="[^"]*"'%k_,'',t); t=t[:-1]+' %s="%s">'%(k_,v)
    return s[:m.start()]+t+s[m.end():]
for st in('Основной текст!!!','Скобки','сноска'): s=setst(s,st,KeepLinesTogether='true',KeepAllLinesTogether='false',KeepFirstLines='2',KeepLastLines='2',HyphenateLastWord='false')
for st in('Заголовок','Подзаголовок'): s=setst(s,st,KeepLinesTogether='true',KeepAllLinesTogether='true',KeepWithNext='2',Hyphenation='false')
open(p,'w').write(s)
# ------------------------------------------------ designmap
p=DST+'/designmap.xml'; s=open(p).read()
s=re.sub(r'\s*<(Hyperlink|HyperlinkPageDestination|HyperlinkURLDestination|HyperlinkPageItemSource|Bookmark|HyperlinkExternalPageDestination) Self=(?:[^>]*/>|.*?</\1>)','',s,flags=re.S)
g=DST+'/Resources/Graphic.xml'; q=open(g).read()
for nm,v in (('Word_R206_G211_B241','206 211 241'),('Word_R244_G243_B248','244 243 248')):
    if 'Self="Color/%s"'%nm not in q:
        q=re.sub(r'(?=\s*<Color )','\n\t<Color Self="Color/%s" Model="Process" Space="RGB" ColorValue="%s" ColorOverride="Normal" ConvertToHsb="false" AlternateSpace="NoAlternateColor" AlternateColorValue="" Name="%s" ColorEditable="true" ColorRemovable="true" Visible="true" SwatchCreatorID="7937" />'%(nm,v,nm),q,count=1)
open(g,'w').write(q); used=set()
for d in('Spreads','MasterSpreads'):
    for f in os.listdir(DST+'/'+d): used|=set(re.findall(r'ParentStory="([^"]+)"',open(DST+'/'+d+'/'+f).read()))
for f in os.listdir(DST+'/Stories'):
    if f[6:-4] not in used: os.remove(DST+'/Stories/'+f)
have={f[6:-4] for f in os.listdir(DST+'/Stories')}; assert used==have,(used^have)
order=['u89a7c','u89a63','u89aae','u89ac7','u8bb2f','uaeaeb','uaec9f']+sorted(have-{'u89a7c','u89a63','u89aae','u89ac7','u8bb2f','uaeaeb','uaec9f'})
s=re.sub(r'StoryList="[^"]*"','StoryList="%s"'%' '.join(order+['u8f']),s,1); s=re.sub(r' Name="[^"]*\.indd"',' Name="%s.indd"'%NAME,s,1)
s=re.sub(r'\s*<idPkg:(Spread|Story) src="[^"]*" />','',s)
s=re.sub(r'<Section Self="ub2" Length="\d+" AlternateLayoutLength="\d+"','<Section Self="ub2" Length="%d" AlternateLayoutLength="%d"'%(LAST,LAST),s)
i=re.search(r'\s*<idPkg:BackingStory',s).start()
s=s[:i]+''.join('\n\t<idPkg:Spread src="Spreads/Spread_%s.xml" />'%f for f in files)+s[i:]
s=s.replace('</Document>',''.join('\t<idPkg:Story src="Stories/Story_%s.xml" />\n'%f for f in order)+'</Document>')
open(p,'w').write(s)
md=DST+'/META-INF/metadata.xml'
if os.path.exists(md):
    m=open(md,encoding='utf8').read(); m=re.sub(r'<dc:title>.*?</dc:title>','<dc:title><rdf:Alt><rdf:li xml:lang="x-default">%s</rdf:li></rdf:Alt></dc:title>'%NAME,m,flags=re.S); m=re.sub(r'<xmp:PageInfo>.*?</xmp:PageInfo>','',m,flags=re.S); open(md,'w',encoding='utf8').write(m)
os.makedirs('../out',exist_ok=True); o='../out2/PP_442.idml'
if os.path.exists(o): os.remove(o)
with zipfile.ZipFile(o,'w') as Z:
    Z.writestr(zipfile.ZipInfo('mimetype'),open(DST+'/mimetype').read().strip(),zipfile.ZIP_STORED)
    for r,_,fs in os.walk(DST):
        for f in sorted(fs):
            q=os.path.join(r,f); a=os.path.relpath(q,DST)
            if a!='mimetype': Z.write(q,a,zipfile.ZIP_DEFLATED,compresslevel=9)
print('IDML',os.path.getsize(o)//1024,'КБ, полос',LAST,'история',os.path.getsize(DST+'/Stories/Story_u8bb2f.xml')//1024,'КБ')

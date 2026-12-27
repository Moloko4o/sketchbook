import zipfile,re,sys
from lxml import etree
z=zipfile.ZipFile(sys.argv[1]); E=[]
i=z.infolist()[0]; 
if i.filename!='mimetype' or i.compress_type or i.extra: E.append('mimetype')
X={}
for n in z.namelist():
    if n.endswith('.xml'):
        try: X[n]=etree.fromstring(z.read(n))
        except Exception as e: E.append(n+str(e))
d=z.read('designmap.xml').decode(); 
if '<?aid style="50" type="document"' not in d[:300]: E.append('нет заголовка aid')
refs=re.findall(r'idPkg:\w+ src="([^"]+)"',d); 
E+=['нет файла '+r for r in refs if r not in z.namelist()]+['лишний '+n for n in z.namelist() if n.endswith('.xml') and n not in refs and n not in('designmap.xml','META-INF/container.xml','META-INF/metadata.xml')]
ids={};
for n,r in X.items():
    for e in r.iter():
        if isinstance(e.tag,str) and e.get('Self'):
            k=e.get('Self')
            if k in ids: E.append(f'дубль {k} {n} {ids[k]}')
            ids[k]=n
st=set(ids); refsN=0
for n,r in X.items():
    if n.startswith('META'): continue
    for e in r.iter():
        if not isinstance(e.tag,str): continue
        for a in('ParentStory','PreviousTextFrame','NextTextFrame','AppliedParagraphStyle','AppliedCharacterStyle','AppliedMaster','AppliedObjectStyle','ItemLayer','PageStart','FillColor','StrokeColor','AppliedTableStyle','AppliedCellStyle','LeftEdgeStrokeColor','LeftEdgeStrokeType'):
            v=e.get(a)
            if v and v not in('n','') and v not in st and not v.startswith('$ID') : E.append(f'{n}: {e.tag}.{a}={v}')
        if e.tag=='Table':
            R=len(e.findall('Row'));C=len(e.findall('Column')); g=set()
            for c in e.findall('Cell'):
                x,y=map(int,c.get('Name').split(':'))
                for p in range(int(c.get('ColumnSpan'))):
                    for q in range(int(c.get('RowSpan'))):
                        if (x+p,y+q) in g: E.append('перекрытие ячеек '+e.get('Self'))
                        g.add((x+p,y+q))
            if len(g)!=R*C or R!=int(e.get('HeaderRowCount'))+int(e.get('BodyRowCount')): E.append(f"таблица {e.get('Self')} {len(g)} != {R}x{C}")
pages=[(int(p.get('Name')),p.get('Self')) for f in refs if f.startswith('Spreads') for p in X[f].iter('Page')]
if [p for p,_ in pages]!=list(range(1,12))+list(range(pages[11][0],pages[11][0]+9)): E.append('нумерация полос')
sec=X['designmap.xml'].findall('Section'); 
if len(sec)!=2 or sec[0].get('PageStart')!=pages[0][1] or sum(int(q.get('Length')) for q in sec)!=len(pages) or sec[1].get('PageStart')!=pages[11][1]: E.append('Section')
if sec[0].find('Properties/PageNumberStyle').text!='Arabic': E.append('стиль нумерации')
# цепочки фреймов
tf={e.get('Self'):e for n,r in X.items() for e in r.iter('TextFrame')}
for k,e in tf.items():
    x=e.get('NextTextFrame')
    if x!='n' and tf[x].get('PreviousTextFrame')!=k: E.append('цепочка '+k)
print('файлов',len(z.namelist()),'полос',len(pages),'таблиц',sum(1 for r in X.values() for _ in r.iter('Table')),'формул',sum(1 for r in X.values() for e in r.iter('Polygon')),'якорей',sum(1 for r in X.values() for _ in r.iter('HyperlinkTextDestination')))
from collections import Counter
print('Ошибок:',len(E)); 
for a,b in Counter(re.sub(r'\d+|u[0-9a-f]+','#',x) for x in E).most_common(12): print(b,a)
print(E[:10])

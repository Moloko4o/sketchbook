import re,json
from mktex import TOC,key
L=open('full.aux',encoding='utf8').read()
PG={}
for m in re.finditer(r'PG:(.*?)=(\d+)\}',L,re.S): PG[re.sub(r'\W','',m[1]).upper()]=int(m[2])
json.dump(PG,open('pages.json','w'))
print(len(PG),len(TOC)); 
for l,s,p in TOC:
    if key(s) not in PG: print('нет',l,s[:120],p)
last=0
for l,s,p in TOC:
    q=PG.get(key(s))
    if q:
        if q<last: print('порядок',s[:50],q)
        last=q

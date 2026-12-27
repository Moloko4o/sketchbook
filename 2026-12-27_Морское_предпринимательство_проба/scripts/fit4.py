import json,subprocess,pickle,re
from pypdf import PdfReader
M,_=pickle.load(open('model.pkl','rb'))
G=[x['k'] for x in M if x.get('h')=='g']; keys={re.sub(r'\W','',x['tx']).upper():x['k'] for x in M if x.get('h')=='g'}
def run(t):
    json.dump(sorted(t),open('tight.json','w')); subprocess.run(['python3','full.py']); subprocess.run('xelatex -interaction=nonstopmode full.tex >/dev/null',shell=True); subprocess.run(['python3','pages.py'],stdout=subprocess.DEVNULL)
    P=json.load(open('pages.json')); T=[p.extract_text() or '' for p in PdfReader('full.pdf').pages]
    L=[len([l for l in q.split('\n') if l.strip()])-1 for q in T]; st=sorted((P[k],keys[k]) for k in keys if k in P); n=len(T)+2
    return n,[(b[0]-1,L[b[0]-4],a[1],b[1]) for a,b in zip(st,st[1:])]   # последняя полоса главы, строк, диапазон k
t={387,389}; mm={}
for it in range(6):
    n,E=run(t); short=[e for e in E if e[1]<8]
    print(it,n,n%4,short,flush=True)
    if it and n%4==0 and len(short)<=1: break
    if not short: break
    for p,l,a,b in short:
        mm[a]=mm.get(a,6)*2; ks=[x['k'] for x in M if x['t']=='p' and a<x['k']<b and not x.get('h') and len(x['tx'])>250]; t|=set(ks[-mm[a]:])
json.dump(sorted(t),open('tight.json','w'))

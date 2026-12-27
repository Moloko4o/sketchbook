import json,re
src=open('fit4.py').read().split("t={387}")[0]; exec(src)
t=set(json.load(open('tight.json'))); n,E=run(t); E.sort(key=lambda e:e[1]); print(n,E[:8])
need=n%4
for p,l,a,b in E:
    if not need: break
    if a in (3058,3597): continue
    ks=[x['k'] for x in M if x['t']=='p' and a<x['k']<b and not x.get('h') and len(x['tx'])>250 and not x.get('num')]
    old=set(t); t|=set(ks); n2,E2=run(t); print(a,l,len(ks),n,'->',n2,flush=True)
    if n2==n-1: n=n2; need=n%4
    else: t=old
n,E=run(t); print(n,n%4,sorted(e[1] for e in E)[:6])

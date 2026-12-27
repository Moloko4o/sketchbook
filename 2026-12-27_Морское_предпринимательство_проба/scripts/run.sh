python3 -c "exec(open('model.py').read())">/dev/null
for i in 1 2; do python3 full.py; xelatex -interaction=nonstopmode full.tex >full.out; python3 pages.py>/dev/null; done
python3 mkfront.py; xelatex -interaction=nonstopmode front.tex >/dev/null; xelatex -interaction=nonstopmode front.tex >/dev/null
grep ^Outp full.out
python3 - <<'P'
from pypdf import PdfReader,PdfWriter
import json
P=json.load(open('pages.json')); S=next(v for k,v in P.items() if k.startswith('РАЗДЕЛI'+'ТЕОР')); print('раздел I с.',S)
f=PdfReader('front.pdf'); b=PdfReader('full.pdf'); w=PdfWriter()
for p in f.pages: w.add_page(p)
for i in [3+i for i in range(9)]+list(range(S,S+9)): w.add_page(b.pages[i-3])
w.write('proba.pdf'); print(len(w.pages))
P

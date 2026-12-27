python3 -c "exec(open('model.py').read())">/dev/null
for i in 1 2; do python3 full.py; xelatex -interaction=nonstopmode full.tex >full.out; python3 pages.py>/dev/null; done
python3 mkfront.py; xelatex -interaction=nonstopmode front.tex >/dev/null; xelatex -interaction=nonstopmode front.tex >/dev/null
grep ^Outp full.out
python3 - <<'P'
from pypdf import PdfReader,PdfWriter
f=PdfReader('front.pdf'); b=PdfReader('full.pdf'); w=PdfWriter()
for p in f.pages: w.add_page(p)
for i in list(range(3,11))+list(range(23,33)): w.add_page(b.pages[i-3])
w.write('proba.pdf'); print(len(w.pages))
P

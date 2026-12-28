python3 -c "exec(open('model.py').read())" >/dev/null
for i in 1 2 3; do python3 full.py; xelatex -interaction=nonstopmode full.tex >/dev/null; python3 pages.py >/dev/null; done
grep -a ITOGO full.log
python3 mkfront.py; xelatex -interaction=nonstopmode front.tex >/dev/null; xelatex -interaction=nonstopmode front.tex >/dev/null
python3 -W ignore mkbook.py $(cat itogo.json) && python3 chkbook.py kniga/*.idml
python3 - <<'P'
from pypdf import PdfReader,PdfWriter
import re,json
w=PdfWriter()
for f in('front.pdf','full.pdf'):
    for p in PdfReader(f).pages: w.add_page(p)
w.compress_identical_objects(); w.add_metadata({'/Title':'Морское предпринимательство'}); w.write('kniga/Morskoe_predprinimatelstvo.pdf'); print('PDF',len(w.pages))
P

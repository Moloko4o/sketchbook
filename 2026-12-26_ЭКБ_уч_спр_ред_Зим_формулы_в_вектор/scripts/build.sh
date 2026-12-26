set -e; cd /home/claude/w2; python3 assemble.py | tail -2; python3 /mnt/skills/public/docx/scripts/office/validate.py ЭКБ*.docx --original orig.docx 2>&1 | tail -2
python3 txb.py; cp ЭКБ*векторе.docx v.docx; rm -f v-*.png t-*.png
for f in txb v; do timeout 280 python3 /mnt/skills/public/docx/scripts/office/soffice.py --headless --convert-to pdf $f.docx >/dev/null; done
pdftoppm -r 95 -png txb.pdf t & pdftoppm -r 95 -png v.pdf v; wait; ls v-*.png | wc -l

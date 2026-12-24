# независимая сверка: буквы и цифры исходника против IDML, по абзацам
import docx,re,zipfile
from lxml import etree
from collections import Counter
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
b=docx.Document('b.docx').element.body
src=[''.join(t.text or '' for t in p.iter(W+'t')) for p in list(b)[1:] for p in ([p] if p.tag==W+'p' else p.iter(W+'p'))]
r=etree.fromstring(zipfile.ZipFile('../out2/PP_442.idml').read('Stories/Story_u8bb2f.xml'))
dst=''.join(c.text or '' for c in r.iter('Content'))
f=lambda s:re.sub(r'[^0-9A-Za-zА-Яа-яЁё·%<>()№/;:,.]','',s)
S=f(''.join(src)); D=f(dst); print(len(S),len(D))
import difflib
i=j=0;n=0
while i<len(S) and j<len(D):
    if S[i]==D[j]: i+=1;j+=1; continue
    # ресинхронизация
    best=None
    for tot in range(1,400):
        for a in range(tot+1):
            c=tot-a
            if S[i+a:i+a+25]==D[j+c:j+c+25] and len(S[i+a:i+a+25])>5: best=(a,c); break
        if best: break
    if not best: print('СБОЙ',S[i-20:i+60],'|',D[j-20:j+60]); break
    n+=1; print(repr(S[i-12:i]),'было',repr(S[i:i+best[0]][:90]),'стало',repr(D[j:j+best[1]][:90])); i+=best[0]; j+=best[1]
print('отличий',n,'остаток',len(S)-i,len(D)-j); print('длинных тире',dst.count('—'),'прямых кавычек',dst.count('"'),'« и »',dst.count('«'),dst.count('»'),'плохих',re.findall(r'.{12}(?: »|« ).{5}',dst)[:5])

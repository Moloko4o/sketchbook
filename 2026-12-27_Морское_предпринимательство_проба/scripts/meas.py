import pdfplumber,re,json
S=next(v for k,v in json.load(open('pages.json')).items() if k.startswith('РАЗДЕЛIТЕОР'))
pdf=pdfplumber.open('proba.pdf'); F=[0]+list(range(1,12))+list(range(S,S+9))
for i,p in enumerate(pdf.pages,1):
    if i<3: continue
    R=490.4 if F[i]%2 else 481.9; L=p.extract_text_lines(return_chars=True); run=0; bot=0
    for q in L:
        w=[c for c in q['chars'] if c['text'].strip()]; x=w[-1]['x1']; t=q['text'].strip(); body=w[0]['size']>10
        if x>R+0.8: print(F[i],'вылет %.1f'%((x-R)/2.8346),t[:60])
        if i>11 and q['bottom']<710 and body:
            bot=max(bot,q['bottom']); run=run+1 if re.search(r'[а-яa-z]-$',t) else 0
            if run==5: print(F[i],'5 переносов',t[:40])
            last=t
    fn=[q for q in L if q['chars'][0]['size']<10 and q['top']>400]
    if i>11: print(F[i],'низ текста',round(bot),'сноски с',round(min([q['top'] for q in fn],default=0)),'| последняя:',last[-25:])

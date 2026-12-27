import pikepdf,re,statistics as st,glob
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
W={'KC-Regular':{},'KC-Bold':{},'KC-Italic':{}}
pdf=pikepdf.open(glob.glob('../repo/2026-12-24*/PP_442_proba.pdf')[0])
for o in pdf.objects:
    if isinstance(o,pikepdf.Dictionary) and o.get('/Subtype')=='/Type0' and 'KC-' in str(o.BaseFont):
        n=str(o.BaseFont).split('+')[1]; cm=o.ToUnicode.read_bytes().decode('latin1'); d=o.DescendantFonts[0]; w={}
        A=list(d.W); i=0
        while i<len(A):
            if isinstance(A[i+1],pikepdf.Array):
                for j,v in enumerate(A[i+1]): w[int(A[i])+j]=float(v)
                i+=2
            else:
                for g in range(int(A[i]),int(A[i+1])+1): w[g]=float(A[i+2])
                i+=3
        for blk in re.findall(r'beginbfchar(.*?)endbfchar',cm,re.S):
            for g,u in re.findall(r'<(\w+)>\s*<(\w+)>',blk):
                if len(u)==4 and int(g,16) in w: W[n][chr(int(u,16))]=w[int(g,16)]
        for blk in re.findall(r'beginbfrange(.*?)endbfrange',cm,re.S):
            for a,b,u in re.findall(r'<(\w+)>\s*<(\w+)>\s*<(\w+)>',blk):
                for k in range(int(b,16)-int(a,16)+1):
                    if int(a,16)+k in w: W[n][chr(int(u,16)+k)]=w[int(a,16)+k]
print({k:(len(v),''.join(sorted(v))) for k,v in W.items()})
W['KC-BoldItalic']={}
C='/usr/share/fonts/truetype/crosextra/Caladea-%s.ttf'
for k,c in (('KC-Regular','Regular'),('KC-Bold','Bold'),('KC-Italic','Italic'),('KC-BoldItalic','BoldItalic')):
    f=TTFont(C%c); u=f['head'].unitsPerEm; cm=f.getBestCmap(); d=[]
    for cp,g in cm.items():
        v=f['hmtx'][g][0]/u*1000; ch=chr(cp)
        if ch in W[k]: d.append((ch,round(v),round(W[k][ch])))
        else: W[k][ch]=v
    print(k,'сверка',[x for x in d if abs(x[1]-x[2])>3][:12],len(d))
for out,src in (('KC-Regular','400Regular/PTSerif_400Regular.ttf'),('KC-Bold','700Bold/PTSerif_700Bold.ttf'),('KC-Italic','400Regular_Italic/PTSerif_400Regular_Italic.ttf'),('KC-BoldItalic','700Bold_Italic/PTSerif_700Bold_Italic.ttf')):
    f=TTFont('f/package/'+src); u=f['head'].unitsPerEm; cm=f.getBestCmap(); hm=f['hmtx']; w=W[out]
    lo=[c for c in w if c.islower() and ord(c)>1000 and ord(c) in cm] or [c for c in w if c.islower() and ord(c) in cm]; up=[c for c in w if c.isupper() and ord(c)>1000 and ord(c) in cm] or [c for c in w if c.isupper() and ord(c) in cm]
    r=lambda L:st.mean(w[c]/1000*u/hm[cm[ord(c)]][0] for c in L); rl,ru=r(lo),r(up); print(out,round(rl,3),round(ru,3),len(lo))
    gs=f.getGlyphSet(); adv={}; new={}
    for cp,g in cm.items():
        c=chr(cp); a=hm[g][0]
        if a: adv[g]=(a,round(w[' ' if c=='\u00a0' else c]/1000*u if c in w or c=='\u00a0' else a*(ru if c.isupper() else rl)))
    for g in f.getGlyphOrder():
        a,t=adv.get(g,(hm[g][0],hm[g][0])); k=t/a if a else 1
        pen=TTGlyphPen(None); rp=DecomposingRecordingPen(gs); gs[g].draw(rp); rp.replay(TransformPen(pen,(k,0,0,1,0,0))); new[g]=(pen.glyph(),t)
    for g,(gl,t) in new.items(): f['glyf'][g]=gl; gl.recalcBounds(f['glyf']); hm[g]=(t,getattr(gl,'xMin',0) or 0)
    for t in ('GPOS','GSUB','kern','fpgm','prep','cvt ','hdmx','VDMX','LTSH','gasp','GDEF'):
        if t in f: del f[t]
    for n in f['name'].names:
        if n.nameID in(1,16): n.string='KorrCambria'
        if n.nameID in(4,6): n.string=out
    f.save('fonts/%s.ttf'%out)

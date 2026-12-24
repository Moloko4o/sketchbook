import pickle,statistics as st
from fontTools.ttLib import TTFont
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
W=pickle.load(open('cambria_w.pkl','rb')); P='f/package/'
for face,src,out in (('Cambria','400Regular/PTSerif_400Regular.ttf','KC-Regular'),('Cambria-Bold','700Bold/PTSerif_700Bold.ttf','KC-Bold'),('Cambria-Italic','400Regular_Italic/PTSerif_400Regular_Italic.ttf','KC-Italic')):
    f=TTFont(P+src); u=f['head'].unitsPerEm; cm=f.getBestCmap(); hm=f['hmtx']; w=W[face]
    lo=[c for c in w if c.islower() and ord(c)>1000 and ord(c) in cm]; up=[c for c in w if c.isupper() and ord(c)>1000 and ord(c) in cm]
    r=lambda L:st.mean(w[c]/1000*u/hm[cm[ord(c)]][0] for c in L)
    rl,ru=r(lo),r(up); print(face,round(rl,3),round(ru,3),w.get(' '))
    gs=f.getGlyphSet(); new={}; adv={}
    for cp,g in cm.items():
        c=chr(cp); a=hm[g][0]
        if a==0: continue
        t=w[c]/1000*u if c in w else a*(ru if c.isupper() else rl)
        if c=='\u00a0': t=w[' ']/1000*u
        adv[g]=(a,round(t))
    order=f.getGlyphOrder()
    for g in order:
        a,t=adv.get(g,(hm[g][0],hm[g][0])); k=t/a if a else 1
        pen=TTGlyphPen(None); tp=TransformPen(pen,(k,0,0,1,0,0))
        from fontTools.pens.basePen import DecomposingPen
        from fontTools.pens.recordingPen import DecomposingRecordingPen
        rp=DecomposingRecordingPen(gs); gs[g].draw(rp); rp.replay(tp); new[g]=(pen.glyph(),t)
    for g,(gl,t) in new.items():
        f['glyf'][g]=gl; gl.recalcBounds(f['glyf']); hm[g]=(t,getattr(gl,'xMin',0) or 0)
    for t in ('GPOS','GSUB','kern','fpgm','prep','cvt ','hdmx','VDMX','LTSH','gasp','GDEF'):
        if t in f: del f[t]
    for n in f['name'].names:
        if n.nameID in(1,16): n.string='KorrCambria'
        if n.nameID in(4,6): n.string=out
    f.save(f'fonts/{out}.ttf')

"""OMML -> MathML (свой конвертер: ни один символ не теряется) + разбивка широких формул"""
import re,json,copy
from lxml import etree
from collections import Counter
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
M='{http://schemas.openxmlformats.org/officeDocument/2006/math}'
esc=lambda s:s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
REL='=≈≥≤<>∈→'; BIN='+-−∙⊕˄˅±×·*/'
def run(r):
    s=''.join(x.text or '' for x in r.findall(M+'t'))
    if not s: return []
    sty=r.find(M+'rPr/'+M+'sty'); sty=sty.get(M+'val') if sty is not None else 'i'
    white=r.find(W+'rPr/'+W+'color') is not None and r.find(W+'rPr/'+W+'color').get(W+'val')=='FFFFFF'
    v={'p':'normal','i':'italic','b':'bold','bi':'bold-italic'}[sty]
    q=r.find(W+'rPr/'+W+'position'); z=r.find(W+'rPr/'+W+'sz'); ps=int(q.get(W+'val'))/float(z.get(W+'val') if z is not None else 20) if q is not None else 0
    vn='bold' if 'b' in sty else 'normal'
    out=[]
    for m in re.finditer(r'\d+(?:[.,]\d+)*|[А-Яа-яЁё]+|[A-Za-z]|[α-ω]|\s|.',s):
        k=m.group(0)
        if k[0].isdigit(): e=f'<mn mathvariant="{vn}">{k}</mn>'
        elif re.match('[А-Яа-яЁё]',k):   # кириллица прямая, если в Word не задан курсив (w:i)
            wi=r.find(W+'rPr/'+W+'i'); it=wi is not None and wi.get(W+'val','1') not in('0','false') and sty!='p'
            v2=('bold-italic' if it else 'bold') if 'b' in sty else ('italic' if it else 'normal'); e=f'<mtext mathvariant="{v2}">{k}</mtext>'
        elif re.match('[A-Za-zα-ω]',k): e=f'<mi mathvariant="{v}">{k}</mi>'
        elif k in '∆': e=f'<mi mathvariant="normal">{k}</mi>'
        elif k.isspace(): e='<mspace width="0.25em"/>'
        elif k=='…': e='<mo mathvariant="normal">…</mo>'
        else:
            c='−' if k=='-' else k
            b=' mathvariant="bold"' if 'b' in sty and c not in '−' else ''
            if c in '()[]{}|': e=f'<mo stretchy="false" symmetric="false"{b}>{c}</mo>'
            elif c in '˄˅': e=f'<mo{b} lspace="0.222em" rspace="0.222em">{c}</mo>'
            else: e=f'<mo{b}>{esc(c)}</mo>'
        if ps: e=f'<mpadded voffset="{ps:.3f}em">{e}</mpadded>'      # сдвиг символа (w:position)
        if white: e=f'<mphantom>{e}</mphantom>'
        out.append((k,e))
    # пробел рядом с десятичной запятой между цифрами покрыт mn
    return out
def seq(p): return ''.join(e for _,e in items(p))
def row(p): return '<mrow>'+(seq(p) if p is not None else '')+'</mrow>'
def items(p):
    """[(символ|'X', mathml)] верхнего уровня"""
    out=[]
    for c in p:
        t=c.tag
        if t==M+'r': out+=run(c)
        elif t==M+'oMath': out+=items(c)
        elif t.endswith('Pr') or t in(W+'proofErr',W+'bookmarkStart',W+'bookmarkEnd'): pass
        else: out.append(('X',conv(c)))
    return out
def conv(c):
    t=c.tag.split('}')[1]; g=lambda k:row(c.find(M+k))
    if t in('sSub','sSup','sSubSup'):      # индекс крепится к последнему знаку основания: уровень индексов одинаковый
        its=items(c.find(M+'e'))
        pre=''
        if len(its)>1 and its[-1][0]!='X' and not its[-1][0].isspace() and 'mphantom' not in its[-1][1]:
            pre=''.join(e for _,e in its[:-1]); base='<mrow>'+its[-1][1]+'</mrow>'
        else: base=g('e')
        k={'sSub':'msub','sSup':'msup','sSubSup':'msubsup'}[t]
        r=f'<{k}>{base}'+(g('sub') if t!='sSup' else '')+(g('sup') if t!='sSub' else '')+f'</{k}>'
        return pre+r
    if t=='sSub': return f'<msub>{g("e")}{g("sub")}</msub>'
    if t=='sSup': return f'<msup>{g("e")}{g("sup")}</msup>'
    if t=='sSubSup': return f'<msubsup>{g("e")}{g("sub")}{g("sup")}</msubsup>'
    if t=='bar': return f'<mover>{g("e")}<mo stretchy="true" accent="true">―</mo></mover>'
    if t=='f':
        ty=c.find(M+'fPr/'+M+'type'); ty=ty.get(M+'val') if ty is not None else 'bar'
        if ty=='lin': return f'<mrow>{g("num")}<mo>/</mo>{g("den")}</mrow>'
        assert ty in('bar','noBar','skw'),ty
        return f'<mfrac{" bevelled=%strue%s"%(chr(34),chr(34)) if ty=="skw" else " linethickness=%s0%s"%(chr(34),chr(34)) if ty=="noBar" else ""}>{g("num")}{g("den")}</mfrac>'
    if t=='d':
        pr=c.find(M+'dPr'); 
        def at(k,d):
            x=pr.find(M+k) if pr is not None else None
            return d if x is None else x.get(M+'val','')
        b,e=at('begChr','('),at('endChr',')')
        big='true' if any(True for k in ('m','f','nary') for _ in c.iter(M+k)) else 'false'   # скобки одного роста, если внутри нет дробей/матриц
        o=lambda ch,f:f'<mo stretchy="{big}" form="{f}" fence="true">{ch}</mo>' if ch else ''
        es=c.findall(M+'e'); sep=f'<mo>{at("sepChr","|")}</mo>'
        return '<mrow>'+o(b,'prefix')+sep.join(row(x) for x in es)+o(e,'postfix')+'</mrow>'
    if t=='m':
        al='left' if any(x.get(M+'val')=='left' for x in c.iter(M+'mcJc')) else 'center'
        return f'<mtable columnalign="{al}" rowspacing="0.12em" columnspacing="1em">'+''.join('<mtr>'+''.join(f'<mtd>{seq(x)}</mtd>' for x in r.findall(M+'e'))+'</mtr>' for r in c.findall(M+'mr'))+'</mtable>'
    if t=='nary':
        pr=c.find(M+'naryPr'); ch=pr.find(M+'chr'); ch=ch.get(M+'val') if ch is not None else '∫'
        lim=pr.find(M+'limLoc'); und=lim is not None and lim.get(M+'val')=='undOvr'
        T='munderover' if und else 'msubsup'
        return f'<mrow><{T}><mo movablelimits="false" largeop="true">{ch}</mo>{g("sub")}{g("sup")}</{T}>{g("e")}</mrow>'
    raise ValueError(t)
def wrap(its,disp): return f'<math xmlns="http://www.w3.org/1998/Math/MathML"><mstyle displaystyle="{"true" if disp else "false"}">'+''.join(e for _,e in its)+'</mstyle></math>'
def txt(m): return ''.join(x.text or '' for x in m.iter(M+'t'))

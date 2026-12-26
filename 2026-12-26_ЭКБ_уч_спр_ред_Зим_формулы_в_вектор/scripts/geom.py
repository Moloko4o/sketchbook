import sys; sys.path.insert(0,'/home/claude/w2')
from omml import *
def size(m):
    c=Counter(e.get(W+'val') for e in m.iter(W+'sz')); return int(c.most_common(1)[0][0])/2
def container(m):
    """ширина места под формулу, pt"""
    a=m.getparent(); ind=0
    while a is not None:
        if a.tag==W+'p':
            i=a.find(W+'pPr/'+W+'ind')
            if i is not None: ind=sum(max(0,int(i.get(W+k) or 0)) for k in('left','right'))/20
        if a.tag==W+'tc':
            w=a.find(W+'tcPr/'+W+'tcW')
            tbl=a.getparent().getparent(); mar=5.4*2
            for x in tbl.iterfind(W+'tblPr/'+W+'tblCellMar/*'):
                pass
            cm=tbl.find(W+'tblPr/'+W+'tblCellMar')
            if cm is not None:
                mar=sum(int(cm.find(W+k).get(W+'w'))/20 if cm.find(W+k) is not None else 5.4 for k in('left','right'))
            if w is not None and w.get(W+'type')=='dxa' : return 'cell',int(w.get(W+'w'))/20-mar-ind
            return 'cell?',None
        if a.tag==W+'txbxContent':
            sh=a.getparent().getparent(); mm=re.search(r'(?:^|;)width:([\d.]+)pt',sh.get('style') or '')
            return 'box',(float(mm.group(1))-14.4-ind) if mm else None
        a=a.getparent()
    return 'page',(8392-964*2)/20-ind

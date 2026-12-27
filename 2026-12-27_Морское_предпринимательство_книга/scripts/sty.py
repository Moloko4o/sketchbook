import struct,re
b=open('tpl.indd','rb').read()
def ustr(p):
    # InDesign packed string: u16 total chars, then segments: 0x40 cnt ascii | xx 80 utf16
    return None
def props(p,end):
    out={}
    while p<end-12:
        pid,tl,cnt=struct.unpack_from('<IHH',b,p)
        if 0x1b00<=pid<0x60000 and cnt==1 and 6<=tl<600:
            ty,l=struct.unpack_from('<IH',b,p+8)
            if l+8==tl or l+6==tl or l==tl-8:
                d=b[p+14:p+14+l]
                if l==8: v=struct.unpack('<d',d)[0]; v=round(v,4) if abs(v)<1e6 and (v==0 or abs(v)>1e-9) else d.hex()
                elif l==4: v=struct.unpack('<i',d)[0]
                elif l==2: v=struct.unpack('<h',d)[0]
                else: v=d[:60]
                out[pid]=(ty,v); p+=8+tl-0 if False else 6+2+tl-2 if False else 14+l; continue
        p+=1
    return out
def names():
    r=[]
    for m in re.finditer(rb'\x02\x07([\x01-\x60])\x00',b[330000:480000]):
        p=330000+m.start()+2; n=struct.unpack_from('<H',b,p)[0]; q=p+2; s=''
        try:
            while len(s)<n:
                c=b[q]; f=b[q+1]
                if f==0x40: s+=b[q+2:q+2+c].decode('latin1'); q+=2+c
                elif f==0x80: s+=b[q+2:q+2+2*c].decode('utf-16le'); q+=2+2*c
                else: raise ValueError
                if c==0: raise ValueError
        except Exception: continue
        r.append((p,q,s))
    return r
if __name__=='__main__':
    N=names(); N=[x for x in N if not re.match(r'^[$\w]{1,2}[0-9a-f-]{30,}|.*[0-9a-f]{8}-[0-9a-f]{4}',x[2])]
    for i,(p,q,s) in enumerate(N):
        e=N[i+1][0] if i+1<len(N) else q+1500
        P=props(q,min(e,q+3000)); print(p,repr(s),len(P),b[p-60:p].hex() if 0 else '')

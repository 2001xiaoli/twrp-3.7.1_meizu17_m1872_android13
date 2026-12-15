import struct
class Ext4:
    def __init__(s,path,base=0,size=None):
        s.base=base; s.f=open(path,'rb'); s.f.seek(base+1024); sb=s.f.read(1024)
        assert struct.unpack('<H',sb[56:58])[0]==0xef53
        s.bs=1024<<struct.unpack('<I',sb[24:28])[0]
        s.ipg=struct.unpack('<I',sb[40:44])[0]
        s.isz=struct.unpack('<H',sb[88:90])[0]
        s.dsz=64 if (struct.unpack('<I',sb[96:100])[0]&0x80) else 32
        s.first_data=struct.unpack('<I',sb[20:24])[0]
        s.f.seek((s.first_data+1)*s.bs); s.gd=s.f.read(s.dsz*128)
    def rd(s,off,n): s.f.seek(s.base+off); return s.f.read(n)
    def inode(s,ino):
        g,i=divmod(ino-1,s.ipg)
        itab=struct.unpack('<I',s.gd[g*s.dsz+8:g*s.dsz+12])[0]
        return s.rd(itab*s.bs+i*s.isz,s.isz)
    def _leaf(s,buf):
        magic,ent,mx,dep,gen=struct.unpack('<HHHHI',buf[:12])
        assert magic==0xf30a
        out=[]
        for k in range(ent):
            lblk,ln,hi,lo=struct.unpack('<IHHI',buf[12+k*12:24+k*12])
            out.append((lblk,ln,hi,lo))
        return out,dep
    def bmap(s,ino):
        ind=s.inode(ino); ib=ind[40:100]
        magic,ent,mx,dep,gen=struct.unpack('<HHHHI',ib[:12])
        res={}
        if magic!=0xf30a:   # 非extent小文件: 直接块指针
            ptrs=struct.unpack('<15I',ib)
            for k,p in enumerate(ptrs):
                if p: res[k]=(p,1)
            return res,ind
        if dep==0:
            for lblk,ln,hi,lo in s._leaf(ib)[0]:
                res[lblk]=((hi<<32)|lo, ln if ln<=32768 else ln-32768)
        else:
            for k in range(ent):
                lblk,llo,lhi,un=struct.unpack('<IIHH',ib[12+k*12:24+k*12])
                leaf=s.rd(((lhi<<32)|llo)*s.bs,s.bs)
                if len(leaf)<s.bs: continue
                for l2,n2,h2,lo2 in s._leaf(leaf)[0]:
                    res[l2]=((h2<<32)|lo2, n2 if n2<=32768 else n2-32768)
        return res,ind
    def read_file(s,ino):
        m,ind=s.bmap(ino)
        size=struct.unpack('<I',ind[4:8])[0]|(struct.unpack('<I',ind[108:112])[0]<<32)
        out=bytearray()
        for lblk in sorted(m):
            st,ln=m[lblk]
            out+=s.rd(st*s.bs,ln*s.bs)
        return bytes(out[:size]),ind
    def listdir(s,ino):
        data,_=s.read_file(ino); p=0; out=[]
        while p+8<=len(data):
            di,rec,nl,ft=struct.unpack('<IHBB',data[p:p+8])
            if rec==0: break
            nm=data[p+8:p+8+nl].decode('utf8','replace')
            if di and nm not in ('.','..'): out.append((nm,di,ft))
            p+=rec
        return out
    def lookup(s,path):
        ino=2
        for part in [x for x in path.split('/') if x]:
            hit=[i for n,i,_ in s.listdir(ino) if n==part]
            if not hit: return None
            ino=hit[0]
        return ino

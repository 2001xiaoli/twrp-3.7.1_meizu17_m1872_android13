import sys,os
sys.path.insert(0,'.')
from ext4 import Ext4
from elf import needed
W="/Users/lhj/WorkBuddy/spaces/2026_12_14_14-22-38/twrp13"
V=Ext4(f"{W}/work/vendor.img")
def vget(p):
    i=V.lookup(p); return V.read_file(i)[0] if i else None
def ramdisk_names(cpio):
    b=open(cpio,'rb').read(); o=0; s={}
    while True:
        f=[int(b[o+6+i*8:o+6+(i+1)*8],16) for i in range(13)]
        nm=b[o+110:o+110+f[11]-1].decode(); q=(o+110+f[11]+3)&~3; d=b[q:q+f[6]]; q=(q+f[6]+3)&~3
        if nm=="TRAILER!!!": return s
        s[nm.split('/')[-1]]=nm; o=q
tmp=f"{W}/work/tmpkm"; os.makedirs(tmp,exist_ok=True)
def deps(name,blob):
    p=os.path.join(tmp,name); open(p,'wb').write(blob); return needed(p) or []
def build(cpio_path, seeds):
    have=ramdisk_names(cpio_path); out={}; q=list(seeds); seen=set(); missing=[]
    while q:
        n=q.pop()
        if n in seen: continue
        seen.add(n)
        blob=vget("/lib64/"+n)
        if not blob:
            if n not in have: missing.append(n)
            continue
        if n not in out: out[n]=blob
        for x in deps(n,blob):
            q.append(x)
    return out,missing

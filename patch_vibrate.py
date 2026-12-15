import struct
def patch(blob, sym=b"_Z7vibratei", verbose=True):
    d=bytearray(blob)
    if d[:4]!=b'\x7fELF': return bytes(d),False
    e_phoff=struct.unpack('<Q',d[32:40])[0]; e_phentsize=struct.unpack('<H',d[54:56])[0]; e_phnum=struct.unpack('<H',d[56:58])[0]
    e_shoff=struct.unpack('<Q',d[40:48])[0]; e_shentsize=struct.unpack('<H',d[58:60])[0]; e_shnum=struct.unpack('<H',d[60:62])[0]
    e_shstrndx=struct.unpack('<H',d[62:64])[0]
    loads=[];dyn=None
    for i in range(e_phnum):
        o=e_phoff+i*e_phentsize
        t,fl,off,va,pa,fs,ms,al=struct.unpack('<IIQQQQQQ',d[o:o+56])
        if t==1: loads.append((va,off,fs))
        if t==2: dyn=(off,fs)
    sec=lambda i: struct.unpack('<IIQQQQIIQQ',d[e_shoff+i*e_shentsize:e_shoff+i*e_shentsize+64])
    shstr=sec(e_shstrndx); sbase=shstr[4]
    def nm(off): return d[sbase+off:d.index(b'\0',sbase+off)].decode()
    dsym=dstr=None
    for i in range(e_shnum):
        s=sec(i); n=nm(s[0])
        if n=='.dynsym': dsym=s
        if n=='.dynstr': dstr=s
    if not dsym: return bytes(d),False
    symoff, symsz, symentsz, strlink = dsym[4], dsym[5], dsym[9], dsym[6]
    stroff=sec(strlink)[4]
    def sname(o): return d[stroff+o:d.index(b'\0',stroff+o)]
    for i in range(symsz//symentsz):
        o=symoff+i*symentsz
        st_name,st_info,st_other,st_shndx,st_val,st_size=struct.unpack('<IBBHQQ',d[o:o+24])
        if st_name and sname(st_name)==sym and st_shndx!=0:
            off=None
            for va,fo,fs in loads:
                if va<=st_val<va+fs: off=fo+(st_val-va); break
            if off is None: continue
            if verbose: print(f"   符号 {sym.decode()} vaddr=0x{st_val:x} file_off=0x{off:x} size={st_size} 现字节={bytes(d[off:off+8]).hex()}")
            d[off:off+8]=bytes.fromhex("e0031f2ac0035fd6")   # mov w0, wzr ; ret
            if verbose: print(f"   -> 已改写 {bytes(d[off:off+8]).hex()}")
            return bytes(d),True
    return bytes(d),False

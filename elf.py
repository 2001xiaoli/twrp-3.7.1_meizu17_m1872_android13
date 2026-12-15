import struct
def needed(path):
    d=open(path,'rb').read()
    if d[:4]!=b'\x7fELF': return None
    is64=d[4]==2
    e_phoff=struct.unpack('<Q',d[32:40])[0] if is64 else struct.unpack('<I',d[28:32])[0]
    e_phentsize=struct.unpack('<H',d[54:56])[0]
    e_phnum=struct.unpack('<H',d[56:58])[0]
    loads=[];dyn=None
    for i in range(e_phnum):
        o=e_phoff+i*e_phentsize
        if is64:
            p_type,p_flags,p_offset,p_vaddr,p_paddr,p_filesz,p_memsz,p_align=struct.unpack('<IIQQQQQQ',d[o:o+56])
        else:
            p_type,p_offset,p_vaddr,p_paddr,p_filesz,p_memsz,p_flags,p_align=struct.unpack('<IIIIIIII',d[o:o+32])
        if p_type==1: loads.append((p_vaddr,p_offset,p_filesz))
        if p_type==2: dyn=(p_offset,p_filesz)
    if not dyn: return []
    out=[];strtab=None;strsz=0
    ents=[]
    o,sz=dyn
    step=16 if is64 else 8
    for i in range(sz//step):
        if is64: tag,val=struct.unpack('<qQ',d[o+i*16:o+i*16+16])
        else: tag,val=struct.unpack('<iI',d[o+i*8:o+i*8+8])
        if tag==0: break
        ents.append((tag,val))
    for tag,val in ents:
        if tag==5: strtab=val   # DT_STRTAB vaddr
    if strtab is None: return []
    # vaddr -> offset
    base=None
    for v,off,fsz in loads:
        if v<=strtab<v+fsz: base=off+(strtab-v); break
    if base is None: return []
    for tag,val in ents:
        if tag==1:
            e=d.index(b'\0',base+val)
            out.append(d[base+val:e].decode())
    return out

def patch(blob):
    d=bytearray(blob); n=0
    # mov w1,#1 ; mov w2,#-1  → 把 w2 改成 #0x10 (16ms)
    old=bytes.fromhex("21008052" "02008012")
    new=bytes.fromhex("21008052" "02028052")
    i=d.find(old)
    while i>=0:
        d[i+4:i+8]=new[4:8]; n+=1
        i=d.find(old,i+8)
    return bytes(d),n

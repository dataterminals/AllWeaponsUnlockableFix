import json, struct

# --- CityHash64 (Google CityHash v1.1) port, enough for FPackageId ---
k0=0xc3a5c85c97cb3127; k1=0xb492b66fbe98f273; k2=0x9ae16a3b2f90404f
M=(1<<64)-1
def u64(x): return x & M
def rot(v,s): return u64((v>>s)|(v<<(64-s))) if s else v
def fetch64(b,i): return struct.unpack_from("<Q",b,i)[0]
def fetch32(b,i): return struct.unpack_from("<I",b,i)[0]
def smix(v): return u64(v ^ (v>>47))
def hash128to64(lo,hi):
    kMul=0x9ddfea08eb382d69
    a=u64((lo^hi)*kMul); a^=a>>47
    b=u64((hi^a)*kMul); b^=b>>47; b=u64(b*kMul); return b
def hashlen16(u,v): return hash128to64(u,v)
def hashlen16_m(u,v,mul):
    a=u64((u^v)*mul); a^=a>>47
    b=u64((v^a)*mul); b^=b>>47; b=u64(b*mul); return b
def hashlen0to16(b,s,length):
    if length>=8:
        mul=u64(k2+length*2); a=u64(fetch64(b,s)+k2); c=fetch64(b,s+length-8)
        c=u64(rot(c,37)*mul); c=u64(c*mul)   # placeholder; use proper below
    # proper implementation:
    if length>=8:
        mul=u64(k2+length*2)
        a=u64(fetch64(b,s)+k2)
        c=fetch64(b,s+length-8)
        d=fetch64(b,s+length-8)
        c=u64(rot(d,37)*mul + a)
        d2=u64((rot(a,25)+d)*mul)
        return hashlen16_m(c,d2,mul)
    if length>=4:
        mul=u64(k2+length*2)
        a=fetch32(b,s)
        return hashlen16_m(u64(length + (a<<3)), fetch32(b,s+length-4), mul)
    if length>0:
        a=b[s]; bb=b[s+(length>>1)]; c=b[s+length-1]
        y=u64(a + (bb<<8)); z=u64(length + (c<<2))
        return u64(smix(u64(y*k2 ^ z*k0))*k2)
    return k2
def weakhashlen32seeds(b,s,a,bb):
    w=fetch64(b,s); x=fetch64(b,s+8); y=fetch64(b,s+16); z=fetch64(b,s+24)
    a=u64(a+w); bb=u64(rot(u64(bb+a+z),21))
    c=a; a=u64(a+x); a=u64(a+y)
    bb=u64(bb+rot(a,44))
    return (u64(a+z), u64(bb+c))
def cityhash64(b):
    s=0; length=len(b)
    if length<=32:
        if length<=16: return hashlen0to16(b,0,length)
        # 17..32
        mul=u64(k2+length*2)
        a=u64(fetch64(b,0)+k1)
        bb=fetch64(b,8)
        c=fetch64(b,length-8)
        d=fetch64(b,length-16)
        return hashlen16_m(u64(rot(u64(a+bb),43)+rot(c,30)+d),
                           u64(a+rot(u64(bb+k2),18)+c), mul)
    if length<=64:
        mul=u64(k2+length*2)
        a=u64(fetch64(b,0)*k2); bb=fetch64(b,8)
        c=fetch64(b,length-24); d=fetch64(b,length-32)
        e=u64(fetch64(b,16)*k2); f=u64(fetch64(b,24)*9)
        g=fetch64(b,length-8); h=u64(fetch64(b,length-16)*mul)
        u=u64(rot(u64(a+g),43)+ (rot(bb,30)+c)*9)
        v=u64(((a+g)^d)+f+1)
        w=u64(struct.unpack("<q",struct.pack("<Q",u64((u+v)*mul)))[0] & M)  # bswap64
        w=u64( ( ( (u+v)*mul ) & M ) )
        import struct as _s
        w=_s.unpack("<Q",_s.pack(">Q",u64((u+v)*mul)))[0]
        x=u64(rot(u64(e+f),42)+c)
        y=u64((_s.unpack("<Q",_s.pack(">Q",u64((v+w)*mul)))[0] + g)*mul)
        z=u64(e+f+c)
        a2=u64(_s.unpack("<Q",_s.pack(">Q",u64((x+z)*mul + y)))[0] + bb)
        b2=u64(smix(u64((z+a2)*mul + d + h))*mul)
        return u64(b2 + x)
    # length > 64
    import struct as _s
    def bswap(v): return _s.unpack("<Q",_s.pack(">Q",u64(v)))[0]
    x=fetch64(b,length-40)
    y=u64(fetch64(b,length-16)+fetch64(b,length-56))
    z=hashlen16(u64(fetch64(b,length-48)+length), fetch64(b,length-24))
    v=weakhashlen32seeds(b,length-64,length,z)
    w=weakhashlen32seeds(b,length-32,u64(y+k1),x)
    x=u64(x*k1 + fetch64(b,0))
    length2=(length-1) & ~63
    s=0
    while True:
        x=u64(rot(u64(x+y+v[0]+fetch64(b,s+8)),37)*k1)
        y=u64(rot(u64(y+v[1]+fetch64(b,s+48)),42)*k1)
        x^=w[1]
        y=u64(y+v[0]+fetch64(b,s+40))
        z=u64(rot(u64(z+w[0]),33)*k1)
        v=weakhashlen32seeds(b,s,u64(v[1]*k1),u64(x+w[0]))
        w=weakhashlen32seeds(b,s+32,u64(z+w[1]),u64(y+fetch64(b,s+16)))
        z,x=x,z
        s+=64; length2-=64
        if length2==0: break
    return hashlen16(u64(hashlen16(v[0],w[0])+u64(smix(y)*k1)+z),
                     u64(hashlen16(v[1],w[1])+x))

def fpackageid(pkgname):
    data=pkgname.lower().encode("utf-16-le")
    return cityhash64(data)

# sanity: CityHash64("") should be k2
assert cityhash64(b"")==k2, hex(cityhash64(b""))

store=json.load(open(r"H:/Github Repositories/AllWeaponsUnlockableFix/work/mod-pakstore.json"))
print(f"{'PACKAGE':70s} {'MOD chunk id':18s} {'computed FPackageId':18s} match")
allok=True
for e in store["oplog"]["entries"]:
    name=e["packagestoreentry"]["packagename"]
    cid=e["packagedata"][0]["id"]           # 8-byte id + 4-byte chunk idx (hex)
    idhex=cid[:16]
    comp=fpackageid(name)
    comphex=struct.pack("<Q",comp).hex()   # little-endian, same byte order as the utoc chunk id
    ok = (comphex==idhex)
    allok &= ok
    print(f"{name[-68:]:70s} {idhex:18s} {comphex:18s} {'OK' if ok else 'MISMATCH'}")
print()
print("ALL 8 MOD FPackageIds == canonical CityHash64 of the /Game path:", allok)

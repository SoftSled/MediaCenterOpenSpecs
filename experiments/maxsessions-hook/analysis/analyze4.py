import pefile, capstone, struct

PATH = r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe = pefile.PE(PATH, fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
base = pe.OPTIONAL_HEADER.ImageBase
data = open(PATH,"rb").read()
secs=[(s.Name.rstrip(b"\x00").decode(errors="replace"),base+s.VirtualAddress,s.Misc_VirtualSize,
       s.PointerToRawData,s.SizeOfRawData,s.Characteristics) for s in pe.sections]
def v2o(va):
    for n,va0,vs,ro,rs,ch in secs:
        if va0<=va<va0+vs:
            o=ro+(va-va0); return o if o<ro+rs else None
    return None
def o2v(off):
    for n,va,vs,ro,rs,ch in secs:
        if ro<=off<ro+rs: return va+(off-ro)
    return None

def literal_start_va(mid_off):
    s=mid_off
    while s-2>=0 and data[s-2:s]!=b"\x00\x00" and mid_off-s<600: s-=2
    return o2v(s), s
def wstr_off(o):
    e=o
    while e+2<=len(data) and data[e:e+2]!=b"\x00\x00" and e-o<600: e+=2
    return data[o:e].decode("utf-16le","replace")

# full-literal START VAs for every MaxSessions occurrence
starts={}
i=data.find("MaxSessions".encode("utf-16le"))
while i!=-1:
    va=o2v(i)
    if va and va<0x180140000:
        sva,soff=literal_start_va(i)
        starts[sva]=wstr_off(soff)
    i=data.find("MaxSessions".encode("utf-16le"),i+1)
print("== full policy-name literals (start VA) ==")
for sva,txt in starts.items(): print(f"  0x{sva:X}: \"{txt}\"")

# slc ascii (short pattern)
slc=[]
i=data.find(b"SLGetWindowsInformation")
while i!=-1:
    va=o2v(i)
    if va: slc.append((va, data[i:i+40].split(b'\x00')[0].decode('latin1')))
    i=data.find(b"SLGetWindowsInformation",i+1)
print("== SLGetWindowsInformation* ascii ==")
for va,t in slc: print(f"  0x{va:X}: {t}")

# xref map from clean per-function disasm
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.detail=True
RIP=capstone.x86.X86_REG_RIP
xref={}; funcs=[]
for e in pe.DIRECTORY_ENTRY_EXCEPTION:
    b=base+e.struct.BeginAddress; en=base+e.struct.EndAddress
    if en>b and en-b<0x20000: funcs.append((b,en))
for b,en in funcs:
    o=v2o(b)
    if o is None: continue
    for ins in md.disasm(data[o:o+(en-b)],b):
        for op in ins.operands:
            if op.type==capstone.x86.X86_OP_MEM and op.mem.base==RIP:
                t=ins.address+ins.size+op.mem.disp
                xref.setdefault(t,[]).append(ins.address)
def func_of(va):
    for b,en in funcs:
        if b<=va<en: return (b,en)
    return None
def disfunc(b,en,marks):
    o=v2o(b)
    for ins in md.disasm(data[o:o+(en-b)],b):
        print(f"    0x{ins.address:X}: {ins.mnemonic:8} {ins.op_str}"+("  <<<" if ins.address in marks else ""))

allrefs=[]
print("\n== xrefs to policy-name literals ==")
for sva,txt in starts.items():
    rs=xref.get(sva,[])
    allrefs+=rs
    print(f"  name 0x{sva:X}: {['0x%X'%a for a in rs]}")
print("\n== xrefs to SLGetWindowsInformation ascii ==")
for va,t in slc:
    rs=xref.get(va,[])
    print(f"  0x{va:X} {t}: {['0x%X'%a for a in rs]}")

print("\n== functions reading a MaxSessions policy name ==")
seen=set()
for a in allrefs:
    f=func_of(a)
    if not f or f in seen: continue
    seen.add(f)
    print(f"\n-- func 0x{f[0]:X}..0x{f[1]:X} --")
    disfunc(f[0],f[1],set(allrefs))

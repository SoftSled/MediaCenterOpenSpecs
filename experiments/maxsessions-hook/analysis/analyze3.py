import pefile, capstone, struct

PATH = r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe = pefile.PE(PATH, fast_load=True)
pe.parse_data_directories(directories=[
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION'],
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
    pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT'],
])
base = pe.OPTIONAL_HEADER.ImageBase
data = open(PATH, "rb").read()
secs = [(s.Name.rstrip(b"\x00").decode(errors="replace"), base+s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Characteristics)
        for s in pe.sections]
def v2o(va):
    for n,va0,vs,ro,rs,ch in secs:
        if va0 <= va < va0+vs:
            o=ro+(va-va0); return o if o<ro+rs else None
    return None
def o2v(off):
    for n,va,vs,ro,rs,ch in secs:
        if ro<=off<ro+rs: return va+(off-ro)
    return None
def wstr(va):
    o=v2o(va)
    if o is None: return ""
    e=o
    while e+2<=len(data) and data[e:e+2]!=b"\x00\x00" and e-o<400: e+=2
    return data[o:e].decode("utf-16le","replace")

# target string VAs
def find_all(pat, limit_hi=0x180140000):
    out=[]; i=data.find(pat)
    while i!=-1:
        va=o2v(i)
        if va and va<limit_hi: out.append(va)
        i=data.find(pat,i+1)
    return out
maxses = find_all("MaxSessions".encode("utf-16le"))
slc_ascii = find_all(b"SLGetWindowsInformationDWORD\x00", 0x180140000)
print("MaxSessions string VAs:", [hex(v) for v in maxses])
print("SLGetWindowsInformationDWORD ascii VAs:", [hex(v) for v in slc_ascii])
for v in maxses: print(f'  0x{v:X}: "{wstr(v)}"')

# build xref map from clean per-function disasm (.pdata unwind table)
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail=True
RIP = capstone.x86.X86_REG_RIP
xref = {}      # target_va -> list of (insn_va, text)
insn_at = {}   # insn_va -> text
funcs = []
for e in pe.DIRECTORY_ENTRY_EXCEPTION:
    b = base+e.struct.BeginAddress; en = base+e.struct.EndAddress
    if en>b and en-b<0x20000: funcs.append((b,en))
print(f"\nfunctions in .pdata: {len(funcs)}")
for b,en in funcs:
    o=v2o(b)
    if o is None: continue
    code=data[o:o+(en-b)]
    for ins in md.disasm(code,b):
        insn_at[ins.address]=f"{ins.mnemonic} {ins.op_str}"
        for op in ins.operands:
            if op.type==capstone.x86.X86_OP_MEM and op.mem.base==RIP:
                t=ins.address+ins.size+op.mem.disp
                xref.setdefault(t,[]).append((ins.address,f"{ins.mnemonic} {ins.op_str}"))

def show_xrefs(va,label):
    print(f"\n== xrefs to {label} (0x{va:X}) ==")
    for a,t in xref.get(va,[]): print(f"  0x{a:X}: {t}")
    return [a for a,_ in xref.get(va,[])]

refs=[]
for v in maxses: refs += show_xrefs(v, "MaxSessions name")
for v in slc_ascii: show_xrefs(v, "SLGetWindowsInformationDWORD ascii")

# which function contains an address
def func_of(va):
    for b,en in funcs:
        if b<=va<en: return (b,en)
    return None
def disasm_func(b,en,marks=()):
    o=v2o(b)
    for ins in md.disasm(data[o:o+(en-b)], b):
        print(f"    0x{ins.address:X}: {ins.mnemonic:8} {ins.op_str}" + ("  <<<" if ins.address in marks else ""))

print("\n== function(s) that read a MaxSessions name ==")
seen=set()
for a in refs:
    f=func_of(a)
    if not f or f in seen: continue
    seen.add(f)
    print(f"\n-- func 0x{f[0]:X}..0x{f[1]:X} (reads name at 0x{a:X}) --")
    disasm_func(f[0],f[1],marks=set(refs))

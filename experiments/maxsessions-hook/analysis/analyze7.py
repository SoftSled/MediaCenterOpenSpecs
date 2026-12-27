import pefile, capstone

PATH=r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe=pefile.PE(PATH,fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXCEPTION']])
base=pe.OPTIONAL_HEADER.ImageBase
data=open(PATH,"rb").read()
secs=[(s.Name.rstrip(b"\x00").decode(errors="replace"),base+s.VirtualAddress,s.Misc_VirtualSize,
       s.PointerToRawData,s.SizeOfRawData,s.Characteristics) for s in pe.sections]
def v2o(va):
    for n,va0,vs,ro,rs,ch in secs:
        if va0<=va<va0+vs:
            o=ro+(va-va0); return o if o<ro+rs else None
    return None
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.detail=True
RIP=capstone.x86.X86_REG_RIP
def dis(start,length,marks=()):
    o=v2o(start)
    for ins in md.disasm(data[o:o+length],start):
        b=' '.join('%02X'%x for x in ins.bytes)
        tgt=''
        for op in ins.operands:
            if op.type==capstone.x86.X86_OP_MEM and op.mem.base==RIP:
                tgt=f"  ; [rip]->0x{ins.address+ins.size+op.mem.disp:X}"
        print(f"  0x{ins.address:X}: {b:<22} {ins.mnemonic:8} {ins.op_str}{tgt}"+("  <<<" if ins.address in marks else ""))

print("== ce0ad219 success/use path 0x1800C1C13 ==")
dis(0x1800C1C13,0x60)
print("\n== cd051c59 success/use path 0x1800C21D3 ==")
dis(0x1800C21D3,0x40)

# build xref map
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
                xref.setdefault(t,[]).append((ins.address,f"{ins.mnemonic} {ins.op_str}"))
def func_of(va):
    for b,en in funcs:
        if b<=va<en: return b
    return None
import sys
# globals written in the two success paths will be printed above; also pre-scan
# candidate globals in .data range and show their readers if asked via argv
for g in [int(x,16) for x in sys.argv[1:]]:
    print(f"\n== xrefs to global 0x{g:X} ==")
    for a,t in xref.get(g,[]):
        f=func_of(a); print(f"  0x{a:X} (func 0x{f:X}): {t}" if f else f"  0x{a:X}: {t}")

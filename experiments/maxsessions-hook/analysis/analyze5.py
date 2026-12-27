import pefile, capstone

PATH=r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe=pefile.PE(PATH,fast_load=True)
pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_IMPORT'],
                                       pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT']])
base=pe.OPTIONAL_HEADER.ImageBase
data=open(PATH,"rb").read()
secs=[(s.Name.rstrip(b"\x00").decode(errors="replace"),base+s.VirtualAddress,s.Misc_VirtualSize,
       s.PointerToRawData,s.SizeOfRawData) for s in pe.sections]
def v2o(va):
    for n,va0,vs,ro,rs in secs:
        if va0<=va<va0+vs:
            o=ro+(va-va0); return o if o<ro+rs else None
    return None

# map import thunks (IAT) -> name, for both normal and delay imports
iat={}
for attr in ('DIRECTORY_ENTRY_IMPORT','DIRECTORY_ENTRY_DELAY_IMPORT'):
    for d in getattr(pe,attr,[]) or []:
        dll=d.dll.decode('latin1') if d.dll else '?'
        for imp in d.imports:
            if imp.address: iat[imp.address]=f"{dll}!{(imp.name or b'').decode('latin1') if imp.name else 'ord%d'%(imp.ordinal or 0)}"

def wstr(va):
    o=v2o(va)
    if o is None: return None
    e=o
    while e+2<=len(data) and data[e:e+2]!=b"\x00\x00" and e-o<300: e+=2
    try:
        s=data[o:e].decode("utf-16le")
        if s.isprintable(): return s
    except: pass
    return None

md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.detail=True
RIP=capstone.x86.X86_REG_RIP
def ann(ins):
    for op in ins.operands:
        if op.type==capstone.x86.X86_OP_MEM and op.mem.base==RIP:
            t=ins.address+ins.size+op.mem.disp
            if t in iat: return f"  ; -> {iat[t]}"
            s=wstr(t)
            if s: return f'  ; -> "{s}"  @0x{t:X}'
            return f"  ; -> 0x{t:X}"
        if op.type==capstone.x86.X86_OP_IMM:
            pass
    if ins.mnemonic in ('call','jmp') and ins.operands and ins.operands[0].type==capstone.x86.X86_OP_IMM:
        return f"  ; -> 0x{ins.operands[0].imm:X}"
    return ""

def window(center, back, fwd, label):
    print(f"\n===== {label}: window around 0x{center:X} =====")
    start=center-back
    o=v2o(start)
    for ins in md.disasm(data[o:o+back+fwd], start):
        b=' '.join('%02X'%x for x in ins.bytes)
        mark='  <<<' if ins.address==center else ''
        print(f"  0x{ins.address:X}: {b:<24} {ins.mnemonic:8} {ins.op_str}{ann(ins)}{mark}")

window(0x1800C1A4A, 0x50, 0x70, "ce0ad219 MaxSessions read")
window(0x1800C200D, 0x50, 0x70, "cd051c59 MaxSessions read")
window(0x1800BA256, 0x80, 0x90, "runtime -MaxSessions name build")

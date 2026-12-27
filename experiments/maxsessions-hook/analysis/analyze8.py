import pefile, capstone
PATH=r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe=pefile.PE(PATH,fast_load=True)
base=pe.OPTIONAL_HEADER.ImageBase
data=open(PATH,"rb").read()
secs=[(base+s.VirtualAddress,s.Misc_VirtualSize,s.PointerToRawData,s.SizeOfRawData) for s in pe.sections]
def v2o(va):
    for va0,vs,ro,rs in secs:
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
        if ins.mnemonic in('call','jmp','je','jne','jge','jg','jle','jl','jbe','ja','jb','jae','js','jns') and ins.operands and ins.operands[0].type==capstone.x86.X86_OP_IMM:
            tgt=f"  ; -> 0x{ins.operands[0].imm:X}"
        print(f"  0x{ins.address:X}: {b:<22} {ins.mnemonic:8} {ins.op_str}{tgt}"+("  <<<" if ins.address in marks else ""))
print("== enforcement region in func 0x1800B9FAC (reads MaxSessions global 0x180135378 @ 0x1800BA04E) ==")
dis(0x1800BA020,0x110,marks={0x1800BA04E})

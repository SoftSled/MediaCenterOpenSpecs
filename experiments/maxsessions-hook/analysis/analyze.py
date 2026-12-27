import pefile, capstone, sys

PATH = r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe = pefile.PE(PATH, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
print(f"image base = 0x{base:X}")

# section map: (name, va, vsize, raw_off, raw_size)
secs = []
for s in pe.sections:
    secs.append((s.Name.rstrip(b"\x00").decode(errors="replace"),
                 base + s.VirtualAddress, s.Misc_VirtualSize,
                 s.PointerToRawData, s.SizeOfRawData, s.Characteristics))
    print(f"  {secs[-1][0]:8} va=0x{secs[-1][1]:X} vsize=0x{s.Misc_VirtualSize:X} rawoff=0x{s.PointerToRawData:X} rawsize=0x{s.SizeOfRawData:X}")

data = open(PATH, "rb").read()

def off_to_va(off):
    for n,va,vs,ro,rs,ch in secs:
        if ro <= off < ro+rs:
            return va + (off-ro)
    return None
def va_to_off(va):
    for n,va0,vs,ro,rs,ch in secs:
        if va0 <= va < va0+vs:
            o = ro + (va-va0)
            return o if o < ro+rs else None
    return None

targets = {
  "ascii SLGetWindowsInformationDWORD": b"SLGetWindowsInformationDWORD\x00",
  "utf16 full policy name": "TerminalServices-RemoteConnectionManager-8dc86f1d-9969-4379-91c1-06fe1dc60575-MaxSessions".encode("utf-16le"),
  "utf16 MaxSessions": "MaxSessions".encode("utf-16le"),
  "utf16 RemoteConnectionManager": "TerminalServices-RemoteConnectionManager".encode("utf-16le"),
}
string_vas = {}
print("\n== string locations ==")
for name, pat in targets.items():
    i = data.find(pat)
    while i != -1:
        va = off_to_va(i)
        print(f"  {name:36} off=0x{i:X} va=0x{va if va else 0:X}")
        if va: string_vas.setdefault(name, []).append(va)
        i = data.find(pat, i+1)

# xref scan of executable sections
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
md.detail = True
RIP = capstone.x86.X86_REG_RIP
want = set()
for vas in string_vas.values():
    want.update(vas)

print("\n== rip-relative xrefs to those strings ==")
xrefs = []
for n,va0,vs,ro,rs,ch in secs:
    if not (ch & 0x20000000):  # IMAGE_SCN_MEM_EXECUTE
        continue
    code = data[ro:ro+rs]
    for insn in md.disasm(code, va0):
        for op in insn.operands:
            if op.type == capstone.x86.X86_OP_MEM and op.mem.base == RIP:
                tgt = insn.address + insn.size + op.mem.disp
                if tgt in want:
                    which = [k for k,v in string_vas.items() if tgt in v][0]
                    xrefs.append((insn.address, which, f"{insn.mnemonic} {insn.op_str}"))
                    print(f"  0x{insn.address:X}  {insn.mnemonic} {insn.op_str}   -> {which}")

# disassemble a window around the full-policy-name xref(s)
def dis_window(va_start, va_end, mark):
    o = va_to_off(va_start)
    if o is None:
        print("   (no raw offset)"); return
    code = data[o:o+(va_end-va_start)]
    for insn in md.disasm(code, va_start):
        m = "  <<<" if insn.address == mark else ""
        print(f"    0x{insn.address:X}: {insn.mnemonic:7} {insn.op_str}{m}")

focus = [x for x in xrefs if "full policy name" in x[1]] or [x for x in xrefs if x[1]=="utf16 MaxSessions"]
print("\n== disasm windows around policy-name read site(s) ==")
for addr, which, _ in focus[:4]:
    print(f"\n-- around 0x{addr:X} ({which}) --")
    dis_window(addr-0x40, addr+0xC0, addr)

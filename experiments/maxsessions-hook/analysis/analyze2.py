import pefile, capstone, struct

PATH = r"C:\Claude-Projects\MediaCenterOpenSpecs\experiments\maxsessions-hook\analysis\termsrv.dll"
pe = pefile.PE(PATH, fast_load=True)
base = pe.OPTIONAL_HEADER.ImageBase
data = open(PATH, "rb").read()
secs = [(s.Name.rstrip(b"\x00").decode(errors="replace"), base+s.VirtualAddress,
         s.Misc_VirtualSize, s.PointerToRawData, s.SizeOfRawData, s.Characteristics)
        for s in pe.sections]

def off_to_va(off):
    for n,va,vs,ro,rs,ch in secs:
        if ro <= off < ro+rs: return va+(off-ro)
    return None
def va_to_off(va):
    for n,va0,vs,ro,rs,ch in secs:
        if va0 <= va < va0+vs:
            o = ro+(va-va0); return o if o < ro+rs else None
    return None

def wstr_at(va):
    o = va_to_off(va)
    if o is None: return ""
    # back up to start of this wide string
    s = o
    while s-2 >= 0 and data[s-2:s] != b"\x00\x00":
        s -= 2
        if o-s > 400: break
    e = o
    while e+2 <= len(data) and data[e:e+2] != b"\x00\x00":
        e += 2
        if e-s > 400: break
    try: return data[s:e].decode("utf-16le", errors="replace")
    except: return ""

# full wide literals that CONTAIN "MaxSessions"
print("== policy-name literals containing 'MaxSessions' ==")
maxses_vas = []
pat = "MaxSessions".encode("utf-16le")
i = data.find(pat)
while i != -1:
    va = off_to_va(i)
    if va and va < 0x180140000:   # skip .rsrc
        full = wstr_at(va)
        print(f"  va=0x{va:X}  \"{full}\"")
        maxses_vas.append((va, full))
    i = data.find(pat, i+1)

# pointers (8-byte) anywhere in the image that equal a MaxSessions-string VA
print("\n== pointer-table entries that point at those strings ==")
ptr_locs = []
want_str = {va for va,_ in maxses_vas}
for p in range(0, len(data)-8):
    q = struct.unpack_from("<Q", data, p)[0]
    if q in want_str:
        loc = off_to_va(p)
        if loc:
            ptr_locs.append(loc)
            print(f"  ptr@0x{loc:X} -> 0x{q:X}   (\"{dict(maxses_vas)[q][:60]}\")")

# robust rip-relative xref byte-scan over .text for a set of target VAs
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64); md.detail=True
def scan_xrefs(targets, label):
    print(f"\n== rip-relative refs in .text to {label} ==")
    hits = []
    for n,va0,vs,ro,rs,ch in secs:
        if not (ch & 0x20000000): continue
        for p in range(ro+3, ro+rs-4):
            disp = struct.unpack_from("<i", data, p)[0]
            nextva = off_to_va(p+4)
            if nextva is None: continue
            tgt = nextva + disp
            if tgt in targets:
                modrm = data[p-1]
                opc   = data[p-2]
                if (modrm & 0xC7) == 0x05 and opc in (0x8D,0x8B,0x89,0x3B,0x39,0xFF,0x15,0x05):
                    istart = p-2
                    if data[p-3] in (0x48,0x4C,0x4D,0x49,0x44,0x45): istart = p-3
                    va_i = off_to_va(istart)
                    hits.append((va_i, tgt))
    for va_i,tgt in hits:
        o = va_to_off(va_i)
        code = data[o:o+0x10]
        ins = next(md.disasm(code, va_i), None)
        print(f"  0x{va_i:X}: {ins.mnemonic+' '+ins.op_str if ins else '?'}   -> 0x{tgt:X}")
    return [h[0] for h in hits]

str_refs = scan_xrefs(want_str, "the MaxSessions strings directly")
ptr_refs = scan_xrefs(set(ptr_locs), "the pointer-table entries")

# disasm windows around the best candidates (prefer pointer-table refs)
md2 = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
def window(va, back=0x30, fwd=0xB0, mark=None):
    o = va_to_off(va-back)
    if o is None: return
    for ins in md2.disasm(data[o:o+back+fwd], va-back):
        print(f"    0x{ins.address:X}: {ins.mnemonic:7} {ins.op_str}" + ("  <<<" if mark and ins.address==mark else ""))

print("\n== windows around candidate read sites ==")
for va in (ptr_refs or str_refs)[:4]:
    print(f"\n-- around 0x{va:X} --")
    window(va, mark=va)

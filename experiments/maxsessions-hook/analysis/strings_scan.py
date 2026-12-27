import re, sys, os
KEYS = [b"mcx2host", b"mcxhost", b"ehshell", b"ehexthost", b"extender", b"userinit",
        b"shell", b"winlogon", b"/ext", b"mcx2", b".exe"]
FILES = [
    r"C:\Windows\ehome\mcrmgr.exe",
    r"C:\Windows\System32\Mcx2Svc.dll",
    r"C:\Windows\ehome\ehexthost.exe",
    r"C:\Windows\ehome\Mcx2Prov.exe",
]
def strings(data, minlen=4):
    out=[]
    # ascii
    for m in re.finditer(rb"[\x20-\x7e]{%d,}"%minlen, data):
        out.append(m.group())
    # utf-16le
    for m in re.finditer(rb"(?:[\x20-\x7e]\x00){%d,}"%minlen, data):
        out.append(m.group().decode("utf-16le").encode("latin1","replace"))
    return out

for f in FILES:
    if not os.path.exists(f):
        print(f"\n### {f}  -- MISSING"); continue
    data=open(f,"rb").read()
    ss=strings(data)
    hits=[s for s in ss if any(k in s.lower() for k in KEYS) and b".exe" in s.lower() or
          any(k in s.lower() for k in (b"mcx2host",b"ehshell",b"ehexthost",b"mcxhost",b"userinit",b"appsetup"))]
    # de-dup, keep order
    seen=set(); uniq=[]
    for s in hits:
        if s not in seen: seen.add(s); uniq.append(s)
    print(f"\n### {f}  ({len(data)} bytes) -- {len(uniq)} relevant strings")
    for s in uniq[:80]:
        try: print("   ", s.decode("latin1"))
        except: print("   ", s)

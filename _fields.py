import pathlib,re
files="ocusma odhead odline mhdish mhdisl mitmas mitwhl cfacil cmndiv mitfac fsledg".split()
for f in files:
    p=pathlib.Path("references/m3-reference/tables/%s.md"%f)
    t=p.read_text(encoding="utf-8")
    m=re.search(r"## Fields(.*?)Field provenance", t, re.S)
    print("="*20, f.upper(), "="*20)
    print(m.group(1).strip() if m else "NO FIELDS SECTION")

import json, glob, os

DUMP=r"H:/Github Repositories/AllWeaponsUnlockableFix/work/decode-out/dump"
TREE=r"H:/Github Repositories/AllWeaponsUnlockableFix/work/decode-out/dumptree/fulltree"

def rows(p):
    d=json.load(open(p,encoding="utf-8"))
    for e in d:
        if e.get("Type")=="DataTable": return e["Rows"]
    return {}

base=rows(os.path.join(DUMP,"base","WeaponsDetailsData.json"))
modf=glob.glob(os.path.join(TREE,"*WeaponsDetailsData__*.json"))[0]
mod=rows(modf)
print("mod file:",os.path.basename(modf))
bk=set(base); mk=set(mod)
print(f"BASE rows={len(bk)}  MOD rows={len(mk)}")
print("MISSING from mod (base-only):",sorted(bk-mk))
print("EXTRA in mod (mod-only):",sorted(mk-bk))
print()

# field-level diff of shared rows
shared=sorted(bk&mk)
def fields(r): return set(r.keys()) if isinstance(r,dict) else set()
# schema drift: fields present in base rows but absent in mod rows (and vice versa)
allbf=set(); allmf=set()
for k in shared:
    allbf|=fields(base[k]); allmf|=fields(mod[k])
print("Fields in BASE rows but NEVER in MOD rows (schema drift / blanked):",sorted(allbf-allmf))
print("Fields in MOD rows but NEVER in BASE rows:",sorted(allmf-allbf))
print()

changed={}
rows_changed=0
for k in shared:
    b=base[k]; m=mod[k]
    if not isinstance(b,dict) or not isinstance(m,dict): continue
    diffs={}
    for f in set(b)|set(m):
        bv=b.get(f,"<absent>"); mv=m.get(f,"<absent>")
        if json.dumps(bv,sort_keys=True)!=json.dumps(mv,sort_keys=True):
            diffs[f]=(bv,mv)
    if diffs:
        rows_changed+=1
        for f in diffs: changed[f]=changed.get(f,0)+1
print(f"Shared rows={len(shared)}  rows with ANY field diff={rows_changed}")
print("Per-field change frequency (field: #rows changed):")
for f,c in sorted(changed.items(),key=lambda x:-x[1]):
    print(f"   {c:3d}  {f}")
print()
# show a couple concrete examples for the top changed fields
top=[f for f,_ in sorted(changed.items(),key=lambda x:-x[1])][:6]
for f in top:
    print(f"--- examples of field '{f}' (base -> mod) ---")
    shown=0
    for k in shared:
        b=base[k].get(f,"<absent>"); m=mod[k].get(f,"<absent>")
        if json.dumps(b,sort_keys=True)!=json.dumps(m,sort_keys=True):
            bs=json.dumps(b)[:90]; ms=json.dumps(m)[:90]
            print(f"   {k}: {bs}  ->  {ms}")
            shown+=1
        if shown>=4: break
    print()

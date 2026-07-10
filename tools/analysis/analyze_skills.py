import json, os, re, glob

DUMP = r"H:/Github Repositories/AllWeaponsUnlockableFix/work/decode-out/dump"
TREE = r"H:/Github Repositories/AllWeaponsUnlockableFix/work/decode-out/dumptree/fulltree"
BASELIST = r"H:/Github Repositories/AllWeaponsUnlockableFix/work/decode-out/base-list/filelist.txt"

paths=set(); basenames=set()
for line in open(BASELIST, encoding="utf-8", errors="replace"):
    p=line.strip()
    if not p.lower().endswith(".uasset"): continue
    noext=p[:-7]
    paths.add(re.sub(r"^ForeverWinter/Content/","/Game/",noext,flags=re.I).lower())
    basenames.add(os.path.basename(noext).lower())

def get_skill(path):
    d=json.load(open(path,encoding="utf-8"))
    for e in d:
        if "ChildSkills" in (e.get("Properties") or {}): return e
    return d[0] if d else {}

def child_refs(e):
    out=[]; nulls=0
    for c in (e.get("Properties",{}) or {}).get("ChildSkills",[]) or []:
        if not isinstance(c,dict): nulls+=1; out.append(("<null>","null")); continue
        m=re.search(r"'([^']+)'",c.get("ObjectName","")); nm=m.group(1) if m else c.get("ObjectName","")
        ap=re.sub(r"\.\d+$","",c.get("ObjectPath","")); out.append((nm,ap))
    return out,nulls

def resolves(nm,ap):
    return (ap.lower() in paths) or (nm.lower() in basenames)

ROOTS=["SD_Skill_EarlyAccess_BagMan_Root","GA_Skill_EarlyAccess_Gunhead_Root",
       "SD_Skill_EarlyAccess_Gunhead_Root","SD_Skill_EarlyAccess_MaskMan_Root",
       "SD_Skill_EarlyAccess_OldMan_Root","SD_Skill_EarlyAccess_ScavGirl_ROOT",
       "SD_Skill_EarlyAccess_Shaman_Root"]

total_dangling=0
for root in ROOTS:
    basef=os.path.join(DUMP,"base",root+".json")
    brefs,_=child_refs(get_skill(basef)) if os.path.exists(basef) else ([],0)
    bset={n for n,_ in brefs}
    # all fulltree candidates for this root
    cands=[f for f in glob.glob(os.path.join(TREE,"*.json")) if re.search("_"+re.escape(root)+"__",os.path.basename(f))]
    # pick the MOD candidate = one whose refs differ from base (added skills) else any
    picked=None; picked_refs=None
    for f in cands:
        refs,nulls=child_refs(get_skill(f))
        added=[r for r in refs if r[0] not in bset]
        if added: picked=f; picked_refs=(refs,nulls,added); break
    if picked is None:  # no added -> mod==base for this root (override is a no-op)
        f=cands[0]; refs,nulls=child_refs(get_skill(f)); picked=f; picked_refs=(refs,nulls,[])
    refs,nulls,added=picked_refs
    dangling=[(n,a) for n,a in refs if n!="<null>" and not resolves(n,a)]
    status="MOD-adds" if added else ("no-op(=base)")
    print(f"## {root}  [{status}]  refs={len(refs)} nulls={nulls} added={len(added)} dangling={len(dangling)}")
    for n,a in added: print(f"     + {n}   {'<< DANGLING' if not resolves(n,a) else ''}")
    for n,a in dangling: print(f"     !! DANGLING {n} [{a}]")
    total_dangling+=len(dangling)
print()
print("TOTAL DANGLING skill refs (mod roots vs current game):",total_dangling)

"""Static verification of the shipped AllWeaponsUnlockableTrees_P pak.

Decodes come from a FULL game mount (base hardlinks + our pak as zzz_), so each asset appears
twice: the base version and ours. We pick ours as the one whose ChildSkills differ from base.

Checks:
  1. every root gained exactly the training nodes trees_grafts.json asked for, and nothing else
  2. every ChildSkills reference (ours and inherited) still resolves in the live build  -> 0 dangling
  3. no NULL children — a mangled import path still writes a valid asset that `retoc verify`
     accepts, and only shows up here, as a null ChildSkills entry
  4. the weapon table is still 53 rows and differs from base ONLY in AllowTags, only as intended
     (53 since build 24479102 — it deleted the RFL01_Blue/Green/Red dev-test rows)

    python tools/verify_trees.py <dumptree-dir>
"""
import glob
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHIPPED = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "work/trees-verify/dumptree/shipped")
BASEDUMP = os.path.join(REPO, "work/decode-out/dump/base")
BASETABLE = os.path.join(BASEDUMP, "WeaponsDetailsData.json")
FILELIST = os.path.join(REPO, "work/decode-out/base-list/filelist.txt")
GRAFTS = json.load(open(os.path.join(REPO, "tools/trees_grafts.json"), encoding="utf-8"))
ALLOWTAGS = json.load(open(os.path.join(REPO, "tools/trees_allowtags.json"), encoding="utf-8"))

fail = []


def check(ok, msg):
    print(("  OK   " if ok else "  FAIL ") + msg)
    if not ok:
        fail.append(msg)


# ---- live-build filelist, for the dangling check -------------------------------------------
paths, basenames = set(), set()
for line in open(FILELIST, encoding="utf-8", errors="replace"):
    p = line.strip()
    if p.lower().endswith(".uasset"):
        noext = p[:-len(".uasset")]
        paths.add(re.sub(r"^ForeverWinter/Content/", "/Game/", noext, flags=re.I).lower())
        basenames.add(os.path.basename(noext).lower())


def skill_export(doc):
    for e in doc:
        if "ChildSkills" in (e.get("Properties") or {}):
            return e
    return doc[0] if doc else {}


def children(path):
    e = skill_export(json.load(open(path, encoding="utf-8")))
    out = []
    for c in (e.get("Properties", {}) or {}).get("ChildSkills", []) or []:
        if not isinstance(c, dict):
            out.append(("<null>", "null"))
            continue
        m = re.search(r"'([^']+)'", c.get("ObjectName", ""))
        out.append((m.group(1) if m else c.get("ObjectName", ""),
                    re.sub(r"\.\d+$", "", c.get("ObjectPath", ""))))
    return out


def resolves(nm, ap):
    return ap.lower() in paths or nm.lower() in basenames


# ---- 1 + 2: the skill roots ----------------------------------------------------------------
print("=== skill roots ===")
node_name = {c: GRAFTS["nodes"][c]["name"] for c in GRAFTS["nodes"]}
total_dangling = 0
shipped_roots = 0

for root, classes in GRAFTS["roots"].items():
    basef = os.path.join(BASEDUMP, root + ".json")
    if not os.path.exists(basef):
        check(False, f"{root}: no base dump to compare against")
        continue
    base_kids = [n for n, _ in children(basef)]

    cands = [f for f in glob.glob(os.path.join(SHIPPED, "*.json"))
             if re.search("_" + re.escape(root) + "__", os.path.basename(f))]
    ours = None
    for f in cands:
        kids = [n for n, _ in children(f)]
        if kids != base_kids:
            ours = f
            break
    if ours is None:
        check(False, f"{root}: shipped copy is identical to base (graft missing!)")
        continue
    shipped_roots += 1

    refs = children(ours)
    kids = [n for n, _ in refs]
    added = [k for k in kids if k not in base_kids]
    dropped = [k for k in base_kids if k not in kids]
    want = sorted(node_name[c] for c in classes)

    print(f"\n{root}  ({len(base_kids)} -> {len(kids)} children)")
    check(sorted(added) == want, f"added exactly {want}" + ("" if sorted(added) == want else f"  got {sorted(added)}"))
    check(not dropped, "drops no native skill" + ("" if not dropped else f"  DROPPED {dropped}"))
    check("<null>" not in kids, "no null children")
    dangling = [(n, a) for n, a in refs if n != "<null>" and not resolves(n, a)]
    total_dangling += len(dangling)
    check(not dangling, "0 dangling refs" + ("" if not dangling else f"  {dangling}"))

print()
check(shipped_roots == len(GRAFTS["roots"]), f"all {len(GRAFTS['roots'])} grafted roots present in pak (got {shipped_roots})")
check(total_dangling == 0, f"TOTAL dangling across all roots = {total_dangling}")

# Gunhead must NOT ship — an unmodified override is the future-patch footgun we're avoiding
gunhead = [f for f in glob.glob(os.path.join(SHIPPED, "*.json")) if "Gunhead" in os.path.basename(f)]
gh_ours = [f for f in gunhead if children(f) != children(os.path.join(BASEDUMP, "SD_Skill_EarlyAccess_Gunhead_Root.json"))]
check(len(gunhead) <= 1, f"Gunhead root not overridden by the pak (found {len(gunhead)} copy/copies)")


# ---- 3: the weapon table -------------------------------------------------------------------
def rows(o):
    if isinstance(o, list):
        for e in o:
            r = rows(e)
            if r:
                return r
    if isinstance(o, dict):
        if "Rows" in o and isinstance(o["Rows"], dict):
            return o["Rows"]
        for k in ("Table", "Properties"):
            if k in o:
                r = rows(o[k])
                if r:
                    return r
    return None


def tagl(v):
    if not isinstance(v, list):
        return []
    return [x if isinstance(x, str) else x.get("TagName") for x in v]


print("\n=== weapon table ===")
base = rows(json.load(open(BASETABLE, encoding="utf-8")))
tcands = [f for f in glob.glob(os.path.join(SHIPPED, "*.json")) if "WeaponsDetailsData" in os.path.basename(f)]
ours = None
for f in tcands:
    r = rows(json.load(open(f, encoding="utf-8")))
    if r and any(tagl(r[k].get("AllowTags")) != tagl(base[k].get("AllowTags")) for k in r if k in base):
        ours = r
        break
if ours is None:
    check(False, "no patched WeaponsDetailsData found in the pak")
else:
    # Build 24479102 deleted RFL01_Blue/Green/Red (orphan dev-test rows) along with the
    # DA_WPN_RFL01_v2_VariantA/B/C assets they pointed at, taking the table 56 -> 53. The
    # old build asserted those three were PRESERVED; asserting the opposite now, so a future
    # base that re-adds them is caught rather than silently shipped.
    check(len(ours) == 53, f"53 rows (got {len(ours)})")
    check(set(ours) == set(base), "row set identical to base (nothing added or dropped)")
    for rn in ("RFL01_Blue", "RFL01_Green", "RFL01_Red"):
        check(rn not in ours, f"{rn} absent (deleted upstream in 24479102)")

    tag_changed, other_changed = [], []
    for rn, row in ours.items():
        b = base.get(rn)
        if b is None:
            continue
        if tagl(row.get("AllowTags")) != tagl(b.get("AllowTags")):
            tag_changed.append(rn)
        for k in set(row) | set(b):
            if k == "AllowTags":
                continue
            if json.dumps(row.get(k), sort_keys=True) != json.dumps(b.get(k), sort_keys=True):
                other_changed.append(f"{rn}.{k}")
    check(not other_changed, f"0 non-AllowTags field changes" + ("" if not other_changed else f"  {other_changed[:8]}"))
    check(len(tag_changed) == 31, f"exactly 31 rows widened (got {len(tag_changed)})")

    bad = [rn for rn in ours if tagl(ours[rn].get("AllowTags")) != ALLOWTAGS.get(rn)]
    check(not bad, "every row's AllowTags matches the manifest" + ("" if not bad else f"  {bad[:8]}"))

    CHARS = {"Pawn.Player.Gunhead", "Pawn.Player.BagMan", "Pawn.Player.Girl",
             "Pawn.Player.MaskMan", "Pawn.Player.OldMan", "Pawn.Player.Shaman"}
    missing = [rn for rn, row in ours.items() if not CHARS.issubset(set(tagl(row.get("AllowTags"))))]
    check(not missing, "every row is equippable by all 6 characters" + ("" if not missing else f"  {missing[:8]}"))

print("\n" + ("ALL CHECKS PASSED" if not fail else f"{len(fail)} CHECK(S) FAILED"))
sys.exit(1 if fail else 0)

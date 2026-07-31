"""Derive the AllowTags widening BY RULE from the current base table.

The original #110 mod's intent, stated by its own behaviour: every pistol and SMG row should be
equippable by all six characters. Its shipped table achieved that with 18 row edits (pistols
+BagMan, SMGs +OldMan+BagMan). This script re-derives those edits from the CURRENT base table
instead of vendoring the mod's decoded arrays — so the build consumes no data extracted from
LassyMorphee's pak, and the rule keeps working if the devs add PST10.. / SMG10.. rows later.

    python tools/gen_allowtags.py <base-table-dump-dir> <out.json>

<base-table-dump-dir> holds fwextract's dumptree output for the CURRENT base WeaponsDetailsData.
Output is a rowname -> full-AllowTags-list map, the format tablepatch consumes. Missing tags are
APPENDED in canonical order, which reproduces the historical arrays exactly (PST: +BagMan at the
end; SMG: +OldMan,+BagMan at the end).
"""
import json
import glob
import os
import sys

ALL_SIX = [
    "Pawn.Player.Girl",
    "Pawn.Player.Gunhead",
    "Pawn.Player.Shaman",
    "Pawn.Player.MaskMan",
    "Pawn.Player.OldMan",
    "Pawn.Player.BagMan",
]
FAMILIES = ("PST", "SMG")   # the rule's whole scope; other families are skill-gated, not widened


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    dump_dir, out_path = argv[1], argv[2]
    files = [f for f in glob.glob(os.path.join(dump_dir, "**", "*.json"), recursive=True)
             if "WeaponsDetailsData" in os.path.basename(f)]
    if len(files) != 1:
        print(f"expected exactly 1 WeaponsDetailsData dump under {dump_dir}, found {len(files)}")
        return 2
    doc = json.load(open(files[0], encoding="utf-8"))
    rows = (doc[0] if isinstance(doc, list) else doc)["Rows"]

    out = {}
    for name, row in rows.items():
        if not name.upper().startswith(FAMILIES):
            continue
        cur = row.get("AllowTags") or []
        missing = [t for t in ALL_SIX if t not in cur]
        if missing:
            out[name] = cur + missing
            print(f"  {name}: +{','.join(t.rsplit('.',1)[1] for t in missing)}")

    if not out:
        print("rule produced 0 edits - the base table already allows everyone; nothing to widen")
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1)
    print(f"wrote {len(out)} row edit(s) -> {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

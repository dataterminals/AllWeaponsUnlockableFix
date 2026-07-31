"""Assert each shipped skill root's ChildSkills == current base + exactly the intended grafts.

WHY THIS EXISTS
---------------
verify_softrefs.py catches references to assets that DON'T exist. It cannot catch a graft that
points at a perfectly real asset the design never intended. That is precisely how the 2026-07-31
rebuild regressed: Session 2 (2026-07-19) removed two stray carry grafts from ScavGirl's root
(the upstream #110 author's copy-paste slip -- SD_Skill_Shaman_PackMule_v1 and
SD_Skill_OldMan_RIG01_AllowUse, found by a community in-game tester), but that fix was applied to
the built ARTIFACT, never to build_fix.sh, which re-pulls the roots from upstream/ and so
resurrected both grafts on the first end-to-end rebuild. All reference checks passed, because the
grafts dangle nothing. The defect was semantic, and nothing asserted on semantics.

This module closes that class: the shipped set must equal (current base) + (vendored manifest),
per root, exactly. It catches, loudly, all three drift directions:
  - a graft present that the manifest doesn't name  (the carry-graft regression)
  - a manifest graft missing from the pak           (a lost fix)
  - a base child missing from the pak               (whole-asset override reverting a patch's
                                                     addition -- the AWU root analogue of the
                                                     WeaponsDetailsData row problem)

    python tools/verify_grafts.py <shipped-dump-dir> <base-dump-dir> <expected-grafts.json>

Both dump dirs come from fwextract `dumptree "SD_Skill_EarlyAccess_"` -- shipped in a full mount
with the pak staged, base against the live game alone, SAME session both, so the base side can
never be stale. Exits non-zero on any mismatch.
"""
import json
import os
import re
import sys


def children(path):
    """ChildSkills entries of a decoded root dump, as basenames without the export suffix."""
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    out = []

    def walk(node):
        if isinstance(node, dict):
            for key, val in node.items():
                if key == "ChildSkills" and isinstance(val, list):
                    for c in val:
                        ref = c.get("ObjectPath") if isinstance(c, dict) else None
                        if ref:
                            out.append(re.sub(r"\.\d+$", "", ref.rsplit("/", 1)[-1]))
                walk(val)
        elif isinstance(node, list):
            for val in node:
                walk(val)

    walk(doc)
    return out


def roots_in(dump_dir):
    """-> {root-asset-basename-lower: [json paths]}. A root can appear TWICE in a full mount when
    the mod ships an old-cased directory alongside the base's re-cased one (BagMan vs Bagman after
    build 24479102); every copy gets verified."""
    found = {}
    for root, _dirs, files in os.walk(dump_dir):
        for f in files:
            m = re.search(r"(SD_Skill_EarlyAccess_\w+?_ROOT)__", f, re.I)
            if m:
                found.setdefault(m.group(1).lower(), []).append(os.path.join(root, f))
    return found


def main(argv):
    if len(argv) != 4:
        print(__doc__)
        return 2
    shipped_dir, base_dir, manifest_path = argv[1], argv[2], argv[3]
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = {k.lower(): v for k, v in json.load(fh).items() if not k.startswith("_")}

    shipped, base = roots_in(shipped_dir), roots_in(base_dir)
    fail = 0
    print("\n=== root graft sets (shipped vs current base + manifest) ===")

    for key in sorted(manifest):
        if key not in shipped:
            print(f"  FAIL {key}: in the manifest but NOT in the shipped dump")
            fail = 1
            continue
        if key not in base:
            print(f"  FAIL {key}: not found in the base dump (filter drift?)")
            fail = 1
            continue
        base_kids = sorted(children(base[key][0]))
        expected = sorted(base_kids + manifest[key])

        # A case-renamed directory (BagMan -> Bagman in 24479102) makes the SAME root dump twice
        # in a full mount: the mod's chunk under the old casing plus the base's under the new.
        # In-game there is one FPackageId and the mod chunk wins, so the requirement is: at least
        # one copy must equal base+manifest (the design), and any other copy may only be the
        # base's own alias (equal to plain base). Anything else is a real mismatch.
        got_per_copy = [(p, sorted(children(p))) for p in shipped[key]]
        name = re.search(r"(SD_Skill_EarlyAccess_\w+?_ROOT)", os.path.basename(shipped[key][0]), re.I).group(1)
        matching = [p for p, g in got_per_copy if g == expected]
        aliases = [p for p, g in got_per_copy if g == base_kids and g != expected]
        others = [(p, g) for p, g in got_per_copy if g != expected and g != base_kids]

        if matching and not others:
            note = f" (+{len(aliases)} base-cased alias copy)" if aliases else ""
            print(f"  OK   {name}: {len(base_kids)} base + {len(manifest[key])} graft(s){note}")
            continue
        fail = 1
        if not matching:
            print(f"  FAIL {name}: NO copy in the mount matches the intended design")
        for p, got in others:
            stray = [c for c in got if c not in expected]
            # count-aware: a duplicated legitimate name is also a mismatch worth naming
            missing = list(expected)
            for c in got:
                if c in missing:
                    missing.remove(c)
            print(f"  FAIL {name} ({os.path.basename(p)}): ChildSkills does not match design")
            for c in stray:
                print(f"       STRAY   {c}   <- not base, not in the manifest")
            for c in missing:
                print(f"       MISSING {c}")

    for key in sorted(set(shipped) - set(manifest)):
        print(f"  FAIL {key}: shipped a root the manifest does not know")
        fail = 1

    if fail:
        print("\n  A STRAY graft usually means upstream/ content leaked past the strip step")
        print("  (the #110 pak carries 2 carry grafts on ScavGirl that must be removed every")
        print("  build). MISSING base children mean this frozen override reverts a patch.")
    else:
        print("  all roots match the intended design")
    return fail


if __name__ == "__main__":
    sys.exit(main(sys.argv))

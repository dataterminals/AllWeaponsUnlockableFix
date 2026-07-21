"""Resolve tools/trees_grafts.json into skillpatch invocations.

Emits one tab-separated line per root that needs grafts:

    <path/to/SD_Skill_EarlyAccess_X_Root.uasset>\t<Name>=<Path> <Name>=<Path> ...

Roots with an empty class list (Gunhead — he already has all 8 Expert lines) are skipped,
so they never enter the build and the mod ships no unmodified overrides.

NOTE the newline reconfigure. On Windows, print() writes CRLF; the shell's `read` strips only
the LF, so the CR rides along on the LAST field of every line — silently corrupting the final
graft's package path into "/Game/...\\r". That resolves to nothing, and the only symptom is one
null ChildSkills entry per asset, well after `retoc verify` has already reported success.

    python tools/trees_plan.py tools/trees_grafts.json work/trees-build
"""
import json
import os
import sys

sys.stdout.reconfigure(newline="\n")

cfg = json.load(open(sys.argv[1], encoding="utf-8"))
build = sys.argv[2]

index = {}
for dirpath, _, files in os.walk(build):
    for f in files:
        if f.endswith(".uasset"):
            index[f[:-len(".uasset")]] = os.path.join(dirpath, f).replace("\\", "/")

for root, classes in cfg["roots"].items():
    if not classes:
        continue
    path = index.get(root)
    if path is None:
        sys.exit(f"root asset not staged: {root}")
    specs = " ".join(f'{cfg["nodes"][c]["name"]}={cfg["nodes"][c]["path"]}' for c in classes)
    print(f"{path}\t{specs}")

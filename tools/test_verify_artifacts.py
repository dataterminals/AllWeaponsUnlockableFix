"""Negative-test tools/verify_artifacts.py against the failures it exists to catch.

    python tools/test_verify_artifacts.py

Exit 0 if every scenario behaved as intended, 1 otherwise.

WHY THIS EXISTS
---------------
`verify_artifacts.py` was written after a stale readme shipped to Nexus. A checker written after
the fact is worth exactly as much as its proof that it would have caught the thing -- and the
first draft of this one produced six false failures out of seven against a known-good `dist/`
(it compared git commit times, which do not advance when a rebuild reproduces identical bytes).
That draft would have been trusted and would have been wrong. So: every scenario here runs
against a throwaway mirror of `tools/` + `dist/` in the system temp dir. The real `dist/` is
never touched.

Scenario B is the real thing, not an approximation: it rebuilds the exact zip that was uploaded
as Trees `1.1.1` by taking the readme from `309d2b6` (the 07-20 copy that shipped) and the
current paks. Verified byte-for-byte against a copy of the actual Nexus download on 2026-08-01.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKER = os.path.join(REPO, "tools", "verify_artifacts.py")

# The commit whose tools/trees_readme.txt is the copy that shipped inside Trees 1.1.1.
SHIPPED_README_COMMIT = "309d2b6"

TOOLS = [
    "fix_readme.txt", "trees_readme.txt",
    "build_fix.sh", "fix_expected_grafts.json", "gen_allowtags.py",
    "build_trees.sh", "trees_grafts.json", "trees_allowtags.json", "trees_plan.py",
]
DIST_DIRS = ["AllWeaponsUnlockableFix", "AllWeaponsUnlockableTrees"]
DIST_ZIPS = ["AllWeaponsUnlockableFix.zip", "AllWeaponsUnlockableTrees.zip"]

TREES_ZIP = "AllWeaponsUnlockableTrees.zip"
TREES_DIR = "AllWeaponsUnlockableTrees"
TREES_UCAS = "Mods/AllWeaponsUnlockableTrees_P.ucas"


class Suite:
    def __init__(self, root):
        self.root = root
        self.mirror = os.path.join(root, "mirror")
        self.results = []

    # -- fixture ----------------------------------------------------------------
    def fresh(self):
        if os.path.isdir(self.mirror):
            shutil.rmtree(self.mirror)
        os.makedirs(os.path.join(self.mirror, "tools"))
        os.makedirs(os.path.join(self.mirror, "dist"))
        for t in TOOLS:
            shutil.copy2(os.path.join(REPO, "tools", t), os.path.join(self.mirror, "tools", t))
        for d in DIST_DIRS:
            shutil.copytree(os.path.join(REPO, "dist", d), os.path.join(self.mirror, "dist", d))
        for z in DIST_ZIPS:
            shutil.copy2(os.path.join(REPO, "dist", z), os.path.join(self.mirror, "dist", z))

    def rewrite_zip(self, name, mutate):
        """Rewrite a mirrored zip through `mutate({entry: bytes}) -> {entry: bytes}`."""
        path = os.path.join(self.mirror, "dist", name)
        with zipfile.ZipFile(path) as zf:
            entries = {i.filename: zf.read(i) for i in zf.infolist() if not i.is_dir()}
        entries = mutate(entries)
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
            for n, d in entries.items():
                zf.writestr(n, d)

    # -- running ----------------------------------------------------------------
    def run(self, *extra):
        p = subprocess.run([sys.executable, CHECKER, "--repo", self.mirror, *extra],
                           capture_output=True, text=True)
        return p.returncode, p.stdout + p.stderr

    def check(self, label, want_code, want_text, code, out):
        ok = code == want_code and (want_text is None or want_text in out)
        self.results.append(ok)
        print(f"{'PASS' if ok else '*** FAIL ***'}  {label}  -> exit {code} (want {want_code})")
        if not ok:
            print("\n".join("      " + l for l in out.splitlines()[-25:]))


def shipped_readme():
    """The readme bytes that actually went out inside Trees 1.1.1."""
    p = subprocess.run(["git", "-C", REPO, "show", f"{SHIPPED_README_COMMIT}:tools/trees_readme.txt"],
                       capture_output=True)
    if p.returncode != 0 or not p.stdout:
        return None
    return p.stdout


def main():
    if not os.path.isfile(CHECKER):
        print(f"cannot find {CHECKER}")
        return 1

    with tempfile.TemporaryDirectory(prefix="awu-artifact-test-") as root:
        s = Suite(root)

        # A. a good tree must pass. The draft that failed here was discarded.
        s.fresh()
        s.check("A  known-good dist/ passes", 0, "check(s) passed", *s.run())

        # B. the defect that shipped: Trees 1.1.1's zip carried the 07-20 readme.
        old = shipped_readme()
        if old is None:
            print(f"*** FAIL ***  B  could not read tools/trees_readme.txt at {SHIPPED_README_COMMIT}")
            s.results.append(False)
        else:
            s.fresh()
            s.rewrite_zip(TREES_ZIP, lambda e: {**e, "readme.txt": old})
            s.check("B  the zip as uploaded (stale readme) is caught", 1,
                    "readme inside the ZIP has DRIFTED", *s.run())

        # C. the Session 4 defect: the zip stops matching the loose files beside it.
        s.fresh()
        s.rewrite_zip(TREES_ZIP, lambda e: {**e, TREES_UCAS: e[TREES_UCAS] + b"\x00"})
        s.check("C  zip pak drifted from the loose file is caught", 1, "DIFFERS from", *s.run())

        # D. build_trees.sh warns that hand-edits to dist/ do not survive a rebuild. Catch them.
        s.fresh()
        with open(os.path.join(s.mirror, "dist", TREES_DIR, "readme.txt"), "ab") as fh:
            fh.write(b"\nhand-edited line\n")
        s.check("D  hand-edited loose readme is caught", 1, "dist readme has DRIFTED", *s.run())

        # E. a stamp whose inputs have not moved is a pass.
        s.fresh()
        s.run("--stamp", "Trees")
        s.check("E  fresh stamp, unchanged inputs, passes", 0,
                "recorded build inputs unchanged", *s.run())

        # F. the generalised defect: any build input edited after the build.
        s.fresh()
        s.run("--stamp", "Trees")
        with open(os.path.join(s.mirror, "tools", "trees_allowtags.json"), "a", encoding="utf-8") as fh:
            fh.write("\n")
        s.check("F  manifest edited after the build is caught", 1,
                "build input(s) changed", *s.run())

        # G/H. the verify_softrefs.py lesson: a check that examined nothing is not a pass.
        s.fresh()
        with open(os.path.join(s.mirror, "dist", TREES_DIR, "BUILD.json"), "w") as fh:
            fh.write('{"inputs":{}}')
        s.check("G  empty stamp is a failure, not a pass", 1, "records no inputs", *s.run())

        s.fresh()
        shutil.rmtree(os.path.join(s.mirror, "dist"))
        s.check("H  missing dist/ is 'did not run', not a pass", 2, "did not run", *s.run())

        good = sum(s.results)
        print(f"\n{good}/{len(s.results)} scenarios behaved as intended")
        return 0 if good == len(s.results) else 1


if __name__ == "__main__":
    sys.exit(main())

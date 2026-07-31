# Credits and provenance

This project is **derivative work layered on other people's work**, and the two builds it ships
are not in the same position. This file records who is owed what, and — just as importantly —
what is still unknown.

Written 2026-07-31. If you are here to upload to Nexus, read
[Unresolved](#unresolved--must-be-settled-before-any-public-upload) first.

---

## Unresolved — must be settled before any public upload

Two facts govern whether the regular Fix may be redistributed at all, and **neither is recorded
anywhere in this repository**. Both are a single page-load from
<https://www.nexusmods.com/theforeverwinter/mods/110> (Cloudflare blocks automated fetches; a
logged-in browser gets it).

| Unknown | Why it matters | Status |
|---|---|---|
| **The #110 author's Nexus username** | Every attribution in this repo — nine of them — says only "its Nexus author (#110)". Nobody wrote the name down. | ❌ **NOT RECORDED** |
| **The #110 page's "Permissions and credits" block** | This is the actual governing document for redistributing the regular Fix. Never captured, never read into the record. | ❌ **NOT RECORDED** |

Do not guess either one. Fill them in here verbatim once read, then replace the nine anonymous
references listed under [Where attribution currently lives](#where-attribution-currently-lives).

Three separate WORKLOG entries carry the unchecked box
*"(optional) confirm original-author permission before any public redistribution"*
([WORKLOG.md:203](WORKLOG.md), [:253](WORKLOG.md), [:347](WORKLOG.md)). The word *optional* was
fair while this was local — deploying to a personal MO2 instance is private use. **It stops being
optional at upload**, and only for the regular Fix. See below for why.

Also outstanding: [WORKLOG.md:252](WORKLOG.md) — *"Relay to the tester / original #110 author
(it's their bug too)"*. This project found a real bug in their mod (ScavGirl's accidental
carry-perk grafts). Telling them is owed regardless of the licensing question.

---

## The two builds have different provenance

This is the distinction that matters, and it is easy to miss because one repository holds both.

### `AllWeaponsUnlockableFix` (regular) — **contains the #110 author's work**

The build stages the author's pak and ships assets converted out of it:

- [`tools/build_fix.sh:42`](tools/build_fix.sh) — stages their `AllSkills_P.pak/.ucas/.utoc`
  (renamed `zzz_` so it wins the FPackageId collision).
- [`tools/build_fix.sh:44-46`](tools/build_fix.sh) — `to-legacy` pulls **the 6 skill roots out of
  their pak** ("mod wins"). Those roots are shipped in the output.
- [`tools/mod_allowtags.json`](tools/mod_allowtags.json) — their 18 `AllowTags` edits, described in
  the build script as *"vendored from the mod decode"*.

**This build redistributes their assets.** If page #110 forbids reuploading, this is the build
affected, and the answer is not "credit them harder" — it is don't upload, or ask.

### `AllWeaponsUnlockableTrees` — **contains none of it**

[WORKLOG.md:305](WORKLOG.md) is explicit: *"Built (`tools/build_trees.sh`) — from CURRENT vanilla,
inheriting nothing from #110."* The 5 shipped roots are vanilla game assets; the grafts are
synthesized by this project's own `skillpatch add`. What Trees borrows from #110 is the **concept**
— which is not protectable.

Credit here is courtesy and honesty, not a permission requirement.

> One caveat for the record: a wrong-turn rebuild during development *did* briefly source roots
> from the #110 mod ([WORKLOG.md:326](WORKLOG.md)). It was abandoned as a build bug and is not what
> ships. If Trees is ever rebuilt from an old working tree, re-verify this.

---

## The credit stack, bottom to top

**1. Fun Dog Studios — the game.** Every asset in *both* builds is a modified *The Forever Winter*
asset, extracted from the game's own paks with `retoc` and repacked. This is the base layer under
everything else and is governed by the game's EULA and the Nexus TFW page rules, not by anything
in this repository.

**2. The #110 author — "All Weapons Unlockable".** The original mod, its design, and (for the
regular Fix only) shipped content. Name unknown — see [Unresolved](#unresolved--must-be-settled-before-any-public-upload).

**3. Tooling.**

| Tool | Role | Licence |
|---|---|---|
| [`retoc`](tools/retoc) | IoStore pack/unpack — every build depends on it | [`tools/retoc/LICENSE`](tools/retoc/LICENSE) — **the only third-party licence text vendored here** |
| UAssetAPI | underlies [`tools/tablepatch`](tools/tablepatch) — the `WeaponsDetailsData` row patcher | upstream project |
| `forever-winter-datamine` | decoder, `.usmap` mappings, filelist generation | this author's, sibling repo |
| RE-UE4SS | produced the regenerated `.usmap` after build 24479102 | upstream project |

`retoc` binaries are gitignored, but the licence file came with it and stays.

**4. Reporters and testers.** These people found things static analysis did not.

- **`disxmfk`** (Nexus) — reported the gun-customization UI breaking on the Trees variant after
  build 24479102. **They were correct**, and the cause turned out to be larger than the row-count
  issue then being tracked: every `WeaponsDetailsData` row pinned a `DataAsset` pointer the patch
  had renamed, so *every weapon in the game* lost its definition for anyone running either mod.
  Three layers of verification had passed that pak. A reply is owed.
- **`Akelaphobia`** (Nexus) — reported the regular variant still working after the same update.
  Read as a contradiction and was not one: they were equipping weapons and using the skill tree,
  both genuinely fine. The break was on the parts/customization screen. Two accurate reports,
  two different surfaces.
- **An unnamed community tester** ([WORKLOG.md:209](WORKLOG.md)) — in-game test on build 24097213
  that caught ScavGirl receiving carry weight/volume perks. That was a bug in the *original* mod,
  not in this fix, and it is the reason the regular Fix drops those grafts.

---

## Where attribution currently lives

Nine places, all anonymous. Update each when the username is known:

| File | Wording |
|---|---|
| [`README.md:70-72`](README.md) | "Original mod **All Weapons Unlockable** by its Nexus author (#110)…" |
| [`tools/fix_readme.txt:67`](tools/fix_readme.txt) | "Original mod by its Nexus #110 author; this is a community compatibility rebuild." |
| [`tools/trees_readme.txt:67`](tools/trees_readme.txt) | "**Concept** and the original mod by its Nexus #110 author; this variant is community work." |
| [`docs/fix-notes.md:68`](docs/fix-notes.md) | "Attribution: original mod by its Nexus #110 author…" |
| [`docs/diagnosis.md:3`](docs/diagnosis.md), [`docs/trees-notes.md`](docs/trees-notes.md), [`tools/build_fix.sh:2`](tools/build_fix.sh), [`WORKLOG.md`](WORKLOG.md) (several) | "#110" as a bare reference |

The two shipped `readme.txt` files already draw the Fix/Trees distinction correctly — `fix_readme`
credits the mod, `trees_readme` credits the **concept**. Keep that wording difference; it is not
an inconsistency, it is the licensing position in miniature.

---

## Licence of this repository

[`LICENSE`](LICENSE) — MIT, covering **the original code in this repository only**: build scripts,
`skillpatch`, `tablepatch`, `verify_softrefs.py`, `trees_plan.py`, the verifiers, and the
documentation. It explicitly does **not** cover the game assets, the #110 author's content, the
built paks under `dist/`, or vendored third-party binaries. Read the scope section in that file.

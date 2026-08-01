# All Weapons Unlockable — Fix Worklog

Running tally of what we find and do. Newest entries at the bottom of each day.

---

## 2026-07-09 — Session 1: recon, decode & diagnosis

**Goal:** repair the community mod **"All Weapons Unlockable"** (Nexus mod #110, The Forever
Winter) so it works on the current game build. Reported by the user as *"seemed to be broken
with the latest update."* Same playbook as the Heavy Rifle Rebalance fix.

### Environment
- Game build (live, this machine): **24097213 = Hot-Fix 0.9.3.9.2** (Steam `appmanifest_2828860.acf`;
  Paks re-touched 2026-07-07). Same Steam build the HeavyRifle fix validated against.
- Mod ships from **2026-04-15** (internal file dates; Nexus filename `...-110-0-1-...`) — an
  older build than the current one.
- Datamine toolchain: `H:\Github Repositories\forever-winter-datamine` (CUE4Parse decoder +
  `ForeverWinter-5.4.2.usmap`, .NET 10 SDK 10.0.301). Paks dir is clean vanilla (no Mods/ folder).
- `retoc` v-current from `UnkillablesRebalanceFix/tools/retoc/` (copied into `tools/retoc/`).

### What the mod is
A **pure pak mod** (no UE4SS/TFWWorkbench dependency): the IoStore triple
`AllSkills_P.pak/.ucas/.utoc`. `retoc info` → 8 packages, 9 chunks, mount `../../../`,
TOC `OnDemandMetaData`, header `NoExportInfo`, `verified`. It overrides **8 base assets**:

| # | Asset | Role |
|---|-------|------|
| 1 | `Blueprints/Data/WeaponsDetailsData` | master weapon DataTable |
| 2 | `SD_Skill_EarlyAccess_BagMan_Root` | BagMan skill-tree root |
| 3 | `GA_Skill_EarlyAccess_Gunhead_Root` | GunHead gameplay-ability root |
| 4 | `SD_Skill_EarlyAccess_Gunhead_Root` | GunHead skill-tree root |
| 5 | `SD_Skill_EarlyAccess_MaskMan_Root` | MaskMan skill-tree root |
| 6 | `SD_Skill_EarlyAccess_OldMan_Root` | OldMan skill-tree root |
| 7 | `SD_Skill_EarlyAccess_ScavGirl_ROOT` | ScavGirl skill-tree root |
| 8 | `SD_Skill_EarlyAccess_Shaman_Root` | Shaman skill-tree root |

So "All Weapons Unlockable" works two ways: (a) it grafts weapon-**ALLOWUSE** skills into each
character's skill-tree root (weapons unlock as skill nodes), and (b) it widens each weapon's
`AllowTags` so more characters may equip it.

### Method (decode)
Decoded three ways with the CUE4Parse toolchain, `FW_PAKS` pointed at:
1. **mod-only** (mod's 3 files) → enumerate the 8 overridden packages.
2. **base** (game Paks) → vanilla values.
3. **base+mod full mount** (hardlinked base + `zzz_AllSkills_P` so the mod wins) → resolved
   mod values. Added a `dumptree` mode to the decoder (path-preserving, hash-suffixed output)
   so base and mod versions of a same-named asset don't clobber on the case-insensitive FS.

### Finding 1 — every override binds at runtime (FPackageId proof)
`retoc manifest` → all 8 packages are cooked at their **canonical `/Game/...` names**. Computed
`CityHash64(lowercased name, UTF-16LE)` for each and matched it to the utoc chunk ids —
**8/8 exact** (`work/fpackageid.py`). So each override resolves to the right base package and
wins at load. Note the mod cooked BagMan under folder `BagMan/` while base ships `Bagman/`; the
FName is **lowercased before hashing**, so the case mismatch is harmless — same FPackageId, still
overrides. (Same "casing/bare-path is a red herring, FPackageId is what binds" lesson as HeavyRifle.)

### Finding 2 — the skill-tree overrides are SAFE (0 dangling refs)
Resolved every `ChildSkills` reference in all 7 roots against the current game filelist
(`work/analyze_skills3.py`):
- **BagMan, GA_Gunhead, SD_Gunhead → no-ops** (byte-identical child set to base).
- **MaskMan +1, OldMan +3, ScavGirl +6, Shaman +4** grafted weapon-ALLOWUSE skills, e.g.
  `SD_Skill_MaskMan_HRF/GRL/LMG_ALLOWUSE`, `SD_Skill_BagMan_HMG_ALLOWUSE`,
  `SD_Skill_OldMan_RIG01_AllowUse`, `SD_Skill_Shaman_PackMule_v1`.
- **TOTAL DANGLING = 0.** Every grafted skill still exists in build 24097213, and each mod root
  is a **superset** of the current base root (it drops none of the game's current skills).
- All 8 assets **deserialize cleanly** in the full mount — no `ObjectSerializationError`
  (this is the crash that killed HeavyRifle's `BP_WPN_HRF05`; nothing like it here).

### Finding 3 — the WeaponsDetailsData override is a STALE WHOLE-TABLE override
Field-diffed mod vs base (`work/diff_weapons.py`):
- **MOD = 53 rows, BASE = 56 rows.** No schema drift (row struct identical; no blanked fields).
- Among the 53 shared rows, the **only** field the mod changes is `AllowTags`, on **18 rows**:
  adds `Pawn.Player.BagMan` to 9 pistols (PST01-08,10) and `Pawn.Player.BagMan`+`Pawn.Player.OldMan`
  to 9 SMGs (SMG01-09). That's the mod's intended effect — letting BagMan/OldMan use those classes.
- The mod is **missing 3 rows the current build added**: `RFL01_Blue / _Green / _Red`. Overriding
  the whole table therefore **deletes** them.

### Finding 4 — the 3 deleted rows are orphan DEV-TEST rows (deletion is harmless)
Full row inspect: `RFL01_Blue` = `DanglyName:"AK BLUE VARIANT"`, `DanglyDescription:"for testing. blue ak"`,
placeholder texture `VT_Placeholder_Blue`, points at `BP_WPN_RFL01_VariantB`. `Value=0`. Searched
`BP_PlayerLoadout`, `BP_CustomRigLoadouts`, `DT_GachaLootTable` → **nothing references** RFL01_Blue/
Green/Red or the `RFL01_VariantB/C` assets. They are internal test variants the devs left in the
table; nothing loads them.

### DIAGNOSIS (so far)
Static analysis finds **no crash-level incompatibility** on build 24097213:
- All 8 overrides load, deserialize, and bind (FPackageId 8/8).
- Skill-tree side: 0 dangling refs, supersets of base → functional and safe.
- Weapon-table side: reverts the live table to its April snapshot. The **only** current casualty is
  the 3 orphan `RFL01_*` test rows — referenced by nothing, so their deletion is cosmetically/
  functionally irrelevant.

The whole-table override is nonetheless a **latent footgun**: it silently reverts `WeaponsDetailsData`
to April and will drop **any** row the devs add in future patches (today it's 3 test rows; a future
patch adding a real weapon would make it vanish while the mod is installed). That is the strongest
candidate for "broken with the update," and it's worth fixing regardless.

**Open question (needs the user / a runtime signal):** static analysis can't observe the game's
skill-unlock/UI logic. If the reported "broken" is a *crash* or *weapons-not-unlocking* rather than
the stale table, the cause is a runtime behaviour change (e.g. the current build validating that a
grafted skill's tag matches the character) that we can't see in the assets alone. Awaiting the exact
observed symptom before committing to a fix.

### Proposed fix (pending confirmation)
Rebuild `WeaponsDetailsData` as the **current 56-row base table** with the mod's 18 `AllowTags`
edits re-applied (and DROP nothing) → a future-proof rebase, same spirit as the HeavyRifle
"rebase onto current build." Skill-tree overrides ship unchanged (they're already correct). This
removes the whole-table-revert footgun and keeps the mod's intended character-access widening.

### User check-in
User has **not personally reproduced** a break — flagged it as "seemed broken" because it's an old
(April) mod. Plan agreed: **(2) investigate runtime unlock behaviour, then (1) build the table rebase.**

---

## 2026-07-10 — Session 1 (cont.): runtime unlock investigation

**Question:** does the mod's cross-character skill grafting actually unlock weapons on 24097213, or is
there a runtime gate my asset diff can't see?

### How weapon unlocking works (two gates)
A character can use a weapon when **both**:
1. **`RequiredGameplayTags`** on the weapon row is satisfied — weapons require
   `PlayerSkill.Global.<CLASS>.AllowUse` (e.g. RFL01 → `PlayerSkill.Global.RFL.AllowUse`).
2. **`AllowTags`** on the weapon row lists the character (`Pawn.Player.<Char>`).

### The grafted skills grant GLOBAL unlocks (so the graft is sound)
Each `SD_Skill_<Char>_<CLASS>_ALLOWUSE` is an `FWSkillDefinition` whose `SkillEffects` apply a
**global** GameplayEffect and whose `SkillTag` is a **global** tag:
- `..._HRF_ALLOWUSE` → `GE_Skill_Global_HRF_ALLOWUSE`, tag `PlayerSkill.Global.HRF.AllowUse`
- HMG/GRL/LMG likewise → `PlayerSkill.Global.<CLASS>.AllowUse`

The character namespace in the skill's *name* is cosmetic — the effect/tag are global, and weapons
require exactly those global tags. So grafting `SD_Skill_MaskMan_HRF_ALLOWUSE` into ScavGirl's tree,
when purchased, grants `PlayerSkill.Global.HRF.AllowUse` → satisfies gate 1 for any HRF weapon.

### `AllowTags` is a soft list, not the hard equip gate
Base ships purchasable weapon-skill nodes for character/class combos that `AllowTags` **excludes**
(e.g. `SD_Skill_BagMan_GRL_ALLOWUSE` and `SD_Skill_MaskMan_GRL_ALLOWUSE` exist, yet base GRL AllowTags
= Gunhead only). A hard equip gate would make those shipped skills un-usable — so `AllowTags` is
eligibility/loadout-visibility, and the **skill/`RequiredGameplayTags` is the real unlock gate**.
Base weapon-skill coverage per character (existing `*_ALLOWUSE` nodes): BagMan {GRL,HMG},
MaskMan {GRL,HRF,LMG}, Shaman {SMG}; most weapon access flows through `SD_Skill_Global_<CLASS>_Expert`
lines seen in each character's default root.

### Verdict — the mod WORKS on 24097213
- No crash (all overrides load/bind/deserialize; FPackageID 8/8).
- Skill grafts grant global weapon-unlock tags → weapons become usable on the grafted characters.
- `AllowTags` edits (BagMan→pistols, BagMan+OldMan→SMGs) handle those classes' eligibility.
- The mod's cross-character grafting is a valid technique on the current build; nothing the July
  patches changed defeats it.

The **only** real defect remains the stale whole-table `WeaponsDetailsData` override (reverts the
table to April, currently drops 3 orphan dev-test rows). Fixing it is future-proofing, not un-bricking.

### Fix decision (faithful rebase)
Rebuild `WeaponsDetailsData` = **current 56-row base table** + the mod's **18 `AllowTags` edits**
re-applied verbatim (pistols +BagMan, SMGs +BagMan+OldMan), dropping nothing. Faithful to the
original mod's behaviour; removes the whole-table-revert footgun. Skill roots ship unchanged.
(Not going "open every weapon to all 6 characters" — that would change the mod's behaviour, and since
`AllowTags` isn't the equip gate it wouldn't add real unlocks anyway.)

---

## 2026-07-10 — Session 1 (cont.): BUILD — fixed pak built & verified

Built the faithful rebase (`tools/build_fix.sh`, reproducible). Tooling: `retoc` + a new
`tools/tablepatch` (UAssetAPI 1.1.0) for the DataTable edit.

**Method:**
1. Stage current game (hardlinks) + original mod `zzz_` (wins FPackageId collision).
2. `retoc to-legacy` the 6 skill roots from the mod (mod wins; land at canonical `/Game` paths —
   no repathing needed this time, unlike HeavyRifle's 152 pak).
3. `retoc to-legacy` the **current base** `WeaponsDetailsData` (56 rows).
4. `tablepatch patch` (UAssetAPI) applies the mod's **18 AllowTags edits** onto the 56-row base
   table from a vendored `tools/mod_allowtags.json` (rowname → mod AllowTags). Only touches rows
   present in the mod (53), leaving `RFL01_Blue/Green/Red` (base) intact.
5. Assemble legacy tree (7 skill roots + fixed table + `scriptobjects.bin`) → `retoc to-zen`.

**Key de-risker:** UAssetAPI round-trips the base `WeaponsDetailsData` **byte-identically**
(.uasset + .uexp), so the edit changes only the intended AllowTags bytes — no reserialization drift.

**Verified (no game launch):**
- `retoc verify` → **verified**. Container matches original (9 chunks, 8 packages, OnDemandMetaData,
  NoExportInfo, mount `../../../`).
- **All 8 FPackageIds byte-identical** to the original mod → overrides bind to the same base packages.
- Decoded the **shipped** pak in a full mount (0 deserialize failures):
  - `WeaponsDetailsData` = **56 rows**, `RFL01_Blue/Green/Red` present, exactly the 18 AllowTags edits
    (PST01-08,10 +BagMan; SMG01-09 +BagMan+OldMan), **0** other field changes vs current base.
  - Skill roots = mod versions (MaskMan 8 / OldMan 10 / ScavGirl 13 / Shaman 11 children), **0 dangling**.

**Delivered:** `dist/AllWeaponsUnlockableFix/` (fixed `AllSkills_P.pak/.ucas/.utoc` + `readme.txt`).
`docs/fix-notes.md` = what changed + install + test checklist. Added a `dumptree` mode to the shared
datamine decoder (path-preserving, hash-suffixed) for clean base-vs-mod diffs.

### Status
- [x] Diagnosis (mod actually works on 24097213; only defect = stale whole-table override).
- [x] Runtime unlock investigation (skill grafts grant global tags; AllowTags is a soft gate).
- [x] Build the rebased 56-row `WeaponsDetailsData` + repack; verify (retoc + full-mount decode).
- [x] Package `dist/` + fix-notes.
- [ ] **User in-game test on 24097213** (remove original mod → install dist → run docs/fix-notes.md checklist).
- [ ] (optional) confirm original-author permission before any public redistribution.

---

## 2026-07-19 — Session 2: in-game test → ScavGirl carry-perk defect found & fixed

**In-game test came back** (community tester on 24097213): ScavGirl gets carry weight/volume perks
with the mod; an "Equip Runner" unlock appears **twice** on her tree; the 2nd line also unlocks
Medium Equip Gunrunner / Pack Mule / Heavy Container Gunrunner. None of that belongs in a weapons mod.
(This is the exact runtime blind spot Session 1 flagged: "0 dangling" checks references, not the
*gameplay semantics* of a grafted node.)

### Diagnosis (re-decoded live 24097213 paks + our dist pak, full mount)
Base ScavGirl root = **7** children; mod root = **13** (6 grafts appended). The 6 grafts = 4 intended
weapon-ALLOWUSE (MaskMan HRF/GRL/LMG, BagMan HMG) + **2 stray CARRY grafts**:
`SD_Skill_Shaman_PackMule_v1` and `SD_Skill_OldMan_RIG01_AllowUse`.
- **Audited all 4 modified roots — only ScavGirl is contaminated.** MaskMan (+1), OldMan (+3),
  Shaman (+4) are weapon-only. So it's a one-character copy-paste slip by the #110 author.
- Traced the two carry grafts (by SkillName + granted GE):
  - `OldMan_RIG01_AllowUse` → RIG02→03→04 = Equipment Runner / Medium Equip Gunrunner / Pack Mule /
    Heavy Container Gunrunner rigs. ScavGirl's **native** line already has Equipment Runner (RIG03)
    and Equipment Gunrunner (RIG04 = same GE `MediumEquipmentGunRunner_AllowUse1`) → hence the
    **duplicate** "Equip Runner"; the graft additionally hands her Pack Mule + Heavy Container.
  - `Shaman_PackMule_v1` → "Carry Capacity v1–v4" (Shaman's signature carry-weight line).
- **Verdict: bug, not a feature.** The duplication is the tell (nobody adds a 2nd Equipment Runner
  node); it grafts OldMan's + Shaman's whole chains wholesale; only ScavGirl is hit; carry perks are
  out of scope for a weapons mod. Community agreed — keeping it would make her a 2nd Shaman.

### Fix — remove the 2 carry grafts from ScavGirl's root
New tool **`tools/skillpatch`** (UAssetAPI 1.1.0, net8): drops named entries from an
`FWSkillDefinition.ChildSkills` array (the skill-asset analogue of `tablepatch`). Build straight from
our verified dist (no `upstream/` needed — dist already carries all 8 assets incl. the fixed table):
1. Full mount (base hardlinks + our dist as `zzz_`); `retoc to-legacy` all 8 assets.
2. `skillpatch patch` the ScavGirl root → remove `Shaman_PackMule_v1` + `OldMan_RIG01_AllowUse`
   (ChildSkills **13 → 11**). Other 7 assets untouched (incl. the 56-row WeaponsDetailsData).
3. `retoc to-zen` → pak; `retoc verify` → **verified**.

### Verified (no game launch) — decoded the shipped pak, full mount (76.6k files, 0 deserialize fails)
- ScavGirl root = **11 children**: 4 weapon grafts, **0 carry grafts**; native tree intact.
- MaskMan / OldMan / Shaman roots = **unchanged** (weapon-only grafts as before).
- WeaponsDetailsData = **56 rows**, RFL01_Blue/Green/Red present (Session-1 fix preserved).
- Shipped to `dist/`; rebuilt `dist/AllWeaponsUnlockableFix.zip` (readme refreshed, now matches).

### Status
- [x] Weapon-table rebase (defect 1).
- [x] In-game test → surfaced defect 2 (ScavGirl carry grafts).
- [x] Diagnose + fix defect 2 (`skillpatch`; ScavGirl 13→11; re-verify static).
- [ ] **Fresh in-game test of the corrected pak** (duplicate Equip Runner gone; ScavGirl carry back to
      normal; weapons still unlock on MaskMan/OldMan/ScavGirl/Shaman).
- [ ] Relay to the tester / original #110 author (it's their bug too).
- [ ] (optional) confirm original-author redistribution permission before any public upload.

### Pak rename: `AllSkills_P` → `AllWeaponsUnlockable_P`
The shipped container was still carrying the upstream author's filename, so in the Paks folder our
rebuild was indistinguishable from the original. Renamed the dist triple (`git mv`) + `build_fix.sh`
step 6. `_P` retained — it's UE's *patch* suffix and is what mounts the overrides above base content.

- **Safe as a pure file rename; no rebuild needed.** The container name is not embedded anywhere in
  the `.pak`/`.ucas`/`.utoc` — byte-scanned ASCII + UTF-16, **0 hits** for `AllSkills`; the only
  strings in the `.utoc` are the 8 overridden asset paths. `retoc verify` → **verified** on the
  renamed triple. The build script already depended on this being true (step 1 stages the upstream
  mod as `zzz_AllSkills_P` to win the FPackageId collision).
- `upstream/`, `docs/diagnosis.md`, and the Session-1/2 entries above deliberately keep
  `AllSkills_P` — that's the upstream author's **input** filename, not our output. `build_fix.sh`
  step 1 now carries a NOTE so the two don't get "unified" later.
- **Install consequence:** the fix no longer overwrites the original by filename, so a leftover
  `AllSkills_P` now **coexists** instead of being replaced — both mount and collide on the same 8
  assets. Removing the original is now mandatory, not hygiene; `readme.txt` INSTALL step 1 says so.
  (Mount order would currently favour `AllWeaponsUnlockable_P`, but that's incidental to sort order
  and not something to rely on.)

---

## 2026-07-20 — Session 3: the TREES variant (skill-tree redesign)

**Goal (user):** a *secondary* version of AWU where the normally-locked weapon types are added to
each character's skill tree, and buying into that tree is how the class gets unlocked — "add those
expert skills, all of them, into her tree."

### Correction to the premise: Expert v1 doesn't unlock anything
`SD_Skill_Global_<CLASS>_Expert_v1` grants `PlayerSkill.Global.<CLASS>Expert.v1` and a **+5%
accuracy** GE. The unlock lives on a **separate head node** the game already ships:
`SD_Skill_<Char>_<CLASS>_ALLOWUSE` ("HRF training" / "Allow use of HRF"), whose SkillTag *is*
`PlayerSkill.Global.<CLASS>.AllowUse` and whose **child** is Expert_v1. So the user's intended shape
is exactly the game's own idiom, with the unlock one step above v1. Confirmed with the user; built
that way (zero new assets, dev-intended pricing, labels players already recognise).

Devs keep branch cost constant: 5 price points (2000/6500/14000/22500/34500). With a training head
the chain stops at v4; without one it runs v1→v5. SMG/HMG training start at 14000 (late unlocks).

### The data lined up almost perfectly
`GE_Skill_Global_<CLASS>_ALLOWUSE` exists for **exactly** GRL/HMG/HRF/LMG/SMG — precisely the five
classes that are ever locked. PST/RFL have no ALLOWUSE asset anywhere and are allowed to (nearly)
everyone; SHG/GRL00 need no tag. So the whole design is reachable by grafting **existing** nodes —
no `FWSkillDefinition`/`GameplayEffect` authoring. Only gap: **BagMan + pistols**, which rests on the
`AllowTags` widening alone (what #110 did too; every other character uses PST with no PST node, so
`PST.AllowUse` is evidently a universal default).

Character prefixes in these node names are **cosmetic** — all apply the *Global* GE and grant the
*Global* tag. Vanilla already shares `SD_Skill_Global_SMG_Expert_v1` across Gunhead/ScavGirl/Shaman,
so reusing one node in several trees is the base game's own pattern.

### Built (`tools/build_trees.sh`) — from CURRENT vanilla, inheriting nothing from #110
Ships **6** assets (only what changes): 5 roots + the 56-row table. **Gunhead's root is not shipped**
— he already has all 8 Expert lines, and an unmodified override is the exact future-patch footgun
Session 1 removed. Grafts: BagMan +SMG; MaskMan +HMG; OldMan +GRL/SMG/LMG/HMG;
ScavGirl +GRL/HRF/LMG/HMG; Shaman +GRL/HRF/LMG/HMG. Table: 31 rows widened so all 6 characters are
eligible for everything.

New tool mode **`skillpatch add`** — adding a child needs **import-table** entries (a skill the root
never referenced has none), so it synthesises the cooker's pair (Package import holding the `/Game`
path + `FWSkillDefinition` import under it), laid out cooker-style (objects first, outers after).

### The trap that ate most of the session: a bad import is nearly invisible
A graft whose package path is off by one character produces **no error**: the asset is structurally
valid, `to-zen` silently emits `/Engine/UnknownPackage.UnknownExport`, and **`retoc verify` still
says "verified"**. The only symptom is a `null` in `ChildSkills`, visible only by decoding the
finished pak. Hit it twice:
1. **Git Bash argv conversion** — MSYS rewrote a bare `/Game/...` into `C:/Program Files/Git/Game/...`.
2. **CRLF plan file** — Python's `print()` on Windows emits `\r\n`; the shell's `read` strips only the
   `\n`, leaving a stray `\r` on the **last field of every line**. That corrupts exactly one graft per
   asset, which reads like an off-by-one deep in retoc rather than a quoting bug — cost a long detour
   through import layout, name-map and tail-guard theories, and a wrong-turn rebuild sourcing roots
   from the #110 mod, before the real cause showed up in a `patch`-mode name that wouldn't match.

Mitigations: `MSYS2_ARG_CONV_EXCL='*'` in the build, LF forced in `trees_plan.py`, `skillpatch add`
rejects any spec that isn't `<Name>=</Game/...>` with no whitespace, and the build's **final step
decodes the shipped pak and asserts on contents** (`tools/verify_trees.py`) instead of trusting
`retoc verify`.

### Verified (no game launch) — decoded the shipped pak in a full mount, ALL CHECKS PASSED
- each root gained **exactly** the intended training nodes, dropped no native skill,
  **0 null children**, **0 dangling** refs
- table = **56 rows**, `RFL01_Blue/Green/Red` intact, **0** non-`AllowTags` field changes,
  exactly **31** rows widened, every row equippable by all 6 characters
- Gunhead's root not overridden

**Delivered:** `dist/AllWeaponsUnlockableTrees/` + `.zip`, `docs/trees-notes.md`, README table.

### Status
- [x] Design + user check-in (unlock lands on the training node, all characters).
- [x] `skillpatch add`; graft manifest; AllowTags widening; build script; static verification.
- [ ] **In-game test of the Trees pak** — the new branches appear on each character, buying
      `<CLASS> training` unlocks that class, and nothing else about the trees changed.
- [ ] (optional) confirm original-author permission before any public redistribution.

## 2026-07-30 — Session 4: rebase onto build 24479102 (table 56 -> 53)

Game build `24097213` -> `24479102` (weapons-systems overhaul). Full patch analysis lives in
`tfw-update-ops`; what mattered here is one thing.

### What the patch did to us

`WeaponsDetailsData` went **56 -> 53 rows**. The three deleted rows are
`RFL01_Red / RFL01_Blue / RFL01_Green` — the orphan dev-test rows Session 1 went to some trouble
to *preserve*. The devs removed them along with the `DA_WPN_RFL01_v2_VariantA/B/C` assets they
pointed at. `DT_TagToRowHandle` lost the same three (1176 -> 1173).

So Session 1's conclusion inverted: preserving those rows was correct against a base that had
them, and is wrong against a base that does not. `trees_allowtags.json` still listed all three, so
the shipped pak was overriding a 53-row base with a 56-row table — **re-adding rows the devs had
deleted**, and worse, rows whose referenced assets (`VT_Placeholder_Blue` among them) are now
also gone. Live risk was low (nothing references those rows — Session 1 checked
`BP_PlayerLoadout`, `BP_CustomRigLoadouts`, `DT_GachaLootTable`), but "orphan rows" had become
"orphan rows with dangling asset pointers".

Everything else survived: all 6 `EarlyAccess_*_Root` skill trees, `WeaponPartStatsData`,
`ItemDetailsData`. `mod_allowtags.json` (the non-Trees variant) never referenced the cut rows.

### Changes

- `tools/trees_allowtags.json` — dropped the 3 `RFL01_*` entries (**56 -> 53** rownames).
- `tools/verify_trees.py` — `len(ours) == 53`; and rather than deleting the `RFL01_*` check,
  **inverted** it to assert those rows are *absent*, so a future base that re-adds them is caught
  instead of silently shipped. Docstring updated.
- `tools/build_trees.sh` — stopped hardcoding the row count in the step-4 echo.
- `docs/trees-notes.md` — verification section updated, with the reason recorded inline.
- Regenerated `work/decode-out/` (base dumps + filelist). **These were stale from 07-09** and
  nothing in `tools/` regenerates them — the verifier would have compared against the old 56-row
  base and been wrong in both directions.

`31 rows widened` is **unchanged**, which is not obvious: the three cut rows already carried all
six pawn tags in vanilla, so they were never in the widened set. Computed against the fresh base
rather than assumed — an assumed 28 would have failed the build for the wrong reason.

### Verified — ALL CHECKS PASSED

Rebuilt via `tools/build_trees.sh`; `retoc verify` ok, then full-mount decode + `verify_trees.py`:

- all 5 grafted roots present, each gained exactly its intended training nodes, dropped no native
  skill, **0 null children**, **0 dangling refs**
- table = **53 rows**, `RFL01_Blue/Green/Red` **absent**, row set identical to base,
  **0** non-`AllowTags` field changes, exactly **31** widened, every row equippable by all 6
- Gunhead's root still not overridden

**Delivered:** `dist/AllWeaponsUnlockableTrees/` + `.zip` (ucas 81372 -> 79239 B, the 3 rows).

### Status
- [x] Rebase onto the 24479102 base; verifier updated and passing.
- [ ] **Deploy to MO2** — the store still holds the 07-20 pak; not overwritten from here.
- [ ] **In-game test** — still the standing gap; static analysis cannot observe the skill UI.

## 2026-07-30 — Session 4 (cont.): the real break — stale `DataAsset` pointers

Nexus user `disxmfk` reported the gun customization UI not working with the Trees variant after
the update. **They were right, and the cause is bigger than the row-count fix above.**

### What actually breaks

Every `WeaponsDetailsData` row carries a `DataAsset` soft-object pointer (`InventoryDangly[17]`)
naming that weapon's definition asset. Build `24479102` renamed **all** of them:

```
DA_WPN_RFL01_v2  ->  DA_WPN_PLAYER_RFL01      (and so on, every weapon)
```

Both variants' shipped paks were built pre-patch, so every row still pins the `_v2` name — and
because the mod *overrides* the table, the game reads our dead pointers instead of the patched
ones. Measured by decoding each pak in a full game mount against the patched build:

| pak | rows | dangling `DataAsset` |
|---|---|---|
| deployed Trees (07-20) | 56 | **56 / 56** |
| regular (07-19) | 56 | **56 / 56** |
| patched vanilla base | 53 | 0 |
| rebuilt Trees (07-30) | 53 | **0** |
| rebuilt regular (07-30) | 53 | **0** |

So *every weapon in the game* lost its definition pointer for anyone running either mod. Both are
now rebuilt and both verify clean.

### Correction to the entry above

That entry framed this session as "drop 3 rows, update the verifier", and judged the live risk low
because the three deleted `RFL01_*` rows are orphans nothing references. The orphan analysis was
correct and **it was the wrong variable** — the damage is the **53 shared rows**, not the 3 extra
ones. The rebuild fixes it, but for a reason not stated at the time: `retoc to-legacy` re-pulls the
**current** base rows, which carry the corrected `DA_WPN_PLAYER_*` pointers. Dropping the 3 rows
was needed for the verifier; refreshing the pointers is what users will actually notice.

### Not a contradiction

Nexus user `Akelaphobia`, same day, on the regular variant: *"Still works with today's update,
surprisingly."* They were equipping weapons and using the skill tree — both genuinely fine. The
break is on the parts/customization screen. Two users, two surfaces, both reports accurate.

### Ruled out, with evidence

- **usmap / schema drift** — `InventoryDangly` is byte-identical across the old and new usmaps
  (all 27 properties, same order, same types). Our table is not structurally stale.
- **`LevelPartUnlockTable`** — 0 dangling in both mod and base; identical on all 53 shared rows.
  The `DT_*_WeaponPartUnlocks` tables survived.
- **The deleted `DA_WPN_*_BaseTuning_WeaponParts_Curves` tree** — deleted game-wide, but neither
  variant ships them.

`DataAsset` was the **only** non-`AllowTags` field differing from base — on every row.

### Gap this exposed

`build_fix.sh` (regular) ends at `retoc verify`, which is a **container** check — it would never
have caught this, and did not. `build_trees.sh` runs `verify_trees.py` over a real decode, which
is why Trees has content assertions at all. **Neither verifier currently checks that soft-object
pointers resolve against the live build.** Adding a dangling-reference check over `DataAsset` /
`Icon` / `LevelPartUnlockTable` would have caught this class of break automatically, and should
be the next change to both.

### Status
- [x] Both variants rebuilt against the 24479102 base; 0 dangling `DataAsset` in each.
- [ ] **Deploy + release.** MO2 still holds the 07-20 Trees pak; Nexus still serves both old paks.
- [ ] Add a soft-object dangling-reference check to the verifiers.
- [ ] In-game test.

## 2026-07-30 — Session 4 (cont.): `verify_softrefs.py` — catch the whole failure class

The `DataAsset` break was found by a **user**, not by this repo's verification. Three layers all
passed a pak in which every weapon row pointed at a deleted asset:

- `retoc verify` — container only; structurally valid, so it verified.
- `verify_trees.py` — asserted rows, AllowTags, ChildSkills. All correct. Wrong field.
- `build_fix.sh` — had no content verification at all.

The specific bug is fixed above. This closes the **class**.

### What it does

`tools/verify_softrefs.py` walks a decoded dump, collects every `AssetPathName` / `ObjectPath`
reference at any depth, and asserts each resolves against a filelist of the live build. Skips
native namespaces (`/Script/`, transient, temp). Accepts a basename match, so an asset that
*moved* passes while an asset that is *gone* fails. Usable standalone or via `check_dump()`.

It is deliberately field-agnostic. Asserting "`DataAsset` is correct" would fix only the bug we
already know about; the generic form catches `Icon`, `LevelPartUnlockTable`, `DanglyClass`,
`ActivateableAbility`, and anything a future patch renames that nobody has thought about yet.
This is the signature failure mode of a pak mod after a patch — the mod pins a name, the devs
rename the asset, the override silently points at nothing.

### Proved against the actual defect

| dump | result |
|---|---|
| the **broken** deployed pak (07-20) | **63 dangling** — rediscovered the defect unaided |
| rebuilt regular pak | 0 dangling |
| rebuilt Trees pak | 0 dangling |

63, not 56: the 53 shared rows' `DataAsset` plus extra refs inside the three orphan `RFL01_*` rows
(`VT_Placeholder_Blue`, the `RFL01_VariantB/C` classes) — all things the old base still had.

### Wired into both builds as a gate

- `build_trees.sh` — new step `[7/7]`, after `verify_trees.py`.
- `build_fix.sh` — new step `[7/7]`; this script previously ended at `retoc verify`, so it now
  decodes the shipped pak in a full game mount for the first time.

Both **regenerate the base filelist from the live game on every run**. The old base dumps had gone
stale on 07-09 and nothing regenerated them — a check measured against a stale expectation is
worse than no check, and that is a big part of how this went unnoticed. `set -euo pipefail` means
a dangling reference aborts the build before the pak is zipped or shipped.

### Verified end-to-end

Both builds re-run with the gate live: regular **399 references, 0 dangling**; Trees **383
references, 0 dangling**, `ALL CHECKS PASSED` still green.

### Status
- [x] Class-level dangling-reference check, wired into both builds, proven against the real defect.
- [ ] Port to the other pak mods (`UnkillablesRebalanceFix`, `HeavyRifleRebalanceFix`,
      `TFWQuestGiverPortraitPatch`, CMSF) — the script is mod-agnostic, it just needs calling.
- [ ] Nexus release. Users are still served the broken paks.

## 2026-07-31 — Session 4 (cont.): rename to `AllWeaponsUnlockableFix_P`, readme rewrite

Naming was inconsistent: the Trees variant shipped `AllWeaponsUnlockableTrees_P` (matching its
repo/dist folder) while the regular one shipped `AllWeaponsUnlockable_P`. Renamed the regular
output to **`AllWeaponsUnlockableFix_P`** so both are named after their folder and are
distinguishable at a glance in a `Paks\Mods` directory. Updated `build_fix.sh`, both readmes and
`README.md`; rebuilt; MO2 updated.

`AllSkills_P` deliberately **not** touched — that is the upstream author's *input* filename, and
`build_fix.sh:40` already carries a comment saying not to "unify" the two names.

### Upgrade hazard the rename creates

New filenames do **not** overwrite old ones. Anyone with the previous `AllWeaponsUnlockable_P.*`
— or the original `AllSkills_P.*` — ends up with several paks mounting and fighting over the same
8 assets. The readme's install section now lists every name to remove first, Trees included.
Applied the same care locally: the old-named files were **deleted** from the MO2 store, not just
supplemented.

### Readme rewritten (it had gone stale enough to mislead)

- Header still read `build 24097213 / 0.9.3.9.2`.
- Still claimed to ship "the current **56-row** table" — it is 53.
- Still said the original mod wrongly deleted `RFL01_Blue/Green/Red`, "the 3 rows the game added
  since". **The devs have since deleted those rows themselves**, so that paragraph argued for the
  exact opposite of what the mod now does.
- Mojibake em-dashes from an encoding round-trip. Whole file is ASCII now.

Added a plain-language section on the customization-UI break, why some players saw nothing wrong
(equipping and skill trees still worked), and a note that the three removed rows were unused
dev-test entries so nobody reads it as missing weapons.

Also corrected `build_fix.sh`'s header — it described only the pre-patch problem — and renumbered
its steps, which read `1/6..5/6` then `6/7, 7/7, 8/8` after the verification and zip steps landed.

### A stale artifact caught on the way out

`dist/AllWeaponsUnlockableFix.zip` was **never generated by any script**. It sat untouched from
07-19 holding the pre-patch pak (`112133 B`) while the loose files beside it were rebuilt to
`110008 B`. The one artifact a user actually downloads was the stale one — uploading it would
have re-shipped the very bug this session fixed. `build_fix.sh` now generates it every run, with
paks under `Mods/` matching the Trees layout.

### Verified

Rebuilt under the new name: `retoc verify` ok, **399 references, 0 dangling**.

### Release facts (for the Nexus pages)

- Current versions: regular **1.1.0**, Trees **1.0.0** (they are *not* in step).
- Dependency is **Signature Bypass only**. Neither variant ships Lua or Workbench DataTable JSON,
  so neither needs RE-UE4SS or TFWWorkbench. Listing those would send users to install a pinned
  UE4SS build for nothing.
- Paks install to `...\ForeverWinter\Content\Paks\Mods\`, which **does not exist on a stock
  install** — the single most common "installed it, nothing happened" cause.

### Status
- [x] Rename, readme rewrite, zip generation, rebuild + verify, MO2 deploy.
- [ ] **Nexus upload** — users are still served the broken pre-patch paks.
- [ ] Port `verify_softrefs.py` to the other pak mods.
- [ ] In-game test.

## 2026-07-31 — Session 5: the rebuild resurrected the Session-2 carry grafts

Community reports that ScavgirlCarryPerks "may need an update to work with the newest version of
AWU" prompted an interop check. The interop surface is `SD_Skill_EarlyAccess_ScavGirl_ROOT`
(SCP's only asset; this mod's first). Decoding our rebuilt regular pak's copy found the real
problem — **in our pak, not SCP's**:

**The 07-30/31 rebuild shipped ScavGirl's root with 13 children again.** `SD_Skill_Shaman_PackMule_v1`
and `SD_Skill_OldMan_RIG01_AllowUse` — the exact two stray carry grafts Session 2 removed as
"bug, not a feature" — were back, along with the duplicate "Equip Runner" node they cause.

### Why: the fix lived in the artifact, not the pipeline

Session 2 built its correction "straight from our verified dist (no `upstream/` needed)" — a
one-off manual pipeline. `build_fix.sh` itself kept pulling all skill roots from `upstream/`,
carry grafts included. Session 4's patch-rebase was the first end-to-end `build_fix.sh` run since,
so it faithfully resurrected the upstream defect. Every check passed because every check was
*reference*-shaped: the carry grafts point at perfectly real assets. `verify_softrefs.py` is
constitutionally blind to a semantic regression, exactly as Session 1 warned ("0 dangling checks
references, not the gameplay semantics of a grafted node").

Caught **before Nexus** — but only just: HANDOFF's "do this first" was pointing at this zip.
The broken-but-verified pak was deployed to MO2 (disabled profile-wide, so nothing ran it).

### Fix, in the pipeline this time

- **`build_fix.sh` step 3 (new): strip the 2 carry grafts** from ScavGirl's root via
  `skillpatch patch` on every build. Exits non-zero unless exactly both are removed.
- **`tools/fix_expected_grafts.json` (new): the intended graft set per root** — Session 2's
  verified design, vendored as data.
- **`tools/verify_grafts.py` (new), wired into step 8:** asserts every shipped root's ChildSkills
  == current base + exactly the manifest. Catches stray grafts (this regression), lost grafts, and
  native children our frozen override would revert (the root analogue of the WeaponsDetailsData row
  problem). Base roots are re-dumped from the live game in the same run, so the expectation cannot
  go stale. Full-mount duplicate dumps from case-renamed dirs (`BagMan`/`Bagman`, `OldMan`/`Oldman`
  — 24479102 case renames) are handled: one copy must match the design; extra copies may only be
  the base's own alias.
- **Negative-tested first:** against the regressed dump, `verify_grafts.py` failed naming exactly
  the two strays and nothing else; the OldMan alias false-positive found in that run was fixed
  before the tool was trusted.

### Rebuilt + verified + redeployed

`ChildSkills 13 -> 11`; table 53 rows / 18 AllowTags edits unchanged; 397 soft refs, 0 dangling;
**all 6 roots match the intended design**; zip regenerated; MO2 redeployed hash-identical
(regressed pak backed up to the session scratchpad).

| artifact | inner `.ucas` | status |
|---|---|---|
| rebuilt regular (07-31 pm) | **110,000 B** | ✅ ship this |
| regressed regular (07-31 am) | 110,008 B | ❌ carry grafts back — do not ship |
| pre-patch regular | 112,133 B | ❌ stale table + dead DataAsset pointers |

Eight bytes between good and regressed — check exactly, not approximately.

**Trees is unaffected** (11 children, weapon grafts only — it never inherits upstream's roots).

### Interop with ScavgirlCarryPerks (the report that started this)

- SCP's Combined variants bundle the same 4 weapon ALLOWUSE grafts as our ScavGirl set + their
  carry line — still design-compatible with both AWU variants.
- With the regressed AWU, running either AWU variant alongside SCP-Combined meant *two different
  mods* fighting over her root, one of them carrying the buggy wholesale carry chain (duplicate
  Equip Runner). Plausibly the observed "SCP needs an update" — pending confirmation of where
  those reports came from.
- **Which pak wins the ROOT collision in-game is unresolved.** Both override the same FPackageId;
  mount order was already flagged (Session 2) as "not something to rely on". A decoder-mount
  experiment gave an order that contradicts the game's believed later-alphabetical rule, so the
  decoder is not a model of the game here. → launch-session item: enable AWU regular +
  SCP-Combined together and see whose ScavGirl tree renders.

### Status
- [x] Regression found, root-caused, fixed in the pipeline, rebuilt, redeployed.
- [x] `verify_grafts.py` gates every future `build_fix.sh` run.
- [ ] Nexus upload — now actually safe from this defect class.
- [ ] Launch session: AWU+SCP collision winner; in-game test of both variants.

## 2026-07-31 — Session 5 (cont.): clean-room rebuild — the regular Fix ships zero upstream bytes

Sylvia read page #110: the author is **LassyMorphee** and the page **grants no permissions** —
so the regular Fix, which shipped six roots converted out of their pak, was not cleared for
upload. Decision (Sylvia): **rebuild from vanilla**, the way Trees always was.

### What changed

`build_fix.sh` rewritten end-to-end. No upstream staging step exists anymore:

- **4 roots from CURRENT vanilla** (`to-legacy` from the game paks), grafted by our own
  `skillpatch add` per `fix_expected_grafts.json`. Spec order mirrors the historical output
  (HRF, GRL, LMG, HMG). Live-build casing used for graft paths (`ActiveCharacters/Bagman/…`).
- **BagMan/Gunhead roots not shipped** — upstream shipped them unmodified, and an unmodified
  override is the future-patch footgun Session 1 removed from Trees. 5 shipped assets, not 8
  (build asserts the count).
- **AllowTags by rule, not by vendored decode.** New `tools/gen_allowtags.py`: every PST/SMG row
  becomes equippable by all six characters, derived from the CURRENT base table each build.
  Produces exactly the historical 18 edits on today's base — and keeps working if the devs add
  PST/SMG rows. `mod_allowtags.json` (decoded from LassyMorphee's pak) retired; git history
  keeps it for diffing.
- The carry-graft strip step is **gone because it has nothing to strip** — upstream's roots never
  enter the pipeline. `verify_grafts.py` still gates the output all the same.

### Verified

- Container verified; **381 soft refs, 0 dangling**; **all 6 roots match the design manifest**
  (the 2 unshipped ones verify as base-content in the mount).
- **A/B against the previous (upstream-derived) build:** every root's ChildSkills identical;
  WeaponsDetailsData identical on **all 53 rows, every field**. Functionally the same pak.
- Deployed to MO2, hash-verified; previous pak backed up to the session scratchpad.

| artifact | inner `.ucas` | status |
|---|---|---|
| clean-room regular (07-31, this) | **75,174 B** | ✅ ship this — cleared, zero upstream bytes |
| upstream-derived, grafts fixed (07-31 am) | 110,000 B | superseded — correct but ships their roots |
| upstream-derived, carry regression | 110,008 B | ❌ never ship |
| pre-patch | 112,133 B | ❌ never ship |

### Status
- [x] Provenance question closed: both variants are clean-room; only the *design* is
      LassyMorphee's, credited in every shipped readme.
- [x] **Nexus upload (both variants) — done 2026-07-31 17:25Z**: regular **1.2.1**, Trees
      **1.1.1**, both on page **133**. Verified 2026-08-01 (below).
- [ ] Courtesy/bug-relay DM to LassyMorphee (their ScavGirl carry slip) — owed on every path.
- [ ] In-game pass on 24479102.

## 2026-08-01 — Session 6: the upload verified, and a stale readme that did ship

Both files re-downloaded from page 133 and compared entry-by-entry against the repo's tracked
zips. **The paks are exactly right** — all three container files byte-identical in both variants,
inner `.ucas` **75,174** (regular) and **79,239** (Trees). The stale-*pak* failure class that
Sessions 4 and 5 kept catching did not happen. Page 133 hosts **both** variants as two files;
Trees has no separate page (open question since 07-31, now closed).

### But the Trees readme shipped stale

`readme.txt` in the uploaded Trees zip is the **07-20** copy. `build_trees.sh:85` copies
`tools/trees_readme.txt` into the build, and that source was edited twice on 07-31 — `3808a4d`
(pak rename) and `591a233` (LassyMorphee naming) — but **`build_trees.sh` was never re-run after
either**. `build_fix.sh` *was* re-run for the clean-room rebuild, which is why regular's readme is
current and only Trees drifted. `dist/AllWeaponsUnlockableTrees/readme.txt` has exactly one commit
in its history (`309d2b6`, 07-20), which is the tell.

Two user-facing consequences:

1. **The uninstall step names a file that no longer exists.** It says to remove `AllSkills_P.*` or
   `AllWeaponsUnlockable_P.*`; the regular variant now ships `AllWeaponsUnlockableFix_P.*`. A user
   installing both reads that line, removes nothing, and gets the same-assets collision the step
   exists to prevent — the documented "installed it, nothing happened" trap, shipped as advice.
2. **It does not name LassyMorphee**, and drops the "shares none of the original mod's files"
   line. `CREDITS.md:111` claims the 07-31 attribution sweep covered "both shipped readme.txt
   files" — true of the sources, false of the Trees artifact.

### Fixed locally; re-upload is owed

`readme.txt` swapped inside `dist/AllWeaponsUnlockableTrees.zip` and the loose `dist/` copy
refreshed from `tools/trees_readme.txt`. The three pak entries were copied through verbatim and
re-hashed after the rewrite: **unchanged**. The 79,239 B build that was verified on `24501089` is
not disturbed — only the text changed.

**Owed: re-upload Trees.** Regular is correct as shipped and needs nothing.

### The lesson, which is the same one twice

Session 4 caught `dist/AllWeaponsUnlockableFix.zip` never being generated by any script. This is
that defect's sibling: the script *does* generate it, but nothing asserts the artifact is newer
than its inputs. A build whose source files changed after the last run is stale, and no check we
have says so. Every check we own — `retoc verify`, `verify_softrefs.py`, `verify_grafts.py` —
points at the pak's *contents*, and all of them passed, because the pak was never the problem.

## 2026-08-01 — Session 6 (cont.): the artifact gate, and a fix that had to be discarded first

New **`tools/verify_artifacts.py`** — asserts `dist/` still agrees with `tools/`. It needs no game,
no retoc, no usmap and no .NET, which is the point: the toolchain lives on `H:` (SylDesk) and the
check has to be runnable on any machine immediately before an upload.

### The in-build gate that was asked for cannot work

The obvious fix is "fail the build if an input is newer than its output". It cannot catch this
defect. The build *copies the readme in*, so by the time any in-build check ran the artifact would
already be fresh. The condition is "the build was not run", and no part of a build run can observe
it. The check has to live outside the build. Both scripts do now call it (`--stamp` then `--only`),
but for a different purpose: catching a *partial* build, and keeping one definition of correct.

### A first draft was written, tested, and thrown away

Draft 1 compared **git commit times**: fail if an input's last commit is newer than the artifact's.
Against a known-good `dist/` it reported **six false failures out of seven** — `tools/build_fix.sh`
reads as "newer" than a 347-byte `.pak` that is entirely current, because git only advances a
file's commit time when its *bytes* change and a rebuild routinely reproduces byte-identical
containers. It would have been trusted and it would have been wrong. mtimes fail for a different
reason: a fresh clone stamps everything with the checkout time, so they mean nothing on any machine
that did not build the artifact.

The sound version is a **build stamp**: `--stamp` writes `dist/<variant>/BUILD.json` recording the
sha256 of every input the build consumed, and the checker fails if any of them has moved since.
That compares inputs to *what the build actually used* rather than to a proxy for it, so it covers
the JSON manifests and the build scripts too — not just the readmes, which are the only inputs a
content comparison can reach.

### What it checks

Loose `dist/<variant>/readme.txt` vs its `tools/` source · the readme **inside the zip** vs the
same source (two separate copy steps, they have drifted independently) · the zip holds exactly the
4 expected entries · **each zip container is byte-identical to the loose file beside it** (Session
4's defect, stated directly) · every input recorded in `BUILD.json` still hashes the same.
Newlines are normalised — the loose readme is a tracked text file subject to `core.autocrlf` while
the zip carries the builder's bytes, and failing on that would only teach people to ignore the
script.

### Negative-tested against the real thing

**`tools/test_verify_artifacts.py`**, 8 scenarios, all passing. Scenario B is not a simulation: it
rebuilds the zip **exactly as uploaded** by taking `tools/trees_readme.txt` at `309d2b6` and the
current paks — confirmed byte-identical to a copy of the actual Nexus download — and asserts the
checker rejects it. Also covered: a zip container drifting from its loose file, a hand-edited
`dist/` readme, an input edited after the stamp, an empty stamp, and a missing `dist/`. The last
two exist because of `verify_softrefs.py`'s lesson — a check that examined nothing must fail, not
pass. Everything runs in a temp mirror; the real `dist/` is never touched.

### Deliberately not stamped yet

No `BUILD.json` was written for the current artifacts. A stamp asserts "this pak was built from
these exact inputs", and hand-writing one today would assert a build that never happened — the
Trees pak is from 07-30 and its sources moved on 07-31. That is precisely the lie the tool exists
to catch. The checker reports the absence as a note and passes; the next real build writes a
truthful one.

### Status
- [x] `verify_artifacts.py` + negative-test suite; both builds call it; step numbering in
      `build_trees.sh` fixed on the way past (it read `1/5..4/5`, `5/6`, `6/6`, `7/7`, then an
      unnumbered zip step — the same drift `build_fix.sh` had in Session 4).
- [ ] **Re-upload Trees** — the readme fix is in `dist/`, not on Nexus.
- [ ] First real build on `H:` will write the first `BUILD.json` for each variant.

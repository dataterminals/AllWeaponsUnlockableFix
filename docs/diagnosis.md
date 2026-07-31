# Diagnosis — All Weapons Unlockable on build 24097213 (0.9.3.9.2)

**Mod:** Nexus #110 by LassyMorphee, ships 2026-04-15. **Method:** decoded the mod's pak vs. the live game with
CUE4Parse (base, mod-only, and base+mod full mounts), parsed the mod `.utoc` with `retoc`, and
computed FPackageIds to confirm runtime binding. Repro scripts live in `work/` (`analyze_skills3.py`,
`diff_weapons.py`, `fpackageid.py`).

## TL;DR

Static analysis finds **no crash-level break**. The mod loads, binds, and works on 24097213. Its one
real defect is a **stale whole-table override of `WeaponsDetailsData`** that reverts the weapon table
to its April state — today that only drops 3 orphan dev-test rows, but it's a latent footgun and the
thing worth fixing.

## The mod = 8 pak overrides

`retoc info AllSkills_P.utoc` → 8 packages / 9 chunks, mount `../../../`, TOC `OnDemandMetaData`,
container header `NoExportInfo`, `verified`.

- `Blueprints/Data/WeaponsDetailsData` — master weapon DataTable.
- 7 skill-tree roots: `SD_Skill_EarlyAccess_{BagMan,Gunhead,MaskMan,OldMan,ScavGirl,Shaman}_Root`
  plus `GA_Skill_EarlyAccess_Gunhead_Root`.

## 1. Every override binds at runtime (FPackageId 8/8)

UE5 IoStore resolves overrides by **FPackageId = `CityHash64(lowercased package FName, UTF-16LE)`**,
not by directory path. `retoc manifest` shows all 8 packages cooked at their canonical `/Game/...`
names; the computed CityHash64 of each matches the utoc chunk id exactly (8/8, `work/fpackageid.py`).

- The mod cooked BagMan under `.../EarlyAccessTrees/BagMan/` while the base ships `.../Bagman/`.
  Because the name is lowercased before hashing, both hash to the same id — **the case mismatch does
  not break the override.** (Same red-herring as HeavyRifle's bare paths.)

## 2. Skill-tree overrides are safe (0 dangling references)

Each root is an `FWSkillDefinition` whose `ChildSkills` array points at the weapon-unlock skill nodes.
Resolving every reference in all 7 roots against the current game filelist:

| Root | base children | mod children | grafted by mod | dangling |
|---|---|---|---|---|
| BagMan | 7 | 7 | 0 (no-op) | 0 |
| GA_Gunhead | 0 | 0 | 0 (no-op) | 0 |
| SD_Gunhead | 11 | 11 | 0 (no-op) | 0 |
| MaskMan | 7 | 8 | 1 | 0 |
| OldMan | 7 | 10 | 3 | 0 |
| ScavGirl | 7 | 13 | 6 | 0 |
| Shaman | 7 | 11 | 4 | 0 |

Grafted skills (all resolve in 24097213): `SD_Skill_MaskMan_HRF/GRL/LMG_ALLOWUSE`,
`SD_Skill_BagMan_HMG_ALLOWUSE`, `SD_Skill_OldMan_RIG01_AllowUse`, `SD_Skill_Shaman_PackMule_v1`.
Every mod root is a **superset** of the current base root (drops none of the game's current skills),
and all 8 mod assets **deserialize cleanly** in the full mount — no `ObjectSerializationError`.

## 3. `WeaponsDetailsData` — stale whole-table override (the real issue)

- **53 rows (mod) vs 56 rows (base).** No schema drift — the row struct is identical; no fields blanked.
- The mod changes exactly **one field, `AllowTags`, on 18 rows** (its intended effect):
  - `PST01-08, PST10` (9 pistols): `+Pawn.Player.BagMan`
  - `SMG01-09` (9 SMGs): `+Pawn.Player.BagMan, +Pawn.Player.OldMan`
- Because it is a **whole-table** override, it **deletes the 3 rows the current build added**:
  `RFL01_Blue / RFL01_Green / RFL01_Red`.

## 4. The 3 deleted rows are orphan dev-test rows

`RFL01_Blue`: `DanglyName="AK BLUE VARIANT"`, `DanglyDescription="for testing. blue ak"`, placeholder
texture `VT_Placeholder_Blue`, class `BP_WPN_RFL01_VariantB`, `Value=0`. Searched `BP_PlayerLoadout`,
`BP_CustomRigLoadouts`, `DT_GachaLootTable` and the game filelist — **nothing references** the
`RFL01_*` variant rows or the `RFL01_VariantB/C` assets. They are internal test entries; deleting
them via the override is harmless *today*.

## Why "broken with the update," and the fix

The whole-table override reverts `WeaponsDetailsData` to April on every load. That's benign right now
(only 3 orphan test rows differ), but it's a **latent footgun**: any future patch that adds or
rebalances a weapon row is silently reverted while the mod is installed. This is the strongest
static explanation for a compatibility complaint, and the correct thing to repair.

**Proposed fix:** rebuild `WeaponsDetailsData` = the **current 56-row base table** + the mod's 18
`AllowTags` edits re-applied, dropping nothing → a future-proof rebase. Ship the 7 skill-tree roots
unchanged (already correct).

**Caveat (honest):** static asset analysis cannot observe the game's skill-unlock/UI runtime logic.
If the observed break is a *crash* or *weapons-not-unlocking* rather than the stale table, the cause
is a runtime behaviour change (e.g. the build now validating that a grafted skill's tag matches the
character) not visible in the assets — that needs the exact in-game symptom / a crash log to pin down.

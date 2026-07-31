# Fix notes — what changed and how to test

Target build: **24097213 (0.9.3.9.2)**. Original mod: **All Weapons Unlockable** (Nexus #110, April 2026).

## The change (one thing)

The mod's `WeaponsDetailsData` override was a **whole-table override frozen at April** (53 rows). It
overwrote the live **56-row** table, deleting the 3 rows the current build added
(`RFL01_Blue/_Green/_Red`). This fix **rebases** the override onto the current 56-row table and
re-applies the mod's **18 `AllowTags` edits**, dropping nothing.

**Second fix (2026-07-19, after in-game testing).** ScavGirl's skill-tree root shipped **2 stray
carry-perk grafts** alongside her 4 intended weapon grafts — `SD_Skill_Shaman_PackMule_v1` (Shaman's
"Carry Capacity" line) and `SD_Skill_OldMan_RIG01_AllowUse` (a full rig chain that *duplicates* the
Equipment Runner line she already has natively, and adds Pack Mule + Heavy Container Gunrunner rigs).
This was an accident in the original #110 mod (only ScavGirl is affected; the other 3 modified
characters got weapon-only grafts). Both are removed (ChildSkills **13 → 11**); her native tree and
the 4 weapon grafts are kept.

| Piece | Action | Why |
|---|---|---|
| `WeaponsDetailsData` | **rebuilt** = current 56-row base table + the mod's 18 AllowTags edits | keeps `RFL01_Blue/Green/Red`; stops reverting the live table to April; preserves the mod's character-access change |
| `ScavGirl` skill root | **patched** — dropped 2 stray carry grafts (PackMule + OldMan rig line) | removes the duplicate Equip Runner line + accidental carry perks; keeps her 4 weapon grafts |
| Other 6 skill roots | **kept** (re-cooked onto the current build) | grafted weapon-ALLOWUSE skills all resolve (0 dangling); this is the actual unlock mechanism |

The 18 AllowTags edits (identical to the original mod): pistols `PST01-08,10` gain `Pawn.Player.BagMan`;
SMGs `SMG01-09` gain `Pawn.Player.BagMan` + `Pawn.Player.OldMan`.

## How it was built (reproducible — `tools/build_fix.sh`)

1. Stage current game (hardlinks) + original mod as `zzz_` so it wins the FPackageId collision.
2. `retoc to-legacy` the 6 skill roots from the mod (mod wins; imports resolve vs current base).
3. `retoc to-legacy` the **current base** `WeaponsDetailsData` (56 rows).
4. `tools/tablepatch` (UAssetAPI) applies the mod's 18 AllowTags edits onto the 56-row table.
5. Assemble the legacy tree (7 skill roots + fixed table + `scriptobjects.bin`) and `retoc to-zen`.

## How it was verified (without launching the game)

- `retoc verify` on the rebuilt container → **verified**.
- **All 8 FPackageIds byte-identical** to the original mod → the overrides bind to the same base
  packages (and `CityHash64` of each `/Game` path matches, 8/8).
- Decoded the **shipped** pak in a full game mount (76.6k files, 0 deserialize failures):
  - `WeaponsDetailsData` = **56 rows**, `RFL01_Blue/Green/Red` present, exactly the 18 AllowTags
    edits applied, **0** other field changes vs the current base table.
  - Skill roots = the mod versions (MaskMan 8 / OldMan 10 / ScavGirl 13 / Shaman 11 children),
    **0 dangling** references, 0 null children.
- UAssetAPI round-trips the base table **byte-identically**, so the edit changes only the intended
  AllowTags bytes.

## Test checklist (build 24097213)

1. Remove the original mod; install `dist/AllWeaponsUnlockableFix/` into `…\Content\Paks\Mods\`.
2. Reaches main menu and loads a mission without crashing.
3. In the skill trees, the extra weapon-class unlocks appear on MaskMan/OldMan/ScavGirl/Shaman
   (HRF/GRL/LMG/HMG "training" nodes); purchasing them lets those characters use the weapons.
4. BagMan can equip pistols; BagMan/OldMan can equip SMGs.
5. `…\Saved\Crashes\` stays empty (no `ObjectSerializationError` for `WeaponsDetailsData` or the
   skill roots).

## Caveats

- **The original mod already worked on 24097213** (no crash; skill grafts resolve). This rebuild is a
  correctness/future-proofing pass: it stops the whole-table override from reverting the live weapon
  table (currently only 3 orphan dev-test rows, but any future weapon row would be dropped too).
- `AllowTags` is a soft eligibility list, not the hard equip gate (the skill/`RequiredGameplayTags`
  is) — so the character-access edits mainly affect loadout/shop visibility for those classes.
- A future patch that changes the weapon table warrants a rebuild — re-run `tools/build_fix.sh`.
- Attribution: original mod by LassyMorphee (Nexus #110); this is a community compatibility rebuild.

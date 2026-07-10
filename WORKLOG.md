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

### Next
- [ ] Confirm with user the exact observed symptom (crash? weapons not unlocking? just stale?).
- [ ] Build the rebased 56-row `WeaponsDetailsData` (base + 18 AllowTags patches) and repack.
- [ ] Verify the rebuilt pak (retoc verify + decode round-trip in a full mount).
- [ ] Package `dist/` + install/test notes; user in-game test on 24097213.

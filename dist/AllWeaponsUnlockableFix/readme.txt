All Weapons Unlockable — Fix (for The Forever Winter, build 24097213 / 0.9.3.9.2)
================================================================================

A compatibility rebuild of the "All Weapons Unlockable" mod (Nexus #110).

WHAT THIS IS
  A single pak (AllSkills_P.pak/.ucas/.utoc) — a drop-in replacement for the original mod's
  pak. Same 8 overrides (the master weapon table + the 7 character skill-tree roots), but the
  weapon table is rebased onto the CURRENT game version so it no longer reverts recent content.

WHAT CHANGED vs the original mod
  - The original overrode the whole WeaponsDetailsData table with a stale (April) 53-row copy,
    which deleted the 3 rows the game has added since (RFL01_Blue/Green/Red). This rebuild ships
    the current 56-row table with the mod's character-access edits re-applied on top, so nothing
    is deleted or reverted.
  - The 7 skill-tree roots are unchanged (they were already fine).
  - Net effect for you is the same as the original mod (all weapons unlockable / usable across
    characters), just without the stale-table side effects, and future-proof against patches.

INSTALL
  1. Remove the original mod's files (the old AllSkills_P.pak/.ucas/.utoc).
  2. Copy AllSkills_P.pak, AllSkills_P.ucas, AllSkills_P.utoc into:
       ...\The Forever Winter\Windows\ForeverWinter\Content\Paks\Mods\
     (create the "Mods" folder if it doesn't exist; that's where pak mods go.)
  3. Launch. No UE4SS / framework dependency — this is a plain pak mod.

UNINSTALL
  Delete the three AllSkills_P files.

NOTES
  - Built and verified against game build 24097213 (0.9.3.9.2). A future patch that changes the
    weapon table may warrant a rebuild (re-run tools/build_fix.sh in the repo).
  - Original mod by its Nexus #110 author; this is a community compatibility rebuild.

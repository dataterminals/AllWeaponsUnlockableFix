All Weapons Unlockable — Fix (for The Forever Winter, build 24097213 / 0.9.3.9.2)
================================================================================

A compatibility rebuild of the "All Weapons Unlockable" mod (Nexus #110).

WHAT THIS IS
  A single pak (AllWeaponsUnlockable_P.pak/.ucas/.utoc) — a drop-in replacement for the original mod's
  pak. Same 8 overrides (the master weapon table + the 7 character skill-tree roots), with two
  corrections vs the original: the weapon table is rebased onto the CURRENT game build, and
  ScavGirl's skill tree no longer grants stray carry-capacity perks.

WHAT CHANGED vs the original mod
  1. Weapon table (WeaponsDetailsData). The original overrode the whole table with a stale
     (April) 53-row copy, deleting the 3 rows the game added since (RFL01_Blue/Green/Red). This
     rebuild ships the current 56-row table with the mod's character-access edits re-applied on
     top, so nothing is deleted or reverted (and it's future-proof against later patches).
  2. ScavGirl skill tree. The original accidentally grafted two carry-capacity lines onto
     ScavGirl on top of the intended weapon unlocks: a duplicate "Equipment Runner" rig chain
     (Pack Mule / Gunrunner / Heavy Container rigs) and Shaman's "Carry Capacity" line. That
     gave her carry perks she shouldn't have (essentially a second Shaman). This build removes
     those two grafts; she keeps her native rig line and the four intended weapon unlocks. The
     other characters' skill roots are untouched.

  Net effect: same as the original mod (all weapons unlockable / usable across characters),
  minus the stale-table revert and minus ScavGirl's accidental carry perks.

INSTALL
  1. Delete the original mod's files (AllSkills_P.pak/.ucas/.utoc). REQUIRED, not optional:
     this rebuild ships under a different filename, so it no longer overwrites the original.
     Leave both in place and both load and fight over the same 8 assets.
  2. Copy AllWeaponsUnlockable_P.pak, AllWeaponsUnlockable_P.ucas, AllWeaponsUnlockable_P.utoc into:
       ...\The Forever Winter\Windows\ForeverWinter\Content\Paks\Mods\
     (create the "Mods" folder if it doesn't exist; that's where pak mods go.)
  3. Launch. No UE4SS / framework dependency — this is a plain pak mod.

UNINSTALL
  Delete the three AllWeaponsUnlockable_P files.

NOTES
  - Built and verified against game build 24097213 (0.9.3.9.2). A future patch that changes the
    weapon table may warrant a rebuild.
  - Original mod by its Nexus #110 author; this is a community compatibility rebuild.

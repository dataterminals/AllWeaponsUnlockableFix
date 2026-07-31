All Weapons Unlockable - Fix (for The Forever Winter, build 24479102)
================================================================================

A compatibility rebuild of the "All Weapons Unlockable" mod (Nexus #110).

WHAT THIS IS
  A single pak (AllWeaponsUnlockableFix_P.pak/.ucas/.utoc) - a drop-in replacement for the
  original mod's pak, with the same effect in-game. It is built entirely from the current game's
  own files (none of the original mod's files are included or required) and ships 5 overrides:
  the master weapon table plus the 4 skill-tree roots that actually change (Bag Man's and Gun
  Head's trees don't change, so this build doesn't touch them - one less thing to break in a
  future patch).

UPDATED FOR THE JULY 2026 WEAPONS PATCH (build 24479102)
  That patch renamed every weapon's underlying data asset. Any build of this mod made before it
  still pointed at the old names, and because the mod replaces the whole weapon table, the game
  used those dead pointers instead of its own working ones. The visible symptom was the gun
  customization screen not working properly. Equipping weapons and the skill trees still worked,
  which is why not everyone noticed it.

  This build is rebased onto the patched game, so every pointer resolves again. Nothing about
  what the mod DOES has changed - same weapon unlocks, same character access.

  If you are on the July 2026 update, you want this build.

WHAT CHANGED vs the original mod
  1. Weapon table (WeaponsDetailsData). The original replaced the whole table with a frozen
     copy, which reverted the live table to an older state. This rebuild re-pulls the CURRENT
     table on every build and re-applies the mod's 18 character-access edits on top, so nothing
     is reverted and it survives future patches far better.
  2. ScavGirl skill tree. The original accidentally grafted two carry-capacity lines onto
     ScavGirl on top of the intended weapon unlocks: a duplicate "Equipment Runner" rig chain
     (Pack Mule / Gunrunner / Heavy Container rigs) and Shaman's "Carry Capacity" line. That
     gave her carry perks she shouldn't have (essentially a second Shaman). This build does not
     carry those grafts; she keeps her native rig line and the four intended weapon unlocks.
  3. Provenance. This build is re-created from the current game files with the same intended
     changes, rather than repackaging the original mod's files. Functionally identical, but
     nothing in the download originates from the original pak.

  Net effect: same as the original mod (all weapons unlockable / usable across characters),
  minus the stale-table revert and minus ScavGirl's accidental carry perks.

  Note: build 24479102 also removed three unused developer test entries from the weapon table
  (RFL01_Red / RFL01_Blue / RFL01_Green - placeholder "blue AK" style rows). Nothing in the game
  referenced them and nothing is lost; the table is simply 53 rows now instead of 56.

INSTALL
  1. Delete any older copy of this mod first. REQUIRED, not optional - older builds shipped as
     AllWeaponsUnlockable_P.* and the original mod ships as AllSkills_P.*, so the new files will
     NOT overwrite them. Leave any of them in place and they all load and fight over the same 8
     assets. Remove:
       - AllSkills_P.pak/.ucas/.utoc             (the original Nexus #110 mod)
       - AllWeaponsUnlockable_P.pak/.ucas/.utoc  (any earlier build of this fix)
     Also remove the Trees variant (AllWeaponsUnlockableTrees_P.*) if you have it - pick one.
  2. Copy AllWeaponsUnlockableFix_P.pak, AllWeaponsUnlockableFix_P.ucas,
     AllWeaponsUnlockableFix_P.utoc into:
       ...\The Forever Winter\Windows\ForeverWinter\Content\Paks\Mods\
     (create the "Mods" folder if it doesn't exist; that's where pak mods go.)
  3. Launch. No UE4SS / framework dependency - this is a plain pak mod.

  Mod Organizer 2 users: install the zip directly. The paks are already under Mods/ inside the
  archive, so no data directory needs setting by hand.

UNINSTALL
  Delete the three AllWeaponsUnlockableFix_P files.

NOTES
  - Built and verified against game build 24479102. Verification decodes the finished pak inside
    a full game mount, asserts every asset reference it contains still resolves, and asserts
    each skill root contains exactly the intended additions and drops nothing the game has.
  - A future patch that renames or restructures weapon assets will need another rebuild.
  - Original mod "All Weapons Unlockable" by LassyMorphee (Nexus #110); this is a community
    compatibility rebuild.

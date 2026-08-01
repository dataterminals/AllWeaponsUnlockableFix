All Weapons Unlockable — TREES (for The Forever Winter, build 24097213 / 0.9.3.9.2)
===================================================================================

An alternative take on "All Weapons Unlockable" (Nexus #110): instead of handing the weapons
over, it puts every character's locked weapon classes into their SKILL TREE, so you earn them.

WHAT THIS IS
  A single pak (AllWeaponsUnlockableTrees_P.pak/.ucas/.utoc). Each character gets a new,
  purchasable branch for every weapon class they're normally locked out of:

      <CLASS> training     2,000 XP     <- buying this UNLOCKS the class
        +- <CLASS> expert v1   6,500 XP    +5% accuracy
           +- expert v2       14,000 XP
              +- expert v3    22,500 XP
                 +- expert v4 34,500 XP

  Nothing is unlocked for free — every node is bought with XP like any other skill. These are
  the game's OWN skill nodes and the devs' own prices; the mod only makes them reachable from
  characters that couldn't see them before. (SMG and HMG training are priced by the devs as
  late unlocks at 14,000 XP with a shorter expert chain — that's vanilla, not a change.)

WHAT EACH CHARACTER GAINS
  Scav Girl    GRL, HRF, LMG training (2,000 each) + HMG training (14,000)
  Shaman       GRL, HRF, LMG training (2,000 each) + HMG training (14,000)
  Old Man      GRL, LMG training (2,000 each) + SMG, HMG training (14,000 each)
  Mask Man     HMG training (14,000)   — he already has GRL/HRF/LMG natively
  Bag Man      SMG training (14,000)   — he already has GRL natively
  Gun Head     unchanged — he already has all 8 weapon-expert lines

  Pistols, rifles and shotguns aren't skill-gated for anyone, so they're handled by the
  eligibility change below rather than by a new node.

  Also: every weapon row's AllowTags now lists all six characters, so once a class is unlocked
  the weapons in it actually show up as equippable.

HOW IT DIFFERS FROM "AllWeaponsUnlockableFix"
  The Fix is a faithful repair of the original mod (weapons become available across characters).
  This is a REDESIGN: same end state, but gated behind skill purchases instead of granted.
  Install ONE of them, not both — they override the same assets and will fight.

  It's also built from scratch off the CURRENT game files, so it carries none of the original
  mod's baggage: no stale weapon table, no stray carry-capacity perks on Scav Girl, and it
  ships only the 6 assets it actually changes (Gun Head's tree isn't touched at all).

INSTALL — manual
  1. Remove any other "All Weapons Unlockable" pak first (AllSkills_P.* or
     AllWeaponsUnlockableFix_P.*). REQUIRED — they override the same assets.
  2. Extract this zip into:
       ...\The Forever Winter\Windows\ForeverWinter\Content\Paks\
     The zip already contains the "Mods" folder, so the three pak files land in
     ...\Content\Paks\Mods\ — which is where pak mods go.
  3. Launch. No UE4SS / framework dependency — this is a plain pak mod.

INSTALL — Mod Organizer 2
  Install the zip as a mod (the archive is already laid out correctly, so there's no need to
  set a data directory by hand), enable it, and DISABLE any other All Weapons Unlockable mod.

UNINSTALL
  Delete the three AllWeaponsUnlockableTrees_P files (or disable the mod in MO2). Skill points
  already spent on the new nodes are not refunded by the game — that's between you and your save.

NOTES
  - Built and statically verified against build 24097213 (0.9.3.9.2): the shipped pak was
    decoded in a full game mount and checked for dangling/null skill references and for
    unintended weapon-table drift. NOT yet tested in-game.
  - A future patch that changes the weapon table or the skill trees warrants a rebuild.
  - Concept and the original mod by LassyMorphee (Nexus #110); this variant is community work
    and shares none of the original mod's files.

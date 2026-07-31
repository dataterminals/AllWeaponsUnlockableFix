# All Weapons Unlockable — Fix (+ Trees variant)

A compatibility review/repair of the community mod **All Weapons Unlockable** for
*The Forever Winter* (Nexus mod [#110](https://www.nexusmods.com/theforeverwinter/mods/110)),
targeting the current game build.

> **Status:** built & statically verified. **Two** fixes vs the original: (1) weapon-table rebase,
> (2) removed ScavGirl's accidental carry-perk grafts (surfaced by an in-game test — see
> [`WORKLOG.md`](WORKLOG.md) Session 2). Pending a fresh in-game test of the corrected pak.
> Target build **24097213 (0.9.3.9.2)**.
> Get [`dist/AllWeaponsUnlockableFix/`](dist/AllWeaponsUnlockableFix). See [`WORKLOG.md`](WORKLOG.md),
> [`docs/diagnosis.md`](docs/diagnosis.md), and [`docs/fix-notes.md`](docs/fix-notes.md).
>
> Note: static analysis found the **original mod already works** on the current build (no crash;
> skill grafts resolve). This rebuild is a correctness/future-proofing pass — it stops the mod's
> whole-table `WeaponsDetailsData` override from reverting the live weapon table to April.

## Two builds

| Build | What it does | Get it |
|---|---|---|
| **Fix** | Faithful repair of the original #110 mod — weapons become available across characters. | [`dist/AllWeaponsUnlockableFix/`](dist/AllWeaponsUnlockableFix) |
| **Trees** | Redesign: the same access, but **earned in the skill tree**. Each character gets a purchasable `<CLASS> training` node (2,000 XP) for every class they're locked out of, with the game's own Expert v1–v4 accuracy chain hanging beneath it. | [`dist/AllWeaponsUnlockableTrees/`](dist/AllWeaponsUnlockableTrees) |

Install **one**, not both — they override the same assets. Trees is built from scratch off the
current game files, ships only the 6 assets it changes, and carries none of the original mod's
baggage. See [`docs/trees-notes.md`](docs/trees-notes.md).

## What the mod does

"All Weapons Unlockable" is a **pure pak mod** (no UE4SS / TFWWorkbench dependency) — the IoStore
triple `AllSkills_P.pak/.ucas/.utoc` (this fix ships the same triple renamed
`AllWeaponsUnlockableFix_P.*`). It overrides **8 base assets** to make every weapon reachable
on every character, two ways:

- **Skill-tree roots** (7 assets, one per character): grafts weapon-**ALLOWUSE** skill nodes into
  each character's Early-Access skill tree, so the weapons can be unlocked.
- **`WeaponsDetailsData`** (the master weapon table): widens each weapon's `AllowTags` so more
  characters may equip it (adds BagMan to pistols, BagMan+OldMan to SMGs).

## The problem (diagnosis summary)

The mod ships from **April 2026**. On the current build the **skill-tree side is fine** (all grafted
skills still resolve; every override binds by FPackageId; nothing fails to deserialize). The issue is
its **`WeaponsDetailsData` override**, which is a **whole-table override frozen at April**: it replaces
the live 56-row table with a stale 53-row copy, **deleting the 3 rows the current build added**
(`RFL01_Blue/_Green/_Red` — which happen to be orphan dev-test rows today, so the practical damage is
currently small). This whole-table revert is a latent footgun that will silently drop any future rows
the devs add. See [`docs/diagnosis.md`](docs/diagnosis.md).

## Layout

| Path | Contents |
|------|----------|
| `upstream/` | Pristine extracted original mod. Reference only; cooked binaries are gitignored. |
| `docs/` | Diagnosis notes, datamine comparisons. |
| `tools/` | `retoc` + repair/build scripts (gitignored binaries). |
| `work/` | Decode/staging scratch + analysis scripts (gitignored). |
| `dist/` | **Built fixed mod** (tracked once built). |
| `WORKLOG.md` | Running log. |

## Rebuilding (dev setup)

Needs, all gitignored and re-fetched separately: `retoc` (`tools/retoc/retoc.exe`), the original mod
paks under `upstream/`, the `forever-winter-datamine` toolchain (+ `ForeverWinter-5.4.2.usmap`), the
game installed, Python 3, and the .NET 10 SDK.

## Credit and licence

Original mod **All Weapons Unlockable** by **LassyMorphee**
([Nexus #110](https://www.nexusmods.com/theforeverwinter/mods/110)). This repository is a
community **compatibility review/fix**.

The two builds are **not** in the same position: the regular **Fix** ships six skill-tree roots
converted out of LassyMorphee's pak, and their page grants **no permissions** (verified
2026-07-31) — so that build is **not cleared for public redistribution as currently built**;
**Trees** is built from current vanilla and inherits no content from #110, only the concept.

Full provenance — reporters, testers, tooling, and the ways forward on the permission question —
is in [`CREDITS.md`](CREDITS.md). Read it before any public upload.

Code and documentation here are MIT ([`LICENSE`](LICENSE)); that grant covers the tooling only, not
the game assets, the original author's content, or the built paks.

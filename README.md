# All Weapons Unlockable — Fix (+ Trees variant)

A compatibility review/repair of the community mod **All Weapons Unlockable** for
*The Forever Winter* (Nexus mod [#110](https://www.nexusmods.com/theforeverwinter/mods/110)),
targeting the current game build.

> **Status:** rebuilt **clean-room from current vanilla** for build **24479102** (2026-07-31) —
> zero bytes from the original pak, A/B-verified functionally identical to the prior build.
> Verified: container, 0 dangling references, every root's graft set matches the vendored design
> manifest; re-verified clear on the **24501089** hotfix. Deployed to local MO2 and
> **released on Nexus the night of 2026-07-31** — regular **1.2.1**, Trees **1.1.1**.
> Still owed: an in-game pass on 24501089.
> Get [`dist/AllWeaponsUnlockableFix/`](dist/AllWeaponsUnlockableFix). See [`WORKLOG.md`](WORKLOG.md),
> [`docs/diagnosis.md`](docs/diagnosis.md), and [`docs/fix-notes.md`](docs/fix-notes.md).

## Two builds

| Build | What it does | Get it |
|---|---|---|
| **Fix** | Faithful repair of the original #110 mod — weapons become available across characters. | [`dist/AllWeaponsUnlockableFix/`](dist/AllWeaponsUnlockableFix) |
| **Trees** | Redesign: the same access, but **earned in the skill tree**. Each character gets a purchasable `<CLASS> training` node (2,000 XP) for every class they're locked out of, with the game's own Expert v1–v4 accuracy chain hanging beneath it. | [`dist/AllWeaponsUnlockableTrees/`](dist/AllWeaponsUnlockableTrees) |

Install **one**, not both — they override the same assets. Trees is built from scratch off the
current game files, ships only the 6 assets it changes, and carries none of the original mod's
baggage. See [`docs/trees-notes.md`](docs/trees-notes.md).

## What the mod does

"All Weapons Unlockable" is a **pure pak mod** (no UE4SS / TFWWorkbench dependency) — the
original ships the IoStore triple `AllSkills_P.pak/.ucas/.utoc`; this fix ships its own triple
`AllWeaponsUnlockableFix_P.*`, rebuilt from current vanilla with **5 overrides** (the weapon
table + the 4 roots that actually change; BagMan/Gunhead are untouched by the design and so not
shipped). Two mechanisms:

- **Skill-tree roots**: grafts weapon-**ALLOWUSE** skill nodes into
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

Needs, all gitignored and re-fetched separately: `retoc` (`tools/retoc/retoc.exe`), the
`forever-winter-datamine` toolchain (+ `ForeverWinter-5.4.2.usmap`), the game installed, Python 3,
and the .NET 10 SDK. The original mod under `upstream/` is **not** a build input for either
variant anymore — reference only.

## Credit and licence

Original mod **All Weapons Unlockable** by **LassyMorphee**
([Nexus #110](https://www.nexusmods.com/theforeverwinter/mods/110)). This repository is a
community **compatibility review/fix**.

LassyMorphee's page grants **no permissions** (verified 2026-07-31), so as of the same day
**both builds are clean-room**: the regular **Fix** was rebuilt from current vanilla via this
repo's own graft tooling (A/B-verified functionally identical, zero bytes from the original pak,
5 assets instead of 8) and **Trees** always was. What both take from #110 is the design, credited.

Full provenance — reporters, testers, tooling, and the ways forward on the permission question —
is in [`CREDITS.md`](CREDITS.md). Read it before any public upload.

Code and documentation here are MIT ([`LICENSE`](LICENSE)); that grant covers the tooling only, not
the game assets, the original author's content, or the built paks.

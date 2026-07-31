# Trees variant — design notes

`AllWeaponsUnlockableTrees_P` is a **redesign** of All Weapons Unlockable, not a repair of it.
Same end state (every character can reach every weapon class), but the class is **earned in the
skill tree** instead of granted. Built from the current vanilla assets — it inherits nothing from
the #110 mod.

Target build **24097213 (0.9.3.9.2)**. Build with `tools/build_trees.sh`.

## How weapon access actually works

Two independent gates, both on the weapon's row in `WeaponsDetailsData`:

| Gate | Field | Satisfied by |
|---|---|---|
| skill | `RequiredGameplayTags` = `PlayerSkill.Global.<CLASS>.AllowUse` | owning a skill that grants that tag |
| eligibility | `AllowTags` contains `Pawn.Player.<Char>` | the weapon table listing that character |

Per class, from the live 56-row table:

| Class | Requires a tag? | Normally allowed |
|---|---|---|
| PST | `PST.AllowUse` | everyone except BagMan |
| RFL | `RFL.AllowUse` | everyone |
| SHG | — | everyone |
| SMG | `SMG.AllowUse` | everyone except BagMan, OldMan |
| GRL | `GRL.AllowUse` (GRL01/02 only; GRL00 ungated) | GRL00 everyone, GRL01/02 Gunhead |
| HRF | `HRF.AllowUse` | Gunhead, BagMan, OldMan |
| LMG | `LMG.AllowUse` | Gunhead, BagMan |
| HMG | `HMG.AllowUse` | Gunhead, BagMan |

## The unlock is the *training* node, not Expert v1

This was the key correction to the original design sketch. `SD_Skill_Global_<CLASS>_Expert_v1`
grants `PlayerSkill.Global.<CLASS>Expert.v1` and a **+5% accuracy** effect — it does **not** unlock
anything. The unlock lives on a separate head node the game already ships:

```
SD_Skill_<Char>_<CLASS>_ALLOWUSE     "HRF training" / "Allow use of HRF (heavy rifles)"
  SkillTag    = PlayerSkill.Global.<CLASS>.AllowUse      <- the unlock
  SkillEffects= GE_Skill_Global_<CLASS>_ALLOWUSE
  ChildSkills = [ SD_Skill_<Char>_<CLASS>_Expert_v1 ]    <- the accuracy chain hangs beneath
```

So grafting the **head** node drags the whole Expert chain in as descendants. The devs keep the
branch's total cost constant either way — five price points, 2000 / 6500 / 14000 / 22500 / 34500.
A branch with a training head spends the first on the unlock and stops at Expert v4; a branch
without one runs v1→v5. SMG and HMG training are instead priced from 14000 (a deliberate late
unlock, with a 2-tier chain).

**The character prefix in these names is cosmetic** — every one of them applies the *Global* GE and
grants the *Global* tag, so `SD_Skill_MaskMan_HRF_ALLOWUSE` works identically in anyone's tree.
Vanilla already shares nodes across trees (`SD_Skill_Global_SMG_Expert_v1` appears in Gunhead's,
ScavGirl's and Shaman's roots), so reuse is the base game's own pattern, not a new risk.

## Why no new assets were needed

`GE_Skill_Global_<CLASS>_ALLOWUSE` exists for exactly **GRL, HMG, HRF, LMG, SMG** — precisely the
five classes that are ever locked. PST/RFL have no ALLOWUSE effect anywhere in the game and are
allowed to (nearly) everyone, and SHG/GRL00 require no tag at all: those are baseline grants, so
they need only the `AllowTags` widening. That makes the whole design reachable by grafting existing
nodes — no `FWSkillDefinition` or `GameplayEffect` authoring.

The one gap: **BagMan + pistols**. There is no PST ALLOWUSE asset to graft, so his access rests on
the `AllowTags` widening alone (exactly what the original #110 mod did). Every other character uses
pistols with no PST node in their tree, so `PST.AllowUse` is evidently a universal default.

## What ships

Six assets — only what actually changes:

| Asset | Change |
|---|---|
| `SD_Skill_EarlyAccess_BagMan_Root` | +SMG training |
| `SD_Skill_EarlyAccess_MaskMan_Root` | +HMG training |
| `SD_Skill_EarlyAccess_OldMan_Root` | +GRL, SMG, LMG, HMG training |
| `SD_Skill_EarlyAccess_ScavGirl_ROOT` | +GRL, HRF, LMG, HMG training |
| `SD_Skill_EarlyAccess_Shaman_Root` | +GRL, HRF, LMG, HMG training |
| `WeaponsDetailsData` | 31 rows widened so all six characters are eligible |

Gunhead's root is **not** shipped — he already has all 8 Expert lines, and shipping an unmodified
override is the future-patch footgun the `AllWeaponsUnlockableFix` rebuild existed to remove.

## Tooling: `skillpatch add`

`skillpatch` gained an `add` mode. Adding a child is harder than removing one: a skill the root
never referenced has no **import-table** entry, so `add` synthesizes the usual UE pair (a `Package`
import holding the `/Game/...` path, plus an `FWSkillDefinition` import parented to it) and lays
them out the way the cooker does — object imports first, their package outers after.

### The trap: a bad import is nearly invisible

If a graft's package path is wrong by even one character, you do **not** get an error. You get a
structurally valid asset, `retoc to-zen` silently emits `/Engine/UnknownPackage.UnknownExport`, and
**`retoc verify` still reports "verified"**. The only symptom is a `null` entry in `ChildSkills`,
visible solely by decoding the finished pak.

Two ways that happened here, both worth guarding against:

1. **Git Bash argv conversion** — MSYS rewrites a bare `/Game/...` argument into
   `C:/Program Files/Git/Game/...` before a native exe sees it.
2. **A CRLF plan file** — Python's `print()` on Windows emits `\r\n`; the shell's `read` strips only
   the `\n`, so a stray `\r` rides along on the **last field of every line**, corrupting the final
   graft's path. This one is especially nasty: it breaks exactly one graft per asset, which reads
   like an off-by-one deep in the toolchain rather than a quoting bug.

Mitigations now in place: `build_trees.sh` exports `MSYS2_ARG_CONV_EXCL='*'`, `trees_plan.py`
forces LF output, `skillpatch add` rejects any spec that isn't `<Name>=</Game/...>` with no
whitespace, and the build's final step decodes the shipped pak and asserts on its contents
(`tools/verify_trees.py`) rather than trusting `retoc verify`.

## Verification

`tools/build_trees.sh` ends by decoding the shipped pak in a full game mount and checking:

- each root gained **exactly** the intended training nodes and dropped none of its native skills
- **0 null** children and **0 dangling** references across all roots
- the weapon table is **53 rows**, `RFL01_Blue/Green/Red` **absent**, **0** non-`AllowTags` field
  changes, exactly **31** rows widened, and every row equippable by all six characters

  > Was 56 rows with those three intact, up to build `24097213`. Build **`24479102`** deleted
  > `RFL01_Blue/Green/Red` — orphan dev-test rows — along with the
  > `DA_WPN_RFL01_v2_VariantA/B/C` assets they pointed at. The verifier now asserts they are
  > **absent**, so a future base that re-adds them is caught rather than silently shipped.
  > The widened count is unchanged at 31: those three already carried all six pawn tags in
  > vanilla, so they were never part of the widened set.

Still outstanding: **an in-game test.** Static analysis can't observe the skill UI or the unlock
logic — the same blind spot that let the original mod's ScavGirl carry-perk bug through.

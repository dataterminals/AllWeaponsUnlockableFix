#!/usr/bin/env bash
# Build AllWeaponsUnlockableTrees_P — the "skill tree" variant of All Weapons Unlockable.
#
# WHAT IT DOES: instead of handing weapons over, it puts each character's normally-locked
# weapon classes INTO their skill tree as the game's own two-part branch —
#
#     <CLASS> training   (2000 XP)  grants PlayerSkill.Global.<CLASS>.AllowUse  <- the unlock
#       -> <CLASS> expert v1..v4    (+5% accuracy per tier)                     <- the upgrade path
#
# so the class is earned with XP rather than granted. Both runtime gates are satisfied:
#   1. RequiredGameplayTags on the weapon row  <- the grafted training node grants it
#   2. AllowTags on the weapon row             <- widened to every character (trees_allowtags.json)
#
# Built entirely from the CURRENT vanilla assets — it inherits nothing from the original #110 mod,
# so there is no stale-table revert and none of that author's stray carry grafts. It ships ONLY the
# 6 assets it actually changes (5 roots + the table); Gunhead's root is untouched because he already
# has all 8 Expert lines, and shipping an unmodified override is exactly the future-patch footgun
# the AllWeaponsUnlockableFix rebuild existed to remove.
#
# Requires: retoc (tools/retoc/retoc.exe), the game installed, .NET SDK (tools/{skill,table}patch),
#   the forever-winter-datamine usmap, python3. Re-run after any patch that touches the weapon
#   table or the skill trees.
set -euo pipefail

# Git Bash rewrites bare "/Game/..." argv into "C:/Program Files/Git/Game/..." before handing it to
# a native exe. skillpatch would then bake a bogus import path, retoc would still say "verified",
# and the graft would only surface as a null ChildSkills entry when the pak is decoded. (skillpatch
# also rejects mangled specs itself — belt and braces, because this failure is near-invisible.)
export MSYS2_ARG_CONV_EXCL='*'
export MSYS_NO_PATHCONV=1

REPO="H:/Github Repositories/AllWeaponsUnlockableFix"
GAME_PAKS="H:/SteamLibrary/steamapps/common/The Forever Winter/Windows/ForeverWinter/Content/Paks"
AES="0x84B2244BE0AF90C22976D739FA0665569219F4CEA119CEA37C81F2D9ABEE4795"
RETOC="$REPO/tools/retoc/retoc.exe"
USMAP="H:/Github Repositories/forever-winter-datamine/datamine/mappings/ForeverWinter-5.4.2.usmap"
GRAFTS="$REPO/tools/trees_grafts.json"
ALLOWTAGS="$REPO/tools/trees_allowtags.json"

LEGBASE="$REPO/work/trees-legacy-base"    # pristine vanilla assets (to-legacy)
BUILD="$REPO/work/trees-build"            # patched tree we hand to to-zen
OUT="$REPO/dist/AllWeaponsUnlockableTrees"

TABLE="ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData"

echo "[1/9] to-legacy the CURRENT vanilla roots + weapon table"
rm -rf "$LEGBASE"; mkdir -p "$LEGBASE"
for k in EarlyAccess_BagMan_Root EarlyAccess_MaskMan_Root EarlyAccess_OldMan_Root \
         EarlyAccess_ScavGirl_ROOT EarlyAccess_Shaman_Root WeaponsDetailsData; do
  "$RETOC" -a "$AES" to-legacy --version UE5_4 -f "$k" "$GAME_PAKS" "$LEGBASE" >/dev/null 2>&1
done

echo "[2/9] build the patch tools"
dotnet build -c Release -v q --nologo "$REPO/tools/skillpatch/skillpatch.csproj" >/dev/null
dotnet build -c Release -v q --nologo "$REPO/tools/tablepatch/tablepatch.csproj" >/dev/null

echo "[3/9] graft the <CLASS> training nodes into each root (skillpatch add)"
rm -rf "$BUILD"; mkdir -p "$BUILD"
cp -r "$LEGBASE/ForeverWinter" "$BUILD/"
cp "$LEGBASE/scriptobjects.bin" "$BUILD/"
# resolve the manifest into one "<rootAsset><TAB><Name>=<Path> ..." line per root
PLAN="$REPO/work/.graftplan"
python "$REPO/tools/trees_plan.py" "$GRAFTS" "$BUILD" > "$PLAN"
while IFS=$'\t' read -r asset specs; do
  echo "  -> $(basename "$asset")"
  # write to a sibling .patched.uasset so UAssetAPI derives .patched.uexp cleanly, then swap both in
  tmp="${asset%.uasset}.patched"
  dotnet run -c Release --no-build --project "$REPO/tools/skillpatch/skillpatch.csproj" -- \
    add "$asset" "$USMAP" "$tmp.uasset" $specs | sed 's/^/     /'
  mv -f "$tmp.uasset" "$asset"; mv -f "$tmp.uexp" "${asset%.uasset}.uexp"
done < "$PLAN"
rm -f "$PLAN"

# Row count is deliberately not hardcoded here — build 24479102 took the table 56 -> 53 by
# deleting the RFL01_Blue/Green/Red dev-test rows. tablepatch reports what it actually saw,
# and verify_trees.py asserts the exact expected count.
echo "[4/9] widen AllowTags on the current vanilla table (tablepatch)"
dotnet run -c Release --no-build --project "$REPO/tools/tablepatch/tablepatch.csproj" -- patch \
  "$LEGBASE/$TABLE.uasset" "$USMAP" "$ALLOWTAGS" "$BUILD/$TABLE.uasset" | tail -1

echo "[5/9] to-zen -> pak + container verify"
# NOTE: $OUT is wiped on every build, so the readme lives in tools/ and is copied in — don't
# hand-edit dist/AllWeaponsUnlockableTrees/readme.txt, it won't survive the next run.
rm -rf "$OUT"; mkdir -p "$OUT"
cp "$REPO/tools/trees_readme.txt" "$OUT/readme.txt"
"$RETOC" to-zen --version UE5_4 "$BUILD" "$OUT/AllWeaponsUnlockableTrees_P.utoc" >/dev/null 2>&1
"$RETOC" verify "$OUT/AllWeaponsUnlockableTrees_P.utoc"

# `retoc verify` only checks the CONTAINER. A graft whose import path got mangled still produces a
# structurally valid, "verified" pak — the reference just decodes as a null ChildSkills entry. So
# decode the shipped pak in a full game mount and assert on the actual contents.
echo "[6/9] decode the shipped pak in a full mount + verify contents"
DECODER="H:/Github Repositories/forever-winter-datamine/datamine/decoder/bin/Release/net10.0/fwextract.exe"
VSTAGE="$REPO/work/trees-verify-stage"; VOUT="$REPO/work/trees-verify"
rm -rf "$VSTAGE" "$VOUT"; mkdir -p "$VSTAGE" "$VOUT"
for f in "$GAME_PAKS"/*; do [ -f "$f" ] && ln "$f" "$VSTAGE/$(basename "$f")"; done
for e in pak ucas utoc; do cp "$OUT/AllWeaponsUnlockableTrees_P.$e" "$VSTAGE/zzz_Trees_P.$e"; done
FW_OUT="$VOUT" FW_PAKS="$VSTAGE" FW_USMAP="$USMAP" \
  "$DECODER" dumptree "SD_Skill_EarlyAccess_,WeaponsDetailsData" shipped 2>&1 | tail -1
python "$REPO/tools/verify_trees.py" "$VOUT/dumptree/shipped"

# Dangling soft-object references. This is the class of break that shipped in 24479102: the pak
# pinned DataAsset -> DA_WPN_<code>_v2 on every row, the devs renamed them all to
# DA_WPN_PLAYER_<code>, and nothing here noticed — retoc verify only checks the container and
# verify_trees.py only asserted rows/tags/children. A user found it. Now the build finds it.
# The filelist is regenerated from the LIVE BASE on every run, so this can never pass against a
# stale expectation (the exact way the old base dumps silently went out of date).
echo "[7/9] verify every soft-object reference resolves in the live build"
BASELIST="$REPO/work/decode-out/base-list"; mkdir -p "$BASELIST"
FW_OUT="$BASELIST" FW_PAKS="$GAME_PAKS" FW_USMAP="$USMAP" "$DECODER" list >/dev/null 2>&1
python "$REPO/tools/verify_softrefs.py" "$VOUT/dumptree/shipped" "$BASELIST/filelist.txt"

# Shareable zip. The paks go under Mods/ inside the archive so it drops straight into
# Content\Paks\ manually AND installs in Mod Organizer 2 without setting a data directory by hand.
echo "[8/9] package shareable zip"
ZIPSTAGE="$REPO/work/trees-zip"
rm -rf "$ZIPSTAGE"; mkdir -p "$ZIPSTAGE/Mods"
cp "$OUT"/AllWeaponsUnlockableTrees_P.{pak,ucas,utoc} "$ZIPSTAGE/Mods/"
cp "$OUT/readme.txt" "$ZIPSTAGE/"
rm -f "$REPO/dist/AllWeaponsUnlockableTrees.zip"
powershell -NoProfile -Command \
  "Compress-Archive -Path '$(cygpath -w "$ZIPSTAGE")\*' -DestinationPath '$(cygpath -w "$REPO")\dist\AllWeaponsUnlockableTrees.zip' -Force"
echo "zip  -> $REPO/dist/AllWeaponsUnlockableTrees.zip"

# THIS VARIANT IS WHY verify_artifacts.py EXISTS. Trees 1.1.1 went to Nexus on 2026-07-31 with the
# readme copied in at step 5 — except the last run of this script had been on 07-20, and the source
# had been rewritten twice since (3808a4d renamed the other variant's pak, 591a233 added
# LassyMorphee's name). The shipped readme told users to delete a file that no longer exists.
# The stamp below records what this run consumed, so that question is answerable next time from a
# checkout alone, with no game and no toolchain.
echo "[9/9] stamp build inputs + verify dist/ agrees with tools/"
python "$REPO/tools/verify_artifacts.py" --stamp Trees
python "$REPO/tools/verify_artifacts.py" --only Trees

echo "DONE -> $OUT"

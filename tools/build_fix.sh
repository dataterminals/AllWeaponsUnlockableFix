#!/usr/bin/env bash
# Build AllWeaponsUnlockableFix_P — a clean-room rebuild of "All Weapons Unlockable"
# (Nexus #110, by LassyMorphee), FROM CURRENT VANILLA ASSETS ONLY.
#
# PROVENANCE (2026-07-31): LassyMorphee's page grants no permissions, so their pak's contents
# cannot be redistributed. This build therefore ships ZERO bytes from the original mod — the same
# method build_trees.sh has always used. upstream/ is no longer an input to anything; it stays as
# reference material only. What is reproduced is the mod's DESIGN (credited), re-implemented:
#   - 4 skill roots pulled from the CURRENT game and re-grafted with our own skillpatch add,
#     per tools/fix_expected_grafts.json (Session 2's verified graft set — which also means the
#     upstream ScavGirl carry-graft slip cannot recur: we never touch upstream's roots at all).
#   - BagMan/Gunhead roots are NOT shipped (upstream shipped them unmodified — an unmodified
#     override is the future-patch footgun Session 1 removed from Trees).
#   - WeaponsDetailsData = CURRENT base table + AllowTags widening derived BY RULE
#     (tools/gen_allowtags.py: every PST/SMG row equippable by all six) — not from the mod decode.
#     Re-pulling the current base each build keeps rows AND DataAsset pointers correct (24479102
#     took the base 56 -> 53 and renamed every DA_WPN_*).
#
# Verification: retoc verify (container) + verify_softrefs.py (every reference resolves against a
# filelist regenerated from the live game) + verify_grafts.py (every root's ChildSkills == current
# base + exactly the manifest — catches stray grafts, lost grafts, and reverted native children)
# + verify_artifacts.py (dist/ agrees with tools/ — the readme and zip, which none of the above
# look at; run it with no arguments before any upload, it needs neither game nor toolchain).
#
# Requires: retoc (tools/retoc/retoc.exe), the game installed, .NET SDK (skillpatch/tablepatch),
#   the forever-winter-datamine usmap + decoder, python3. upstream/ NOT required.
# Re-run after any future patch (re-bases roots and table onto the new build).
set -euo pipefail
# /Game/... graft specs must reach skillpatch verbatim — Git Bash rewrites bare /Game paths into
# C:/Program Files/Git/Game/... and the result is a near-invisible bad import (see build_trees.sh).
export MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*'

REPO="H:/Github Repositories/AllWeaponsUnlockableFix"
GAME_PAKS="H:/SteamLibrary/steamapps/common/The Forever Winter/Windows/ForeverWinter/Content/Paks"
AES="0x84B2244BE0AF90C22976D739FA0665569219F4CEA119CEA37C81F2D9ABEE4795"
RETOC="$REPO/tools/retoc/retoc.exe"
USMAP="H:/Github Repositories/forever-winter-datamine/datamine/mappings/ForeverWinter-5.4.2.usmap"
DECODER="${DECODER:-H:/Github Repositories/forever-winter-datamine/datamine/decoder/bin/Release/net10.0/fwextract.exe}"

LEGSK="$REPO/work/legacy-skills"; LEGBASE="$REPO/work/legacy-base"
LEGFIX="$REPO/work/legacy-fixed"; BUILD="$REPO/work/build-legacy"; OUT="$REPO/dist/AllWeaponsUnlockableFix"
TREES="$REPO/work/legacy-skills/ForeverWinter/Content/FW/Player/Skills/EarlyAccessTrees"

# Only the 4 roots the design modifies (BagMan/Gunhead deliberately absent — see header).
SKILLS="EarlyAccess_MaskMan_Root EarlyAccess_OldMan_Root EarlyAccess_ScavGirl_ROOT EarlyAccess_Shaman_Root"

# Graft targets, live-build casing (dir Bagman vs asset BagMan is the 24479102 case rename).
HRF="/Game/FW/Player/Skills/ActiveCharacters/MaskMan/SkillData/Weapon_HRF_Expert/SD_Skill_MaskMan_HRF_ALLOWUSE"
GRL="/Game/FW/Player/Skills/ActiveCharacters/MaskMan/SkillData/Weapon_GRL_Expert/SD_Skill_MaskMan_GRL_ALLOWUSE"
LMG="/Game/FW/Player/Skills/ActiveCharacters/MaskMan/SkillData/Weapon_LMG_Expert/SD_Skill_MaskMan_LMG_ALLOWUSE"
HMG="/Game/FW/Player/Skills/ActiveCharacters/Bagman/SkillData/BagMan_Weapon_HMG/SD_Skill_BagMan_HMG_ALLOWUSE"

graft() {  # graft <root-uasset-path-sans-ext> <Name=/Game/...> ...
  local root="$1"; shift
  dotnet run -c Release --no-build --project "$REPO/tools/skillpatch/skillpatch.csproj" -- add \
    "$root.uasset" "$USMAP" "$root.grafted.uasset" "$@"
  mv -f "$root.grafted.uasset" "$root.uasset"
  mv -f "$root.grafted.uexp"   "$root.uexp"
}

echo "[1/9] to-legacy the 4 modified roots from CURRENT VANILLA (no mod staged anywhere)"
rm -rf "$LEGSK"; mkdir -p "$LEGSK"
for k in $SKILLS; do "$RETOC" -a "$AES" to-legacy --version UE5_4 -f "$k" "$GAME_PAKS" "$LEGSK" >/dev/null 2>&1; done

echo "[2/9] graft the weapon-ALLOWUSE nodes (skillpatch add, per fix_expected_grafts.json)"
dotnet build -c Release -v q --nologo "$REPO/tools/skillpatch/skillpatch.csproj" >/dev/null
graft "$TREES/ScavGirl/SD_Skill_EarlyAccess_ScavGirl_ROOT" \
  "SD_Skill_MaskMan_HRF_ALLOWUSE=$HRF" "SD_Skill_MaskMan_GRL_ALLOWUSE=$GRL" \
  "SD_Skill_MaskMan_LMG_ALLOWUSE=$LMG" "SD_Skill_BagMan_HMG_ALLOWUSE=$HMG"
graft "$TREES/Shaman/SD_Skill_EarlyAccess_Shaman_Root" \
  "SD_Skill_MaskMan_HRF_ALLOWUSE=$HRF" "SD_Skill_MaskMan_GRL_ALLOWUSE=$GRL" \
  "SD_Skill_MaskMan_LMG_ALLOWUSE=$LMG" "SD_Skill_BagMan_HMG_ALLOWUSE=$HMG"
graft "$TREES/Oldman/SD_Skill_EarlyAccess_OldMan_Root" \
  "SD_Skill_MaskMan_GRL_ALLOWUSE=$GRL" "SD_Skill_MaskMan_LMG_ALLOWUSE=$LMG" \
  "SD_Skill_BagMan_HMG_ALLOWUSE=$HMG"
graft "$TREES/MaskMan/SD_Skill_EarlyAccess_MaskMan_Root" \
  "SD_Skill_BagMan_HMG_ALLOWUSE=$HMG"

echo "[3/9] to-legacy the CURRENT base WeaponsDetailsData"
rm -rf "$LEGBASE"; mkdir -p "$LEGBASE"
"$RETOC" -a "$AES" to-legacy --version UE5_4 -f "WeaponsDetailsData" "$GAME_PAKS" "$LEGBASE" >/dev/null 2>&1

echo "[4/9] derive AllowTags widening BY RULE from the live table, then apply (tablepatch)"
BASETBL="$REPO/work/base-table"; rm -rf "$BASETBL"; mkdir -p "$BASETBL"
FW_OUT="$BASETBL" FW_PAKS="$GAME_PAKS" FW_USMAP="$USMAP" \
  "$DECODER" dumptree "WeaponsDetailsData" base >/dev/null 2>&1
GENTAGS="$REPO/work/gen_allowtags.json"
python "$REPO/tools/gen_allowtags.py" "$BASETBL/dumptree/base" "$GENTAGS"
rm -rf "$LEGFIX"; mkdir -p "$LEGFIX/ForeverWinter/Content/Blueprints/Data"
dotnet build -c Release -v q --nologo "$REPO/tools/tablepatch/tablepatch.csproj" >/dev/null 2>&1
dotnet run -c Release --no-build --project "$REPO/tools/tablepatch/tablepatch.csproj" -- patch \
  "$LEGBASE/ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData.uasset" \
  "$USMAP" "$GENTAGS" \
  "$LEGFIX/ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData.uasset"

echo "[5/9] assemble legacy tree (4 grafted roots + fixed table + scriptobjects.bin)"
rm -rf "$BUILD"; mkdir -p "$BUILD/ForeverWinter/Content/Blueprints/Data"
cp -r "$LEGSK/ForeverWinter" "$BUILD/"
cp "$LEGFIX/ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData".{uasset,uexp} "$BUILD/ForeverWinter/Content/Blueprints/Data/"
cp "$LEGSK/scriptobjects.bin" "$BUILD/"
N=$(find "$BUILD" -name '*.uasset' | wc -l)
[ "$N" -eq 5 ] || { echo "expected exactly 5 shipped assets (4 roots + table), got $N"; exit 1; }

echo "[6/9] to-zen -> pak + container verify"
mkdir -p "$OUT"
"$RETOC" to-zen --version UE5_4 "$BUILD" "$OUT/AllWeaponsUnlockableFix_P.utoc" >/dev/null 2>&1
"$RETOC" verify "$OUT/AllWeaponsUnlockableFix_P.utoc"

# `retoc verify` checks the CONTAINER only — it verified the 24479102 break AND the 07-31 carry
# regression. Decode the shipped pak in a full game mount and assert (a) every soft reference
# resolves against a filelist regenerated from the LIVE game, (b) every root's ChildSkills equals
# current base + exactly the vendored manifest. Both expectations regenerate per run.
echo "[7/9] decode in a full mount + verify soft-object references + graft sets"
VSTAGE="$REPO/work/fix-verify-stage"; VOUT="$REPO/work/fix-verify"
rm -rf "$VSTAGE" "$VOUT"; mkdir -p "$VSTAGE" "$VOUT"
for f in "$GAME_PAKS"/*; do [ -f "$f" ] && ln "$f" "$VSTAGE/$(basename "$f")"; done
for e in pak ucas utoc; do cp "$OUT/AllWeaponsUnlockableFix_P.$e" "$VSTAGE/zzz_Fix_P.$e"; done
FW_OUT="$VOUT" FW_PAKS="$VSTAGE" FW_USMAP="$USMAP" \
  "$DECODER" dumptree "SD_Skill_EarlyAccess_,WeaponsDetailsData" shipped 2>&1 | tail -1
BASELIST="$REPO/work/decode-out/base-list"; mkdir -p "$BASELIST"
FW_OUT="$BASELIST" FW_PAKS="$GAME_PAKS" FW_USMAP="$USMAP" "$DECODER" list >/dev/null 2>&1
python "$REPO/tools/verify_softrefs.py" "$VOUT/dumptree/shipped" "$BASELIST/filelist.txt"
BASEROOTS="$REPO/work/base-roots"
rm -rf "$BASEROOTS"; mkdir -p "$BASEROOTS"
FW_OUT="$BASEROOTS" FW_PAKS="$GAME_PAKS" FW_USMAP="$USMAP" \
  "$DECODER" dumptree "SD_Skill_EarlyAccess_" base >/dev/null 2>&1
python "$REPO/tools/verify_grafts.py" "$VOUT/dumptree/shipped" "$BASEROOTS/dumptree/base" \
  "$REPO/tools/fix_expected_grafts.json"

# The zip regenerates every run so it cannot drift from the loose files (it did once — the one
# artifact users download sat stale from 07-19 while the pak was rebuilt under it).
echo "[8/9] package shareable zip"
ZIPSTAGE="$REPO/work/fix-zip"
rm -rf "$ZIPSTAGE"; mkdir -p "$ZIPSTAGE/Mods"
cp "$OUT"/AllWeaponsUnlockableFix_P.{pak,ucas,utoc} "$ZIPSTAGE/Mods/"
cp "$REPO/tools/fix_readme.txt" "$ZIPSTAGE/readme.txt"
cp "$REPO/tools/fix_readme.txt" "$OUT/readme.txt"
rm -f "$REPO/dist/AllWeaponsUnlockableFix.zip"
powershell -NoProfile -Command \
  "Compress-Archive -Path '$(cygpath -w "$ZIPSTAGE")\*' -DestinationPath '$(cygpath -w "$REPO")\dist\AllWeaponsUnlockableFix.zip' -Force"
echo "zip  -> $REPO/dist/AllWeaponsUnlockableFix.zip"

# Record what this build consumed, then assert the artifacts agree with tools/. The stamp is the
# part that matters later: it lets verify_artifacts.py tell, on any machine and without the
# toolchain, whether dist/ was built from the sources currently in the repo. Trees 1.1.1 shipped a
# readme from eleven days before its own build because nothing could answer that question.
# Note this step CANNOT catch a stale build — running the build is what refreshes everything. It
# catches a partial one. The run that catches staleness is `python tools/verify_artifacts.py`
# with no arguments, before an upload.
echo "[9/9] stamp build inputs + verify dist/ agrees with tools/"
python "$REPO/tools/verify_artifacts.py" --stamp Regular
python "$REPO/tools/verify_artifacts.py" --only Regular

echo "DONE -> $OUT"

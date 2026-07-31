#!/usr/bin/env bash
# Rebuild the fixed AllWeaponsUnlockable_P pak for "All Weapons Unlockable" (Nexus #110).
#
# WHAT'S WRONG: the mod's WeaponsDetailsData override is a WHOLE-TABLE override frozen at April
# (53 rows). It overwrites the live 56-row table, deleting the 3 rows the current build added
# (RFL01_Blue/Green/Red — dev-test rows). The 7 skill-tree roots are fine (they graft weapon
# ALLOWUSE skills that all still resolve; 0 dangling).
#
# THE FIX: rebuild WeaponsDetailsData = the CURRENT 56-row base table + the mod's 18 AllowTags
# edits re-applied (pistols +BagMan, SMGs +BagMan+OldMan), dropping nothing. Ship the 7 skill
# roots unchanged (re-cooked from the mod onto the current build). Future-proof: no whole-table
# revert.
#
# Requires: retoc (tools/retoc/retoc.exe), the game installed, .NET 8 SDK (tools/tablepatch),
#   the forever-winter-datamine usmap, python3, and the original mod under upstream/.
# Re-run after a future patch that adds/changes weapon rows (re-bases onto the new table).
set -euo pipefail

REPO="H:/Github Repositories/AllWeaponsUnlockableFix"
GAME_PAKS="H:/SteamLibrary/steamapps/common/The Forever Winter/Windows/ForeverWinter/Content/Paks"
AES="0x84B2244BE0AF90C22976D739FA0665569219F4CEA119CEA37C81F2D9ABEE4795"
RETOC="$REPO/tools/retoc/retoc.exe"
USMAP="H:/Github Repositories/forever-winter-datamine/datamine/mappings/ForeverWinter-5.4.2.usmap"
MOD="$REPO/upstream/All Weapons Unlockable"
ALLOWTAGS="$REPO/tools/mod_allowtags.json"   # rowname -> mod's AllowTags (vendored from the mod decode)

STAGE="$REPO/work/staging-full"; LEGSK="$REPO/work/legacy-skills"; LEGBASE="$REPO/work/legacy-base"
LEGFIX="$REPO/work/legacy-fixed"; BUILD="$REPO/work/build-legacy"; OUT="$REPO/dist/AllWeaponsUnlockableFix"

SKILLS="EarlyAccess_BagMan_Root EarlyAccess_Gunhead_Root EarlyAccess_MaskMan_Root \
EarlyAccess_OldMan_Root EarlyAccess_ScavGirl_ROOT EarlyAccess_Shaman_Root"

echo "[1/6] stage current game (hardlinks) + original mod renamed zzz_ (wins FPackageId collision)"
rm -rf "$STAGE"; mkdir -p "$STAGE"
for f in "$GAME_PAKS"/*; do [ -f "$f" ] && ln "$f" "$STAGE/$(basename "$f")"; done
# NOTE: AllSkills_P here is the UPSTREAM author's filename (an INPUT). Our output is named
# AllWeaponsUnlockable_P (step 6) — do not "unify" these two names.
for e in pak ucas utoc; do cp "$MOD/AllSkills_P.$e" "$STAGE/zzz_AllSkills_P.$e"; done

echo "[2/6] to-legacy the 6 skill roots from the mod (mod wins; imports resolve vs current base)"
rm -rf "$LEGSK"; mkdir -p "$LEGSK"
for k in $SKILLS; do "$RETOC" -a "$AES" to-legacy --version UE5_4 -f "$k" "$STAGE" "$LEGSK" >/dev/null 2>&1; done

# Row count deliberately not asserted here: build 24479102 took the base 56 -> 53 by deleting
# RFL01_Blue/Green/Red. Re-pulling the CURRENT base each build is also what repairs the row
# DataAsset pointers, which that patch renamed DA_WPN_<code>_v2 -> DA_WPN_PLAYER_<code>.
echo "[3/6] to-legacy the CURRENT base WeaponsDetailsData (to patch)"
rm -rf "$LEGBASE"; mkdir -p "$LEGBASE"
"$RETOC" -a "$AES" to-legacy --version UE5_4 -f "WeaponsDetailsData" "$GAME_PAKS" "$LEGBASE" >/dev/null 2>&1

echo "[4/6] patch: apply the mod's 18 AllowTags edits onto the current base table (UAssetAPI)"
rm -rf "$LEGFIX"; mkdir -p "$LEGFIX/ForeverWinter/Content/Blueprints/Data"
dotnet build -c Release -v q --nologo "$REPO/tools/tablepatch/tablepatch.csproj" >/dev/null 2>&1
dotnet run -c Release --no-build --project "$REPO/tools/tablepatch/tablepatch.csproj" -- patch \
  "$LEGBASE/ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData.uasset" \
  "$USMAP" "$ALLOWTAGS" \
  "$LEGFIX/ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData.uasset"

echo "[5/6] assemble legacy tree (7 skill roots + fixed table + scriptobjects.bin)"
rm -rf "$BUILD"; mkdir -p "$BUILD/ForeverWinter/Content/Blueprints/Data"
cp -r "$LEGSK/ForeverWinter" "$BUILD/"
cp "$LEGFIX/ForeverWinter/Content/Blueprints/Data/WeaponsDetailsData".{uasset,uexp} "$BUILD/ForeverWinter/Content/Blueprints/Data/"
cp "$LEGSK/scriptobjects.bin" "$BUILD/"

echo "[6/7] to-zen -> fixed pak + container verify"
mkdir -p "$OUT"
"$RETOC" to-zen --version UE5_4 "$BUILD" "$OUT/AllWeaponsUnlockable_P.utoc" >/dev/null 2>&1
"$RETOC" verify "$OUT/AllWeaponsUnlockable_P.utoc"

# `retoc verify` checks the CONTAINER only. It happily "verified" the pak that shipped the
# 24479102 break, where every WeaponsDetailsData row pinned DataAsset -> DA_WPN_<code>_v2 after
# the devs renamed them all to DA_WPN_PLAYER_<code>. A user found that, not this script. So:
# decode the shipped pak in a full game mount and assert every soft-object reference resolves.
# The base filelist is regenerated from the LIVE game each run — a check measured against a
# stale expectation is worse than no check.
echo "[7/7] decode in a full mount + verify soft-object references"
DECODER="${DECODER:-H:/Github Repositories/forever-winter-datamine/datamine/decoder/bin/Release/net10.0/fwextract.exe}"
VSTAGE="$REPO/work/fix-verify-stage"; VOUT="$REPO/work/fix-verify"
rm -rf "$VSTAGE" "$VOUT"; mkdir -p "$VSTAGE" "$VOUT"
for f in "$GAME_PAKS"/*; do [ -f "$f" ] && ln "$f" "$VSTAGE/$(basename "$f")"; done
for e in pak ucas utoc; do cp "$OUT/AllWeaponsUnlockable_P.$e" "$VSTAGE/zzz_Fix_P.$e"; done
FW_OUT="$VOUT" FW_PAKS="$VSTAGE" FW_USMAP="$USMAP" \
  "$DECODER" dumptree "SD_Skill_EarlyAccess_,WeaponsDetailsData" shipped 2>&1 | tail -1
BASELIST="$REPO/work/decode-out/base-list"; mkdir -p "$BASELIST"
FW_OUT="$BASELIST" FW_PAKS="$GAME_PAKS" FW_USMAP="$USMAP" "$DECODER" list >/dev/null 2>&1
python "$REPO/tools/verify_softrefs.py" "$VOUT/dumptree/shipped" "$BASELIST/filelist.txt"

# Shareable zip, mirroring build_trees.sh. This did NOT used to be generated here, so
# dist/AllWeaponsUnlockableFix.zip sat untouched from 07-19 and still held the pre-patch pak
# (112133 B) long after the loose files were rebuilt -- i.e. the one artifact a user actually
# downloads was the stale one. Generated every run now so it cannot drift again.
# Paks go under Mods/ so the archive drops straight into Content\Paks\ manually AND installs in
# Mod Organizer 2 without setting a data directory by hand.
echo "[8/8] package shareable zip"
ZIPSTAGE="$REPO/work/fix-zip"
rm -rf "$ZIPSTAGE"; mkdir -p "$ZIPSTAGE/Mods"
cp "$OUT"/AllWeaponsUnlockable_P.{pak,ucas,utoc} "$ZIPSTAGE/Mods/"
cp "$REPO/tools/fix_readme.txt" "$ZIPSTAGE/readme.txt"
cp "$REPO/tools/fix_readme.txt" "$OUT/readme.txt"
rm -f "$REPO/dist/AllWeaponsUnlockableFix.zip"
powershell -NoProfile -Command \
  "Compress-Archive -Path '$(cygpath -w "$ZIPSTAGE")\*' -DestinationPath '$(cygpath -w "$REPO")\dist\AllWeaponsUnlockableFix.zip' -Force"
echo "zip  -> $REPO/dist/AllWeaponsUnlockableFix.zip"

echo "DONE -> $OUT"

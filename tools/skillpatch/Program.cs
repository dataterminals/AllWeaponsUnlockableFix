// Edit an FWSkillDefinition's ChildSkills array (UAssetAPI).
//
// `patch` (remove) was written for the AllWeaponsUnlockable fix: it strips the two stray CARRY
// grafts (OldMan_RIG01_AllowUse, Shaman_PackMule_v1) that the original #110 mod accidentally
// added to ScavGirl's EarlyAccess root — leaving her weapon grafts and native tree intact.
//
// `add` is for the Trees variant: it grafts weapon-ALLOWUSE "training" nodes into a character's
// root. Unlike `patch`, adding a child needs IMPORT-TABLE entries — a skill the root never
// referenced has no import yet — so we synthesize the usual UE pair (a Package import whose
// ObjectName is the /Game path, plus an object import of class FWSkillDefinition under it).
//
//   skillpatch inspect <in.uasset> <usmap>
//   skillpatch patch   <in.uasset> <usmap> <out.uasset> <removeName> [<removeName> ...]
//   skillpatch add     <in.uasset> <usmap> <out.uasset> <Name>=</Game/Path/To/Name> [...]
using UAssetAPI;
using UAssetAPI.ExportTypes;
using UAssetAPI.PropertyTypes.Objects;
using UAssetAPI.UnrealTypes;
using UAssetAPI.Unversioned;

class Program
{
    // Make invisible mangling visible in the error message.
    static string ShowWs(string s) => s.Replace("\r", "\\r").Replace("\n", "\\n").Replace("\t", "\\t");

    static int Main(string[] args)
    {
        if (args.Length < 3) { Console.WriteLine("usage: skillpatch <inspect|patch|add> <in.uasset> <usmap> [<out.uasset> <arg>...]"); return 1; }
        var mode = args[0];
        var inPath = args[1];
        var usmap = new Usmap(args[2]);
        var asset = new UAsset(inPath, EngineVersion.VER_UE5_4, usmap);

        string NameOf(FPackageIndex idx)
        {
            if (idx == null || idx.Index == 0) return "<null>";
            if (idx.IsImport()) return idx.ToImport(asset)?.ObjectName.Value.Value ?? "<imp?>";
            return idx.ToExport(asset)?.ObjectName.Value.Value ?? "<exp?>";
        }

        // find the export carrying a ChildSkills array
        var exps = asset.Exports.OfType<NormalExport>()
            .Select(e => (e, arr: e.Data.FirstOrDefault(p => p.Name.Value.Value == "ChildSkills") as ArrayPropertyData))
            .Where(t => t.arr != null).ToList();
        if (exps.Count == 0) { Console.WriteLine("no ChildSkills array found"); return 2; }

        if (mode == "inspect")
        {
            foreach (var (e, arr) in exps)
            {
                Console.WriteLine($"[{e.ObjectName.Value.Value}] ChildSkills = {arr.Value.Length}");
                foreach (var it in arr.Value)
                    Console.WriteLine($"    {(it is ObjectPropertyData op ? NameOf(op.Value) : it.GetType().Name)}");
            }
            Console.WriteLine($"\nIMPORTS ({asset.Imports.Count}):");
            for (int i = 0; i < asset.Imports.Count; i++)
            {
                var im = asset.Imports[i];
                Console.WriteLine($"  [{FPackageIndex.FromImport(i).Index,4}] class={im.ClassPackage.Value.Value}.{im.ClassName.Value.Value,-22} " +
                                  $"outer={im.OuterIndex.Index,4}  name={im.ObjectName.Value.Value}");
            }
            return 0;
        }

        if (mode == "patch")
        {
            var outPath = args[3];
            var remove = new HashSet<string>(args.Skip(4), StringComparer.OrdinalIgnoreCase);
            int removed = 0;
            foreach (var (e, arr) in exps)
            {
                int before = arr.Value.Length;
                var kept = new List<PropertyData>();
                foreach (var it in arr.Value)
                {
                    if (it is ObjectPropertyData op && remove.Contains(NameOf(op.Value)))
                    { Console.WriteLine($"  - remove {NameOf(op.Value)}"); removed++; continue; }
                    kept.Add(it);
                }
                arr.Value = kept.ToArray();
                Console.WriteLine($"[{e.ObjectName.Value.Value}] ChildSkills: {before} -> {arr.Value.Length}");
            }
            if (removed != remove.Count)
                Console.WriteLine($"WARN: asked to remove {remove.Count}, actually removed {removed}");
            asset.Write(outPath);
            Console.WriteLine($"removed {removed}; wrote {outPath}");
            return removed == remove.Count ? 0 : 3;
        }

        if (mode == "add")
        {
            var outPath = args[3];
            var specs = args.Skip(4).Select(a =>
            {
                var i = a.IndexOf('=');
                if (i < 0) throw new ArgumentException($"bad spec '{a}', want Name=/Game/Path/To/Name");
                return (Name: a[..i], Path: a[(i + 1)..]);
            }).ToList();

            // Guard the argv, because every way it gets mangled produces the SAME near-invisible
            // failure: a structurally valid asset that retoc still verifies, whose bad import only
            // shows up as a null ChildSkills entry once the pak is decoded.
            //   - Git Bash rewrites a bare "/Game/..." into "C:/Program Files/Git/Game/...".
            //   - A CRLF plan file leaves a stray \r on the last spec of each line.
            var bad = specs.Where(s =>
                !s.Path.StartsWith("/Game/", StringComparison.Ordinal) ||
                s.Path.Any(char.IsWhiteSpace) || s.Name.Any(char.IsWhiteSpace)).ToList();
            if (bad.Count > 0)
            {
                Console.WriteLine("ERROR: malformed graft spec(s) — must be <Name>=</Game/...> with no whitespace:");
                foreach (var (n, p) in bad)
                    Console.WriteLine($"    {ShowWs(n)} = {ShowWs(p)}");
                Console.WriteLine("Git Bash path conversion (set MSYS2_ARG_CONV_EXCL='*') or a CRLF plan file?");
                return 5;
            }

            // Clone ClassPackage/ClassName off real imports rather than guessing the owning module.
            var tmpl = asset.Imports.FirstOrDefault(im => im.ClassName.Value.Value == "FWSkillDefinition");
            var pkgTmpl = asset.Imports.FirstOrDefault(im => im.ClassName.Value.Value == "Package");
            if (tmpl == null || pkgTmpl == null)
            { Console.WriteLine("need an existing FWSkillDefinition + Package import as templates"); return 4; }

            FName N(string s) { asset.AddNameReference(new FString(s)); return new FName(asset, s); }

            var (exp, array) = exps[0];
            if (exps.Count > 1) Console.WriteLine($"WARN: {exps.Count} exports carry ChildSkills; patching '{exp.ObjectName.Value.Value}'");
            var items = array.Value.ToList();
            var elemName = items.Count > 0 ? items[0].Name : array.Name;
            int added = 0;

            // Work out which specs need brand-new imports, and which can point at one already here.
            var fresh = new List<(string Name, string Path)>();
            var targets = new Dictionary<string, FPackageIndex>();
            foreach (var (name, path) in specs)
            {
                if (items.OfType<ObjectPropertyData>().Any(op => NameOf(op.Value) == name))
                { Console.WriteLine($"  ! {name} already a child; skipping"); continue; }

                var hit = asset.Imports
                    .Select((im, i) => (im, idx: FPackageIndex.FromImport(i)))
                    .FirstOrDefault(t => t.im.ObjectName.Value.Value == name && t.im.ClassName.Value.Value == "FWSkillDefinition");
                if (hit.im != null)
                {
                    targets[name] = hit.idx;
                    Console.WriteLine($"  = reuse import {name} ({hit.idx.Index})");
                }
                else if (!fresh.Any(s => s.Name == name))
                {
                    fresh.Add((name, path));
                }
            }

            // Lay the new imports out the way the COOKER does: every object import first, then the
            // Package imports they use as outers. Appending interleaved (pkg, obj, pkg, obj, ...)
            // instead makes retoc's to-zen mis-resolve the last referenced pair, which it emits as
            // /Engine/UnknownPackage.UnknownExport — decoding as a null ChildSkills entry while
            // `retoc verify` still reports success.
            int b = asset.Imports.Count;
            for (int i = 0; i < fresh.Count; i++)
            {
                var objIdx = FPackageIndex.FromImport(b + i);              // this object import
                var pkgIdx = FPackageIndex.FromImport(b + fresh.Count + i); // its outer, appended below
                asset.AddImport(new Import(tmpl.ClassPackage, tmpl.ClassName, pkgIdx, N(fresh[i].Name), false));
                targets[fresh[i].Name] = objIdx;
                Console.WriteLine($"  + import {fresh[i].Name}  (obj {objIdx.Index} -> pkg {pkgIdx.Index})");
            }
            foreach (var (_, path) in fresh)
                asset.AddImport(new Import(pkgTmpl.ClassPackage, pkgTmpl.ClassName, FPackageIndex.FromRawIndex(0), N(path), false));


            foreach (var (name, _) in specs)
            {
                if (!targets.TryGetValue(name, out var target)) continue;
                items.Add(new ObjectPropertyData(elemName) { Value = target });
                added++;
            }

            int before = array.Value.Length;
            array.Value = items.ToArray();
            Console.WriteLine($"[{exp.ObjectName.Value.Value}] ChildSkills: {before} -> {array.Value.Length}  (+{added})");
            asset.Write(outPath);
            Console.WriteLine($"wrote {outPath}");
            return added == specs.Count ? 0 : 3;
        }

        Console.WriteLine("unknown mode: " + mode);
        return 1;
    }
}

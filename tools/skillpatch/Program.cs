// Remove named entries from an FWSkillDefinition's ChildSkills array (UAssetAPI).
// Used to strip the two stray CARRY grafts (OldMan_RIG01_AllowUse, Shaman_PackMule_v1)
// that the original #110 mod accidentally added to ScavGirl's EarlyAccess root — leaving
// her intended weapon-ALLOWUSE grafts and native tree intact.
//
//   skillpatch inspect <in.uasset> <usmap>
//   skillpatch patch   <in.uasset> <usmap> <out.uasset> <removeName> [<removeName> ...]
using UAssetAPI;
using UAssetAPI.ExportTypes;
using UAssetAPI.PropertyTypes.Objects;
using UAssetAPI.UnrealTypes;
using UAssetAPI.Unversioned;

class Program
{
    static int Main(string[] args)
    {
        if (args.Length < 3) { Console.WriteLine("usage: skillpatch <inspect|patch> <in.uasset> <usmap> [<out.uasset> <removeName>...]"); return 1; }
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
        Console.WriteLine("unknown mode: " + mode);
        return 1;
    }
}

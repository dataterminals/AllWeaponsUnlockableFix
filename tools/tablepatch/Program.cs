// Edit the WeaponsDetailsData DataTable with UAssetAPI: add player AllowTags to
// pistol/SMG rows, keeping all 56 current rows. Gated on a lossless round-trip first.
//
//   tablepatch roundtrip <in.uasset> <usmap> <out.uasset>
//   tablepatch inspect   <in.uasset> <usmap> <RowName>
//   tablepatch patch     <in.uasset> <usmap> <out.uasset>
using UAssetAPI;
using UAssetAPI.ExportTypes;
using UAssetAPI.PropertyTypes.Objects;
using UAssetAPI.PropertyTypes.Structs;
using UAssetAPI.UnrealTypes;
using UAssetAPI.Unversioned;

class Program
{
    static int Main(string[] args)
    {
        var mode = args.Length > 0 ? args[0] : "roundtrip";
        var inPath = args[1];
        var usmapPath = args[2];
        var usmap = new Usmap(usmapPath);
        var asset = new UAsset(inPath, EngineVersion.VER_UE5_4, usmap);

        var dt = asset.Exports.Find(e => e is DataTableExport) as DataTableExport;
        if (dt == null) { Console.WriteLine("no DataTableExport"); return 2; }
        Console.WriteLine($"[+] DataTable rows: {dt.Table.Data.Count}");

        if (mode == "roundtrip")
        {
            asset.Write(args[3]);
            Console.WriteLine("wrote " + args[3]);
            return 0;
        }
        if (mode == "inspect")
        {
            var want = args[3];
            var row = dt.Table.Data.Find(r => r.Name.Value.Value == want);
            if (row == null) { Console.WriteLine("row not found: " + want); return 2; }
            var at = row.Value.Find(p => p.Name.Value.Value == "AllowTags") as StructPropertyData;
            var gtc = at?.Value?.OfType<GameplayTagContainerPropertyData>().FirstOrDefault();
            Console.WriteLine($"[row {want}] AllowTags tags:");
            foreach (var f in gtc?.Value ?? Array.Empty<FName>())
                Console.WriteLine($"    {f.Value.Value}");
            return 0;
        }
        if (mode == "patch")
        {
            var mapPath = args[3];
            var outPath = args[4];
            var doc = System.Text.Json.JsonDocument.Parse(File.ReadAllText(mapPath));
            var map = new Dictionary<string, List<string>>();
            foreach (var kv in doc.RootElement.EnumerateObject())
                map[kv.Name] = kv.Value.EnumerateArray().Select(x => x.GetString()).ToList();

            int changed = 0, checkedRows = 0;
            foreach (var row in dt.Table.Data)
            {
                var rn = row.Name.Value.Value;
                if (!map.TryGetValue(rn, out var want)) continue;
                checkedRows++;
                var at = row.Value.Find(p => p.Name.Value.Value == "AllowTags") as StructPropertyData;
                var gtc = at?.Value?.OfType<GameplayTagContainerPropertyData>().FirstOrDefault();
                if (gtc == null) { Console.WriteLine($"  WARN {rn}: no AllowTags container"); continue; }
                var cur = (gtc.Value ?? Array.Empty<FName>()).Select(f => f.Value.Value).ToList();
                if (cur.SequenceEqual(want)) continue;
                gtc.Value = want.Select(t => FName.FromString(asset, t)).ToArray();
                Console.WriteLine($"  {rn}: [{string.Join(",", cur)}] -> [{string.Join(",", want)}]");
                changed++;
            }
            asset.Write(outPath);
            Console.WriteLine($"checked {checkedRows} mapped rows, changed {changed}; wrote {outPath}");
            return 0;
        }
        return 1;
    }
}

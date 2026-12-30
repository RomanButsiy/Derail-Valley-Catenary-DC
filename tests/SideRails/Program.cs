// Run the Release mod outside Unity. Pass the original game reference directories.
// Never writes to the mod, game or user settings.
using System.Collections;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using dnlib.DotNet;
using dnlib.DotNet.Emit;

if (args.Length < 4)
    throw new ArgumentException("Pass CatenaryDC.dll, Assets/Catenary, game Managed, UMM and optional extra DLL directories.");
string[] paths = args.Select(Path.GetFullPath).ToArray();
var context = AssemblyLoadContext.Default;
context.Resolving += (_, name) =>
{
    var path = paths.Skip(2).Select(dir => Path.Combine(dir, name.Name + ".dll")).FirstOrDefault(File.Exists);
    return path == null ? null : context.LoadFromAssemblyPath(path);
};
// Only used to shear the wire mesh at render time. No native Unity renderer is available.
// Keep the actual quaternion operations on scenery coordinates and mounting offsets.
using (var unity = ModuleDefMD.Load(Path.Combine(paths[2], "UnityEngine.CoreModule.dll")))
using (var image = new MemoryStream())
{
    var quaternion = unity.Find("UnityEngine.Quaternion", false);
    var euler = quaternion.Methods.Single(m => m.Name == "Euler" && m.Parameters.Count == 3);
    euler.Body = new CilBody();
    euler.Body.Instructions.Add(Instruction.Create(OpCodes.Call, quaternion.FindMethod("get_identity")));
    euler.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
    unity.Write(image);
    image.Position = 0;
    context.LoadFromStream(image);
}

const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
static void Check(bool ok, string info) { if (!ok) throw new Exception(info); }
static object Get(object obj, string name) => obj.GetType().GetField(name, all)?.GetValue(obj)
    ?? obj.GetType().GetProperty(name, all)!.GetValue(obj)!;
// The test calls the filter directly below. Also guard its real integration points.
using (var dll = ModuleDefMD.Load(paths[0]))
{
    var start = dll.Find("CatenaryDC.catenary.overhead_equipment", false).FindMethod("set_up").Body.Instructions;
    int Call(string name) => start.ToList().FindIndex(i => i.Operand is IMethod m && m.Name == name);
    int select = Call("apply_side_rail_options");
    Check(Call("load_selected_scenery") >= 0 && Call("load_selected_scenery") < select &&
          select < Call("reconstruct_tree") && select < start.ToList().FindIndex(i =>
              i.OpCode == OpCodes.Stfld && i.Operand is IField f && f.Name == "_wires_tree"), "Filter order");
    var editor = dll.Find("CatenaryDC.catenary_editor.editor_settings", false);
    var draw = editor.FindMethod("draw_side_rails");
    Check(draw.Body.Instructions.Count(i => i.Operand is IMethod m && m.Name == "Toggle") == 5 &&
          editor.Methods.Concat(editor.NestedTypes.SelectMany(t => t.Methods))
              .Any(method => method.HasBody && method.Body.Instructions.Any(i => i.Operand == draw)),
          "Settings callback missing or incomplete");
}
var core = context.LoadFromAssemblyPath(paths[0]);
var equipment = core.GetType("CatenaryDC.catenary.overhead_equipment", true)!;
var settings = core.GetType("CatenaryDC.catenary_editor.editor_settings", true)!;
var setUp = settings.GetMethod("set_up", all)!;
var modType = setUp.GetParameters().Single().ParameterType;
var mod = RuntimeHelpers.GetUninitializedObject(modType);
var temp = Directory.CreateTempSubdirectory("SideRails-");
try
{
    modType.GetField("Path", all)!.SetValue(mod, temp.FullName);
    string file = Path.Combine(temp.FullName, "settings.json");
    object Load(string? json = null)
    {
        if (json != null) File.WriteAllText(file, json);
        settings.GetProperty("instance", all)!.SetValue(null, null);
        setUp.Invoke(null, [mod]);
        return Get(settings.GetProperty("instance", all)!.GetValue(null)!, "side_rails");
    }
    void Save() => ((Delegate)Get(mod, "OnSaveGUI")).DynamicInvoke(mod);
    Check((bool)Get(Load(), "AllEnabled"), "Fresh settings");
    Check((bool)Get(Load("{"), "AllEnabled"), "Malformed settings");
    var partial = Load("""{"side_rails":{"SM":false}}""");
    Check(!(bool)Get(partial, "SM") && (bool)Get(partial, "MF") && (bool)Get(partial, "enabled"), "Partial settings");
    var old = Load("""{"rendering_distance":718,"load_limit_factor":1.5,"voltage_drop_factor":0.6}""");
    Check((bool)Get(old, "AllEnabled"), "Migration");
    Save();
    using (var doc = JsonDocument.Parse(File.ReadAllText(file)))
    {
        var data = doc.RootElement;
        Check(data.GetProperty("rendering_distance").GetInt32() == 718 &&
              data.GetProperty("load_limit_factor").GetSingle() == 1.5f &&
              data.GetProperty("voltage_drop_factor").GetSingle() == 0.6f, "Lost prior settings");
    }
    Console.WriteLine("Settings migration passed.");

    var system = Activator.CreateInstance(equipment, all, null, [mod], null)!;
    equipment.GetField("_system", all)!.SetValue(null, system);
    var templates = (IDictionary)Get(system, "_templates");
    foreach (var (type, name) in new[] { ("pole", "poles"), ("side_rail_pole", "side_poles"),
        ("cantilever", "cantilevers"), ("gantry", "gantries"), ("wire", "wires"), ("", "miscellaneous") })
    {
        string csv = File.ReadAllText(Path.Combine(paths[1], name + ".csv"));
        if (type != "")
        {
            var setup = equipment.GetNestedType(type, all)!.GetMethod("set_up_templates", all)!;
            var rows = Activator.CreateInstance(setup.GetParameters().Single().ParameterType, csv);
            setup.Invoke(null, [rows]);
        }
        // No prefab instantiation. Populate the same template keys as the bundled CSV files.
        foreach (var line in csv.Split('\n', StringSplitOptions.RemoveEmptyEntries).Skip(1))
            templates[line.Split(',')[0].Trim()] = null;
    }
    foreach (string key in ((IDictionary)equipment.GetField("_all_parts", all)!.GetValue(null)!).Keys)
        templates[key] = null;
    var load = equipment.GetMethod("stuff_scenery", all)!;
    var layouts = Directory.GetFiles(Path.Combine(paths[1], "Scenery"), "scenery*.json");
    Check(layouts.Length == 57, "Wrong input network");
    foreach (var path in layouts.Order(StringComparer.OrdinalIgnoreCase))
    {
        // Bundle basenames are lower case. Include a mixed-case external replacement.
        string name = Path.GetFileName(path);
        bool external = name == "scenery_MF-Industrial.json";
        load.Invoke(system, [File.ReadAllText(path), true, external ? name : name.ToLowerInvariant(), external ? "external" : "bundle"]);
    }
    var objects = (IList)Get(system, "_all_objects");
    var sources = (IDictionary)Get(system, "_survey_sources");
    var original = objects.Cast<object>().ToArray();
    var roots = original.Where(sources.Contains).ToDictionary(o => o, o => sources[o]!);
    Console.WriteLine($"{roots.Count} roots and {original.Length - roots.Count} generated objects loaded.");
    Check(roots.Count == 20056 && roots.Count == sources.Count, "Missing baseline objects");
    var feeds = original.Where(o => o.GetType().Name == "substation")
        .ToDictionary(o => (string)Get(o, "map_location"), o => (float)Get(o, "supply_voltage"));
    var wires = original.Where(o => o.GetType().Name == "wire").ToArray();
    Check(feeds.Count == 15 && wires.Length == 7063, "Unexpected feed or wire counts");
    var stations = new[] { "SM", "IME", "MF", "GF" };
    var rails = new[] { 269, 163, 613, 115 };
    var supports = new[] { 280, 173, 326, 119 };
    var toDrop = stations.Select(_ => new HashSet<object>()).ToArray();
    foreach (var obj in wires.Where(w => (string)Get(w, "wire_type") is "side_rail" or "termination_rail"))
    {
        var feed = (string)Get(obj, "substation");
        Check(feeds[feed] == 1100f, "Unexpected rail voltage");
        toDrop[Array.IndexOf(new[] { "SM1000", "IME1000", "MF1100", "GF1100" }, feed)].Add(obj);
    }
    for (int i = 0; i < 4; ++i) Check(toDrop[i].Count == rails[i], stations[i] + " span count");
    int arches = 0;
    foreach (var (obj, source) in roots.Where(pair => pair.Key.GetType().Name == "side_rail_pole"))
    {
        if (((string)Get(obj, "kind")).StartsWith("Platform")) { ++arches; continue; }
        var station = ((string)Get(source, "Name")).Split('_')[1].Split('-', '.')[0].ToUpperInvariant();
        // The GF fixture has two overhead boards on the same support.
        if (station == "GF" && (int)Get(source, "Index") == 576) continue;
        toDrop[Array.IndexOf(stations, station)].Add(obj);
    }
    Check(arches == 32, "Platform arches");
    for (int i = 0; i < 4; ++i) Check(toDrop[i].Count == rails[i] + supports[i], stations[i] + " support count");
    var filter = equipment.GetMethod("apply_side_rail_options", all)!;
    string[] checks = ["enabled", .. stations];
    for (int mask = 0; mask < 32; ++mask)
    {
        var options = Load();
        bool On(int n) => (mask & (1 << n)) != 0;
        for (int bit = 0; bit < checks.Length; ++bit)
            options.GetType().GetField(checks[bit])!.SetValue(options, On(bit));
        Save();
        options = Load();
        for (int bit = 0; bit < checks.Length; ++bit)
            Check((bool)Get(options, checks[bit]) == On(bit), $"Persistence, mask {mask}");
        var includes = options.GetType().GetMethod("Includes", all)!;
        Check((bool)includes.Invoke(options, ["scenery_custom.json"])! == On(0), "Custom layout");
        foreach (string name in new[] { "scenery_MF-Industrial.json", "SCENERY_MF-INDUSTRIAL.JSON" })
            Check((bool)includes.Invoke(options, [name])! == (On(0) && On(3)), "MF spelling");
        var expected = new HashSet<object>();
        for (int i = 0; i < 4; ++i) if (!On(0) || !On(i + 1)) expected.UnionWith(toDrop[i]);
        objects.Clear();
        foreach (var obj in original) objects.Add(obj);
        sources.Clear();
        foreach (var (obj, source) in roots) sources.Add(obj, source);
        filter.Invoke(system, [options]);
        Check(objects.Cast<object>().SequenceEqual(original.Where(o => !expected.Contains(o))), $"Scenery, mask {mask}");
        Check(sources.Count == roots.Count - expected.Count &&
              roots.All(p => expected.Contains(p.Key) ? !sources.Contains(p.Key) : sources[p.Key] == p.Value), $"Source indices, mask {mask}");
        if (mask is 0 or 29 or 31)
            Console.WriteLine($"Mask {mask}: {sources.Count} roots, {wires.Count(sources.Contains)} wire sections");
    }
    Console.WriteLine("PASS: 32/32 saved and reloaded combinations, scenery order, supports, signs, contact wires and source IDs.");
}
finally { temp.Delete(true); }

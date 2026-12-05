// Exercise the distributed net48 components with their real game ports and career debt types.
using System.Collections;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Xml.Serialization;
using dnlib.DotNet;
using dnlib.DotNet.Emit;

if (args.Length != 5)
    throw new ArgumentException("Pass the core, bridge, CatenaryForCCL, game Managed and UnityModManager directories.");
string[] dirs = args.Select(Path.GetFullPath).ToArray();
var context = AssemblyLoadContext.Default;
// A headless process lacks Unity's native AngleAxis call. Stock 2WE3 calculates two
// animation poses at type initialization, even when its collector remains stowed.
// Neither pose is used by this test. Substitute identity only in the in-memory
// game math assembly. Both vehicle controllers run from their shipping DLLs.
using (var unity = ModuleDefMD.Load(Path.Combine(dirs[3], "UnityEngine.CoreModule.dll")))
using (var image = new MemoryStream())
{
    var quaternion = unity.Find("UnityEngine.Quaternion", false);
    var angleAxis = quaternion.Methods.Single(m => m.Name == "AngleAxis");
    angleAxis.Body = new CilBody();
    angleAxis.Body.Instructions.Add(Instruction.Create(OpCodes.Call, quaternion.FindMethod("get_identity")));
    angleAxis.Body.Instructions.Add(Instruction.Create(OpCodes.Ret));
    unity.Write(image);
    image.Position = 0;
    context.LoadFromStream(image);
}
context.Resolving += (_, name) =>
{
    var path = dirs.Select(dir => Path.Combine(dir, name.Name + ".dll")).FirstOrDefault(File.Exists);
    return path == null ? null : context.LoadFromAssemblyPath(path);
};
var bridge = context.LoadFromAssemblyPath(Path.Combine(dirs[1], "electric_sim.dll"));
var importer = context.LoadFromAssemblyPath(Path.Combine(dirs[2], "catenary_for_CCL.importer.dll"));
var settingsType = bridge.GetType("electric_sim.catenary_editor.editor_settings", true)!;
var settings = Activator.CreateInstance(settingsType)!;
void Change(string field, bool value) => settingsType.GetField(field)!.SetValue(settings, value);
void Apply() => settingsType.GetMethod("OnChange")!.Invoke(settings, null);

foreach (var (field, property, notification) in new[] {
    ("OmnipresentElectricity", "omnipresent_power", "omni_cheat_toggle"),
    ("SupplyVoltageOverride", "voltage_cheat", "voltage_cheat_toggle") })
{
    var transitions = new List<bool>();
    settingsType.GetEvent(notification)!.AddEventHandler(null, (Action<bool>)transitions.Add);
    foreach (bool state in new[] { false, true, true, false })
    {
        Change(field, state);
        Apply();
        if (!Equals(settingsType.GetProperty(property)!.GetValue(null), state))
            throw new Exception("Unexpected value of " + property);
    }
    if (!transitions.SequenceEqual(new[] { true, false })) throw new Exception(notification);
}

// UMM persists public fields through XmlSerializer. An older settings file has neither new field.
var serializer = new XmlSerializer(settingsType);
using (var legacy = new StringReader("<editor_settings><PricePerKWh>12</PricePerKWh></editor_settings>"))
{
    var saved = serializer.Deserialize(legacy)!;
    if (!Equals(settingsType.GetField("PricePerKWh")!.GetValue(saved), 12f)
        || !Equals(settingsType.GetField("OmnipresentElectricity")!.GetValue(saved), false)
        || !Equals(settingsType.GetField("SupplyVoltageOverride")!.GetValue(saved), false))
        throw new Exception("Old bridge settings did not migrate with both options off.");
}

const BindingFlags all = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
static object Empty(Type type) => RuntimeHelpers.GetUninitializedObject(type);
static void Set(object obj, string field, object value) => obj.GetType().GetField(field, all)!.SetValue(obj, value);
static object Get(object obj, string field) => obj.GetType().GetField(field, all)!.GetValue(obj)!;
var sim = Assembly.Load("DV.Simulation");
var portType = sim.GetType("LocoSim.Implementations.Port", true)!;
var referenceType = sim.GetType("LocoSim.Implementations.PortReference", true)!;
object Port(float value) { var port = Empty(portType); Set(port, "value", value); return port; }
object Reference(object port) { var r = Empty(referenceType); Set(r, "port", port); return r; }

var busType = importer.GetType("catenary_for_CCL.importer.power_bus_bar", true)!;
// Load a saved mode before the importer first binds. Later changes must arrive via its events.
Change("SupplyVoltageOverride", true);
Apply();
var bus = Empty(busType);
busType.GetMethod("try_get_OCS_settings", all)!.Invoke(null, null);
var supply = Port(0);
var load = Port(80);
var wires = Array.CreateInstance(referenceType, 1);
wires.SetValue(Reference(Port(750)), 0);
Set(bus, "_nominal_voltage", 3000f);
Set(bus, "_supply_voltage", supply);
Set(bus, "_supply_voltage_normalised", Port(0));
Set(bus, "_pantograph_input_current", Port(0));
Set(bus, "_current_draw", Reference(load));
Set(bus, "_pantograph_voltages", wires);

object Meter(Type type, string trackerName, string outputField, string factorField)
{
    var meter = Empty(type);
    var trackerType = type.GetNestedType(trackerName, BindingFlags.NonPublic)!;
    var tracker = Empty(trackerType);
    var debts = trackerType.GetMethod("InitializeDebtComponents")!.Invoke(tracker, null)!;
    var dataField = trackerType.GetField("debtData", all)!;
    var dataCtor = dataField.FieldType.GetConstructors().Single(c => c.GetParameters()[0].ParameterType == typeof(string));
    var carType = Enum.ToObject(dataCtor.GetParameters()[1].ParameterType, 0);
    dataField.SetValue(tracker, dataCtor.Invoke(new[] { "test-981", carType, debts, Type.Missing }));
    ((IDictionary)type.GetField("_fee_trackers", all)!.GetValue(null)!).Add(tracker, meter);
    Set(meter, "_fee_tracker", tracker);
    Set(meter, outputField, Port(0));
    // Normalize the test tariff to one charge unit per kWh.
    Set(meter, factorField, 1f / 3600000f);
    return meter;
}

var cclMeter = Meter(importer.GetType("catenary_for_CCL.importer.electricity_meter", true)!,
                     "private_vehicle_meter", "_electric_charge_consumed", "_energy_consumption_factor");
Set(cclMeter, "_supply_voltage", Reference(supply));
Set(cclMeter, "_current_draw", Reference(load));
var stockMeter = Meter(bridge.GetType("electric_sim.unit_A.electricity_meter", true)!,
                       "private_electricity_tracker", "_game_save_energy", "_usage_factor");
Set(stockMeter, "_energy_read", true);

static float Charge(object tracker)
{
    tracker.GetType().GetMethod("UpdateDebtValues")!.Invoke(tracker, null);
    var components = (IEnumerable)tracker.GetType().GetMethod("GetTrackedDebts", all)!.Invoke(tracker, null)!;
    var charge = components.Cast<object>().Single(d => d.GetType().GetProperty("Type")!.GetValue(d)!.ToString() == "ElectricCharge");
    return (float)charge.GetType().GetProperty("EndValue")!.GetValue(charge)!;
}

foreach (var (omni, voltageOverride, contact, expectedVolts) in new[] {
    (false, true, true, 3000f), (false, false, true, 750f), (false, true, false, 0f),
    (true, false, false, 3000f), (true, true, false, 3000f), (false, false, false, 0f) })
{
    Change("OmnipresentElectricity", omni);
    Change("SupplyVoltageOverride", voltageOverride);
    Apply();
    Set(bus, "_raised_pantographs_count", contact ? 1 : 0);
    Set(bus, "_pantograph_raised", new[] { contact });
    busType.GetMethod("Tick")!.Invoke(bus, new object[] { 1f });
    var volts = (float)Get(supply, "value");
    if (volts != expectedVolts) throw new Exception($"Supply {volts} V, expected {expectedVolts} V");

    Set(cclMeter, "_energy_consumed", 0d);
    Set(stockMeter, "_energy_used", 0d);
    var cclTracker = Get(cclMeter, "_fee_tracker");
    var stockTracker = Get(stockMeter, "_fee_tracker");
    float cclBefore = Charge(cclTracker), stockBefore = Charge(stockTracker);
    cclMeter.GetType().GetMethod("Tick")!.Invoke(cclMeter, new object[] { 60f });
    stockMeter.GetType().GetMethod("count_energy")!.Invoke(stockMeter, new object[] { 60f, volts, 80f });
    float expected = volts * 80f * 60f / 3600000f;
    foreach (double value in new[] { (double)Get(cclMeter, "_energy_consumed"), (double)Get(stockMeter, "_energy_used"),
                                   cclBefore - Charge(cclTracker), stockBefore - Charge(stockTracker) })
        if (Math.Abs(value - expected) > 0.0001) throw new Exception($"Charge {value}, expected {expected}");
    Console.WriteLine($"PASS omni={omni} override={voltageOverride} contact={contact} volts={volts} charge={expected}");
}

// Stock 2WE3 has its own collector and breaker, independent of the CCL power bus.
Change("OmnipresentElectricity", true);
Apply();
var roofType = bridge.GetType("electric_sim.devices.roof_busbar", true)!;
var roof = Empty(roofType);
var supplier = Port(0);
Set(roof, "_inter_unit_cable_supplier", supplier);
var collectorType = bridge.GetType("electric_sim.devices.pantograph", true)!;
var collector = Empty(collectorType);
Set(collector, "_roof_bus", roof);
Set(collector, "_stowed", true);
Set(collector, "_sidepan_stowed", true);
var breakerType = bridge.GetType("electric_sim.unit_A.unit_A_sim+main_circuit_breaker", true)!;
var breaker = Empty(breakerType);
var leadingUnit = Empty(breakerType.DeclaringType!);
Set(leadingUnit, "_pantograph", collector);
Set(leadingUnit, "_control_BA1", Port(0));
Set(breaker, "_unit", leadingUnit);
var readyToRun = breakerType.GetMethod("ready_to_run", all)!;
if (!Equals(readyToRun.Invoke(breaker, null), true))
    throw new Exception("Omnipresent 2WE3 cannot engage its main breaker.");
collectorType.GetMethod("simulate")!.Invoke(collector, new object[] { 1f, 80f });
var nativeVolts = (float)Get(supplier, "value");
if (nativeVolts != 1500f) throw new Exception($"2WE3 in open air supplied {nativeVolts} V.");
var nativeTracker = Get(stockMeter, "_fee_tracker");
var before = Charge(nativeTracker);
stockMeter.GetType().GetMethod("count_energy")!.Invoke(stockMeter, new object[] { 60f, nativeVolts, 80f });
if (Math.Abs(before - Charge(nativeTracker) - 2f) > 0.0001f)
    throw new Exception("No career charge for the native 2WE3 omnipresent supply.");
Console.WriteLine("PASS native 2WE3 in open air: breaker ready, 1500 V on the roof bus, career charge 2");
Change("OmnipresentElectricity", false);
Change("SupplyVoltageOverride", true);
Apply();
if (!Equals(readyToRun.Invoke(breaker, null), false))
    throw new Exception("Voltage override bypassed the stock 2WE3 lowered-collector interlock.");
Console.WriteLine("PASS native 2WE3 voltage override retains the lowered-collector interlock");

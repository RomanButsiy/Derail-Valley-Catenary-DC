// Public names and toggle events are part of the CCL-OCS reflection contract.
using System;
using UnityModManagerNet;
using static UnityModManagerNet.UnityModManager;

namespace electric_sim.catenary_editor;

public sealed class editor_settings : ModSettings, IDrawable
{
    [Draw("Electricity price, $/kWh (2WE3, vehicle reload required)")]
    public float PricePerKWh = 10.0f;
    [Draw("Omnipresent electricity")]
    public bool OmnipresentElectricity;
    [Draw("Supply voltage override")]
    public bool SupplyVoltageOverride;

    public static float kWh_price { get; private set; } = 10.0f;
    public static bool omnipresent_power { get; private set; }
    public static bool voltage_cheat { get; private set; }
    public static event Action<bool>? omni_cheat_toggle;
    public static event Action<bool>? voltage_cheat_toggle;

    public void OnChange()
    {
        if (float.IsNaN(PricePerKWh) || float.IsInfinity(PricePerKWh) || PricePerKWh <= 0)
            PricePerKWh = 10.0f;
        kWh_price = PricePerKWh;

        if (omnipresent_power != OmnipresentElectricity)
        {
            omnipresent_power = OmnipresentElectricity;
            omni_cheat_toggle?.Invoke(omnipresent_power);
        }
        if (voltage_cheat != SupplyVoltageOverride)
        {
            voltage_cheat = SupplyVoltageOverride;
            voltage_cheat_toggle?.Invoke(voltage_cheat);
        }
    }

    public override void Save(ModEntry mod) => Save(this, mod);

    public static void set_up(ModEntry mod)
    {
        editor_settings settings = Load<editor_settings>(mod);
        settings.OnChange();
        mod.OnGUI = entry => settings.Draw(entry);
        mod.OnSaveGUI = settings.Save;
    }
}

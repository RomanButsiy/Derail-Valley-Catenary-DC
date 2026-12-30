// CC0. Defaults preserve the full network for existing settings.json files.
using System;

namespace CatenaryDC.Configuration;

internal sealed class SideRailOptions
{
    public bool enabled = true;
    public bool SM = true;
    public bool IME = true;
    public bool MF = true;
    public bool GF = true;

    internal bool AllEnabled => enabled && SM && IME && MF && GF;

    // Unity normalizes bundle names to lower case. External replacements can use either case.
    internal bool Includes(string sourceName)
    {
        if (!enabled) return false;
        if (sourceName.Equals("scenery_SM.json", StringComparison.OrdinalIgnoreCase)) return SM;
        if (sourceName.Equals("scenery_IME.json", StringComparison.OrdinalIgnoreCase)) return IME;
        if (sourceName.Equals("scenery_MF-Industrial.json", StringComparison.OrdinalIgnoreCase)) return MF;
        if (sourceName.Equals("scenery_GF.json", StringComparison.OrdinalIgnoreCase)) return GF;
        return true;
    }
}

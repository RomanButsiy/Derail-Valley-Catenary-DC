# Derail Valley Catenary DC

Catenary DC adds overhead wires, powered side rails and neutral sections to the standard **Derail Valley** map. The core provides the network. The optional Vehicle Bridge connects the 2WE3 and WE-4U (EU07) to it.

[Downloads](https://github.com/RomanButsiy/Derail-Valley-Catenary-DC/releases) · [0.3.3 release notes](docs/RELEASE_0.3.3.md) · [Changelog](CHANGELOG.md) · [Встановлення українською](docs/INSTALL_RELEASE_UK.md)

## New in 0.3.3 · Optional 1,100 V side rails

**Upgrading from 0.3.2 or SideRails R1?** Replace only the core. Keep Vehicle Bridge **100.3.1**, the locomotive models and your core `settings.json`. All rails start enabled unless you already changed them in R1.

Press **Ctrl+F10** and open **Derail Valley Catenary DC**.

- **Driving only the WE-4U?** Clear **Enable side conductor rails (1,100 V)** to remove all side rails.
- **Want a clearer view at Steel Mill?** Leave the main switch on and uncheck **Steel Mill (SM)**. Iron Mine East (IME), Machine Factory (MF) and Goods Factory (GF) have separate checkboxes too.

**Reload the world** to apply changes. Turning the main switch off preserves your station choices. Disabled rails, their ends and dedicated supports disappear. A 2WE3 can no longer draw power through its side collector there. The overhead wires and their voltages stay the same, including the 1,100 V trolley wire at GF.

## Network map

[Open the full-size PNG](docs/Catenary-DC-Network-Map-0.3.3-EN.png) · [Download the vector PDF](docs/Catenary-DC-Network-Map-0.3.3-EN.pdf)

[![Standard network with DC voltages, 13 neutral sections and an Oil Well Central track diagram](docs/Catenary-DC-Network-Map-0.3.3-EN.png)](docs/Catenary-DC-Network-Map-0.3.3-EN.pdf)

Yellow check marks identify stations with optional side rails. The map shows the default network. The letters mark **neutral sections** where the wire continues without power. The original lettering is preserved, so C and J are unused. At a **physical gap**, the wire ends. Follow the trackside signs in both directions. The overview simplifies short gaps and individual sidings.

## Installation

1. Close the game. Back up your settings and move previous copies of `Derail-Valley-Catenary-DC` outside `Mods`. Old `Scenery/scenery_*.json` files override the bundled layouts. Remove Knsgf’s original `Catenary-DC` and any older bridge from `Mods` to avoid a duplicate mod ID.
2. Install **`Derail-Valley-Catenary-DC-0.3.3.zip`** with [Unity Mod Manager](https://www.nexusmods.com/site/mods/21) 0.27.3 or later. Check that **Derail Valley Catenary DC** shows **0.3.3** in UMM. Restore your backed-up `settings.json` to the core folder before starting the game.
3. For either locomotive below, install **`Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip`** once. Add Language Helper, Custom Car Loader and the chosen model. The [release notes](docs/RELEASE_0.3.3.md) list the individual downloads.

### Electric locomotives

- **2WE3** · Choose [Knsgf’s sandbox 2.3.11 or licensed career 2.4.2 model](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/tag/v2.9.1). The career version also needs DV Custom Licenses. Download only the model from Knsgf. [Керівництво 2WE3 українською](docs/2WE3-Manual-UK.pdf)
- **WE-4U (EU07)** · Install both `EU07` and `EU07Electrics` from [Comrad501’s releases](https://github.com/Comrad501/Dv-WE-4U/releases), plus DV Custom Licenses and [CCL-OCS 1.2.1](https://github.com/Knsgf/CCL-OCS/releases/download/v1.2.0/CatenaryForCCL.zip). Use 0.2.3 for regular play or 0.3.2 for VR testing.

In **Ctrl+F10**, the bridge offers **Omnipresent electricity** for power anywhere and **Supply voltage override** for nominal voltage while a collector touches a conductor. Both default to off. Electricity metering and career charges continue with either option enabled.

## Route notes

| Route | What to expect |
| --- | --- |
| **City West → Oil Well Central** | Take the direct leg of the wye. The route to Steel Mill stays live and the third leg stays unwired. At OWC, use **track 2** for continuous overhead. On **A1L** at platform 1, lower the pantograph at the sign before the water tower. Raise it at the next sign beyond the gap. |
| **Iron Mine West → Food Factory** | Overhead returns through the tunnel and serves IMW passenger track B8L. Neutral section **O** separates the Iron Mine West and Goods Factory feeds. Goods Factory now supplies the former Food Factory district. Watch for the separate wire gap near FF. |
| **Harbor → Goods Factory** | The line stays live through former neutral section **J**. Harbor supplies the mine route up to neutral **I** and the GF station approach up to the signed wire gap before the 1,100 V yard. |

## Other routes and yards

| Location | Electrification |
| --- | --- |
| City West (CW) | Passenger yard, yard C and service tracks A2/A3. Neutral sections D and E separate the Coal Power Plant and Steel Mill approaches from CW. |
| Forest Central (FRC) | Links Farm, the CP triangle and Oil Refinery. Track 3 has continuous 1,500 V overhead. B1L has a signed water-tower gap. |
| Machine Factory (MF) | The IMW line serves the passenger, industrial and military yards. Passenger tracks use 750 V overhead. Yards B and C have 1,100 V side rails. |
| Military Base (MB) | B2–B5 have single 1,500 V contact wire ending at the centre of the bunker entrance canopy. |
| Goods Factory (GF) | C1–C3 and D2–D7 have 1,100 V trolley wire. Both outer loading roads have 1,100 V side rails under the crane. The western approach has 1,500 V overhead. D1S is unwired. |
| Harbor (HB) | F1–F3 use 750 V trolley wire. F2 and F3 have a signed gap under the low footbridge. The military triangle, B4–B8 and the outer loop use 1,500 V. B1–B3 are unwired. |
| City South (CS) | Both platforms and B1/B2 have continuous 1,500 V overhead between the two throats on the Harbor–City South–Coal Mine South–Steel Mill route. |

## Compatibility and credits

Use the standard track layout. **Double-Tracked Valley is unsupported.** VR and multiplayer remain untested for this network.

[Knsgf](https://github.com/Knsgf/Derail_Valley_electric_concept) created the original electrification system, equipment and 2WE3. The restored IMW–FF line builds on [Knsgf’s original layout](https://github.com/Knsgf/Derail_Valley_electric_concept/tree/6bd2a779fade926a93713de59e1498b572fbb5e6). **RomanButsiy** maintains this fork and its network expansion.

[Notice](NOTICE.md) · [CC0](LICENSE_CC0.txt) · [MIT](LICENSE_MIT.txt)

# Catenary DC 0.3.2 · Vehicle Bridge 100.3.1

**If you already use 0.3.1, update only the core.** The optional Vehicle Bridge 100.3.1, locomotive models and power settings stay the same.

## What changed

- **City West – Oil Well Central.** Follow the direct leg of the wye to OWC. The third leg remains unwired. Track 2 has continuous overhead. At platform 1 (A1L), lower the pantograph at the sign before the water tower and raise it at the next sign beyond the gap.
- **Iron Mine West – Food Factory.** The restored route includes the tunnel and IMW passenger track B8L. Goods Factory now feeds the FF district. The IMW and GF supplies meet at neutral section **O**. The separate water gap near FF remains.
- **Harbor – Goods Factory.** The line is live through former section **J**. Harbor feeds both approaches up to **I** on the mine route and up to the physical wire gap before the GF yard.
- **Trackside equipment.** The update corrects neutral signs, intercity registration arms, anchors and overlaps. It also revises both OWC throats and removes three unused masts, clears the IMW signal, merges the two IMW portals, adds separate arms on the Steel Mill loop and uses four portals on the short Farm approach bridge into FRC yard B.
- **Network map.** The English PNG and printable PDF mark the 13 active neutral sections and show both routes through OWC. The neutral sections have wire without power. A physical gap has no contact wire.

## Українською

З версії 0.3.1 достатньо оновити ядро. Залиште встановлений Bridge 100.3.1. Закрийте гру й перенесіть стару папку ядра з усіма тестовими сценами за межі `Mods`. Встановіть через Unity Mod Manager архів ядра з таблиці нижче.

- Від CW до OWC електрифіковано пряму гілку трикутника. На колії 2 провід суцільний. На A1L біля водонапірної башти опустіть струмоприймач за знаком і підніміть за наступним знаком після розриву.
- Відновлено IMW–FF і пасажирську B8L на IMW. Дільницю FF тепер живить GF. На карті межу живлення між IMW і GF позначено літерою **O**.
- Вставку **J** прибрано. Живлення HB триває до вставки **I** у напрямку шахт і до фізичного розриву перед парком GF.
- Скориговано знаки, відтяжки, опори й лапки на перегонах та станціях. На короткому мосту від FM до парку B FRC залишено чотири портали.

## Player downloads

| Asset | Purpose |
| --- | --- |
| `Derail-Valley-Catenary-DC-0.3.2.zip` | Required core network for the standard map |
| `Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip` | Optional vehicle controller and CCL interface, including the Ukrainian manual |
| `2WE3-Manual-UK.pdf` | RomanButsiy’s Ukrainian translation of Knsgf’s 2WE3 operating manual |
| `Catenary-DC-Network-Map-0.3.2-EN.pdf` | English map with the OWC track diagram |

Use Unity Mod Manager 0.27.3 or later. Close the game, back up settings, then move old core and review folders outside `Mods`. Loose `Scenery/scenery_*.json` files can override the new layout. Install the core ZIP. Install the bridge once if using one of the locomotives below. Knsgf’s original `Catenary-DC` and the bridge share a mod ID. Keep only the bridge with this network.

Check the core version in UMM or `build-info.json`. The packaged network reuses the tested 0.3.1 DLL, so its startup message still reads `0.3.0`. The bridge still lists 0.3.1 as its minimum core version.

Open **Ctrl+F10 → Catenary DC — 2WE3 and CCL vehicle bridge**. **Omnipresent electricity** supplies traction anywhere. **Supply voltage override** applies the vehicle’s nominal voltage on physical contact with a conductor. Both start off. Electricity consumption and career charges continue with either option enabled.

## Locomotives and dependencies

| Component | Player download |
| --- | --- |
| Custom Car Loader and its prerequisite | [CCL 3.1.12](https://github.com/derail-valley-modding/custom-car-loader/releases/download/v3.1.12/DVCustomCarLoader.zip) · [Language Helper 1.2.1](https://www.nexusmods.com/derailvalley/mods/823?tab=files) |
| 2WE3 sandbox or licensed career model | Choose [sandbox 2.3.11](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL.zip) or [career 2.4.2](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL-licence.zip). Career also requires [DV Custom Licenses 1.1.3](https://github.com/WhistleWiz/dv-custom-licenses/releases/download/v1.1.3/DVCustomLicenses.zip). |
| WE‑4U (EU07) | Install both `EU07` and `EU07Electrics`. Use [0.2.3 for regular play](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.2.3) or [0.3.2 for VR testing](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.3.2), plus [CCL-OCS 1.2.1](https://github.com/Knsgf/CCL-OCS/releases/download/v1.2.0/CatenaryForCCL.zip) and [DV Custom Licenses](https://github.com/WhistleWiz/dv-custom-licenses/releases/tag/v1.1.3). |

Knsgf publishes the CCL-OCS 1.2.1 player archive under tag `v1.2.0`. Use `CatenaryForCCL.zip`. For 2WE3, download only the chosen locomotive model from Knsgf when using this fork. See `INSTALL_UK.md` for Ukrainian instructions. [Original English manual](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3_manual.pdf)

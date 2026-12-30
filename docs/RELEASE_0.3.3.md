# Catenary DC 0.3.3 · Optional side conductor rails

**Already using 0.3.2 or SideRails R1? Update the core only.** Keep Vehicle Bridge 100.3.1, the locomotive models and your core `settings.json`.

## Choose where to keep side rails

If you drive the WE-4U and want a clearer view of the yards, open **Ctrl+F10 → Derail Valley Catenary DC**. Clear **Enable side conductor rails (1,100 V)** to remove all side rails. To change only one yard, leave the main switch enabled and uncheck that station.

| Station | Sections removed | Dedicated supports removed |
| --- | ---: | ---: |
| Steel Mill (SM) | 269 | 280 |
| Iron Mine East (IME) | 163 | 173 |
| Machine Factory (MF) | 613 | 326 |
| Goods Factory (GF) | 115 | 119 |

**Reload the world to apply your choices.** All boxes start checked on a fresh install. Turning the main switch off remembers the individual settings. To restore the full network, check all five boxes and reload.

The 2WE3 loses side pickup where rails are disabled. Tracks that relied solely on side rails have no substitute overhead. All 5,903 existing overhead sections remain, including the 1,100 V wire at Goods Factory and 750 V wire at Machine Factory. The 13 neutral sections and signed gaps keep their previous locations.

## Українською

Для оновлення з 0.3.2 або SideRails R1 заміни лише ядро. Збережи `settings.json` з папки ядра й поверни його після встановлення. Bridge 100.3.1 і моделі електровозів залиш без змін.

Відкрий **Ctrl+F10 → Derail Valley Catenary DC**. Щоб прибрати всі бічні рейки 1 100 В, зніми прапорець **Enable side conductor rails (1,100 V)**. Щоб прибрати їх лише на Steel Mill, залиш загальний прапорець і зніми **Steel Mill (SM)**. Так само можна окремо налаштувати IME, MF і GF.

**Перезавантаж світ.** Зникнуть рейки, їхні кінцеві секції та окремі кріплення. На цих ділянках бічний струмознімач 2WE3 більше не отримуватиме живлення від рейки. Верхня мережа для WE-4U залишиться без змін.

## Player downloads

| File | Use |
| --- | --- |
| `Derail-Valley-Catenary-DC-0.3.3.zip` | Install this core ZIP in Unity Mod Manager 0.27.3 or later. |
| `Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip` | Install once for the 2WE3 or WE-4U. |
| `2WE3-Manual-UK.pdf` | Ukrainian operating manual, also included in the Bridge ZIP. |
| `Catenary-DC-Network-Map-0.3.3-EN.png` and `.pdf` | Yellow check marks identify the four stations with optional side rails. |

Close the game. Back up `Mods/Derail-Valley-Catenary-DC/settings.json`, move the previous core folder outside `Mods` and install the new core ZIP. Restore the settings file before launching the game. Leave obsolete `Scenery/scenery_*.json` overrides outside the mod. Verify version **0.3.3** in Unity Mod Manager. The original Knsgf `Catenary-DC` and Vehicle Bridge share a mod ID. Keep only the Bridge with this fork.

## Locomotives and dependencies

| Component | Player download |
| --- | --- |
| Custom Car Loader and its prerequisite | [CCL 3.1.12](https://github.com/derail-valley-modding/custom-car-loader/releases/download/v3.1.12/DVCustomCarLoader.zip) · [Language Helper 1.2.1](https://www.nexusmods.com/derailvalley/mods/823?tab=files) |
| 2WE3 sandbox or licensed career model | Choose [sandbox 2.3.11](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL.zip) or [career 2.4.2](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL-licence.zip). Career also requires [DV Custom Licenses 1.1.3](https://github.com/WhistleWiz/dv-custom-licenses/releases/download/v1.1.3/DVCustomLicenses.zip). |
| WE‑4U (EU07) | Install both `EU07` and `EU07Electrics`. Use [0.2.3 for regular play](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.2.3) or [0.3.2 for VR testing](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.3.2), plus [CCL-OCS 1.2.1](https://github.com/Knsgf/CCL-OCS/releases/download/v1.2.0/CatenaryForCCL.zip) and [DV Custom Licenses](https://github.com/WhistleWiz/dv-custom-licenses/releases/tag/v1.1.3). |

Knsgf publishes the CCL-OCS 1.2.1 player archive under tag `v1.2.0`. Use `CatenaryForCCL.zip`. For 2WE3, download only the chosen locomotive model from Knsgf when using this fork. The release bundle includes `INSTALL_UK.md`. [Original English manual](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3_manual.pdf)

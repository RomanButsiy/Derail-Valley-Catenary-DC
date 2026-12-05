# Catenary DC 0.3.1 · Vehicle Bridge 100.3.1

This release includes the expanded Military Base layout and updates the optional vehicle bridge for Knsgf’s 2.9.2 controller and CCL-OCS 1.2.1. At Military Base, tracks B2–B5 use single 1500 V contact wire and both conductors terminate at the centre of the bunker canopy. The release uses the accepted MB Visual10 layout.

## Українською

Реліз містить фінальну мережу на військовій базі та оновлений bridge для 2WE3 і WE‑4U. У меню **Ctrl+F10** можна ввімкнути живлення по всій мапі або подати номінальну напругу за фізичного контакту з проводом. В обох режимах лічильники продовжують обліковувати електроенергію. Українське керівництво 2WE3 є в архіві bridge й окремим PDF.

## Player downloads

| Asset | Purpose |
| --- | --- |
| `Derail-Valley-Catenary-DC-0.3.1.zip` | Overhead and side-rail network for the standard map |
| `Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip` | 2WE3 controller, catenary interface for CCL vehicles, Ukrainian manual |
| `2WE3-Manual-UK.pdf` | RomanButsiy’s Ukrainian translation of Knsgf’s operating manual, without substantive changes |

Close the game, move any old bridge or original Knsgf `Catenary-DC` installation out of `Mods`, then install the core and optional bridge with Unity Mod Manager. Stock 2WE3 packages depend on the ID `Catenary-DC`. The bridge keeps that ID and uses a separate 100.x version series to distinguish it from the original 2.x network.

Open **Ctrl+F10 → Catenary DC — 2WE3 and CCL vehicle bridge**. **Omnipresent electricity** supplies traction anywhere, even away from a wire. **Supply voltage override** applies the vehicle’s nominal voltage when its collector makes physical contact. Both start off. Electricity consumption and career charges continue with either option enabled.

## Locomotives and dependencies

| Component | Player download |
| --- | --- |
| Custom Car Loader and its prerequisite | [CCL 3.1.12](https://github.com/derail-valley-modding/custom-car-loader/releases/download/v3.1.12/DVCustomCarLoader.zip) · [Language Helper 1.2.1](https://www.nexusmods.com/derailvalley/mods/823?tab=files) |
| 2WE3 sandbox or licensed career model | Choose [sandbox 2.3.11](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL.zip) or [career 2.4.2](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3CCL-licence.zip). Career also requires [DV Custom Licenses 1.1.3](https://github.com/WhistleWiz/dv-custom-licenses/releases/download/v1.1.3/DVCustomLicenses.zip). |
| WE‑4U (EU07) | Install both `EU07` and `EU07Electrics`. Use [0.2.3 for regular play](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.2.3) or [0.3.2 for VR testing](https://github.com/Comrad501/Dv-WE-4U/releases/tag/InDev-0.3.2), plus [CCL-OCS 1.2.1](https://github.com/Knsgf/CCL-OCS/releases/download/v1.2.0/CatenaryForCCL.zip) and [DV Custom Licenses](https://github.com/WhistleWiz/dv-custom-licenses/releases/tag/v1.1.3). |

Knsgf publishes the CCL-OCS 1.2.1 player archive under tag `v1.2.0`. Use `CatenaryForCCL.zip`. For 2WE3, download only the chosen locomotive model from Knsgf when using this fork. See `INSTALL_UK.md` for Ukrainian instructions. [Original English manual](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/download/v2.9.1/2WE3_manual.pdf)

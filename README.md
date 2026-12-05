# Derail Valley Catenary DC

A DC electrification mod for **Derail Valley**, based on Knsgf’s original work.
It adds overhead wires and powered side rails for compatible electric locomotives.

The expanded network includes **HB–CS–CMS–SM**, **HB–GF towards the mines**, and
**GF station with its connections towards SM and FF**, **CP approaches**, and
**IMW–MF**, including MF passenger, industrial and military I/O tracks. City West includes the passenger yard, yard C and the
A2/A3 service tracks, with neutral sections towards CP and SM. The FRC route
connects the Farm, the CP triangle and OR. At FRC, B1L has a signed wire gap
at the water tower, and the third through track has continuous 1500 V overhead.

At Goods Factory, passenger tracks C1–C3 and receiving tracks D2–D7 use GF1100 trolley. Both outer loading roads under the portal crane have GF1100 side rails. The GF1500 overhead reaches the western approach to the outer loading road. D1S stays unwired.

At City South, both passenger platform tracks and yard tracks B1 and B2 have
continuous 1500 V overhead through both throats. A1, A2 and B2 use double
contact wire. B1 and the passenger crossover use single contact wire. At the
footbridge the insulators support the messenger above each pair of contact wires.
The three underdeck hangers on A1, A2 and Harbor F1 use the same mounting
depth relative to their walkways. Their six unused horizontal insulators and
two side plates are omitted.

At Harbor, passenger tracks F1–F3 use 750 V trolley. The military approach triangle,
yard tracks B4–B8 and the outer loop use the HB1500 supply. B1–B3 are unwired.

At Military Base, tracks B2–B5 use 1500 V single contact wire. The overhead
ends at the center of the bunker entrance.

[**Download from Releases**](https://github.com/RomanButsiy/Derail-Valley-Catenary-DC/releases)

## Installation

Use Unity Mod Manager 0.27.3 or later. Close the game and move the original
`Catenary-DC` folder and any previous copy of the vehicle bridge outside `Mods`.
Install **Derail-Valley-Catenary-DC-0.3.1.zip** from the release assets.
The core alone provides the network.

## Electric locomotives

Install **Derail-Valley-Catenary-DC-2WE3-Bridge-100.3.1.zip** from the same
release for either locomotive. Both use Custom Car Loader and its prerequisites.

- **2WE3** uses Knsgf’s sandbox 2.3.11 or licensed 2.4.2 model. [2WE3 downloads](https://github.com/Knsgf/Derail_Valley_electric_concept/releases/tag/v2.9.1)
- **WE-4U (EU07)** uses both model folders and CCL-OCS 1.2.1. Choose 0.2.3 for regular play or 0.3.2 for VR testing. [WE-4U releases](https://github.com/Comrad501/Dv-WE-4U/releases) · [CCL-OCS player package](https://github.com/Knsgf/CCL-OCS/releases/download/v1.2.0/CatenaryForCCL.zip)

The bridge exposes **Omnipresent electricity** and **Supply voltage override** in Ctrl+F10. The first supplies power away from wires. The second requires physical contact and supplies the vehicle’s nominal voltage. Both preserve electricity charges.

[Release notes and dependencies](docs/RELEASE_0.3.1.md) · [Встановлення українською](docs/INSTALL_RELEASE_UK.md) · [Керівництво 2WE3 українською](docs/2WE3-Manual-UK.pdf)

## Compatibility

- Designed for the **standard Derail Valley map**.
- **Double-Tracked Valley is not supported.**
- Do not run the original author’s Catenary-DC alongside this mod and its bridge.
- VR and multiplayer have not been tested.

## Credits

Original electrification system, models and 2WE3 implementation by
[**Knsgf**](https://github.com/Knsgf/Derail_Valley_electric_concept).
Network expansion and this fork maintained by **RomanButsiy**.

See [NOTICE](NOTICE.md), [CC0](LICENSE_CC0.txt) and [MIT](LICENSE_MIT.txt).

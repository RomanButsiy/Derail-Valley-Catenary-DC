# Changelog

## 0.3.3 · Optional 1,100 V side conductor rails

- Added a master switch and individual controls for Steel Mill (SM), Iron Mine East (IME), Machine Factory (MF) and Goods Factory (GF). Open **Ctrl+F10 → Derail Valley Catenary DC** and reload the world after making changes.
- All side rails are enabled by default. The core saves the station choices, including when the master switch is off. Settings from 0.3.2 and SideRails R1 remain compatible.
- Disabling rails removes their electrical contact, end sections and dedicated supports. The full network has 1,160 side rail sections and 898 removable supports. All 5,903 overhead sections, platform arches and pantograph boards remain, including the shared signpost at GF.
- Marked the four stations on the [network map](docs/Catenary-DC-Network-Map-0.3.3-EN.pdf). Routes, overhead feeds and the 13 neutral sections are unchanged.
- Rebuilt the core as 0.3.3. The startup log now uses the version shown in Unity Mod Manager. Vehicle Bridge 100.3.1 and the locomotive models need no update.

[Release notes and downloads](docs/RELEASE_0.3.3.md)

## 0.3.2 · Vehicle Bridge 100.3.1 unchanged

### City West to Oil Well Central

- Electrified the direct CW–OWC leg of the wye, completing the connection to the existing Farm approach. Retained the CW–SM route and left the third leg unwired. The double contact wire overlaps the single wire on the straight before the turnout, with separate anchor sets.
- Added continuous SM1500 overhead on OWC through track 2 between B1O and B3O. On platform track A1L, a physical gap leaves the water tower clear. Signs in both directions mark where to lower and raise the pantograph.
- At the west turnout, routed the through wire from the gantry to A1L and the anchored wire to yard B. Gave track 2 its own registration arms on the east portal and the next cantilever, then anchored it on the existing mast. Adjusted the neighbouring B1O, B3O and B5 fittings.
- Moved two anchor assemblies to the opposite side of the track. The west assembly also moved 5 m towards CW and the one by the east cabinet moved 8 m towards OWC. Removed three bare masts by the fuel pumps. Station lighting and portals stayed in place.

### Iron Mine West, Food Factory and Goods Factory

- Restored IMW–FF using [Knsgf’s network](https://github.com/Knsgf/Derail_Valley_electric_concept/tree/6bd2a779fade926a93713de59e1498b572fbb5e6), including passenger track B8L and shorter tunnel spans. Corrected span lengths on gradients. The direct IMW–CP branch remains unwired.
- Moved the two IMW entry anchors and stays 1 m to the right to clear the signal. Replaced the two closely spaced east portals with a single gantry and independent wire supports.
- Retired FF1500. GF1500 now supplies Food Factory, the line towards Oil Refinery and the approach to neutral section **O** on IMW–FF. IMW1500 supplies the other side of O. The physical water gap near FF remains separate.

### Harbor approaches and neutral sections

- Removed neutral section **J**, its six signs and four remaining anchor assemblies. Replaced the overlaps with continuous overhead and moved nine masts to the side opposite the platform.
- Extended HB1500 through former J up to **I** towards CME/IME and up to the physical wire gap before GF station. The mine feed beyond I, GF1100 in the yard and GF1500 towards Steel Mill remain in service.
- Corrected the wire position on the curve before the GF junction and moved two separate HB–GF terminations to the next supports. Both wires at the HB–CS / HB–SM river junction now have individual arms on a shared mast.
- Centred the neutral-section signs on SM–CMS and HB–CMS. Moved the opposing sign pair on the City South approach towards Harbor to the next mast.

### Wire supports

- Fitted shorter cantilevers at 178 intercity supports and moved 12 supports across the track. Reversed six arms on the restored IMW–FF line. Adjusted anchor clearances near GF and the HB–CMS changeover.
- Checked the direction of 1,962 cantilevers in 24 layouts against both adjacent spans. Corrected 40 registration arms, particularly at overlaps, neutral sections and the City South approach.
- Added a second registration arm at two overlaps on the Steel Mill loop. Reduced the portals from eight to four on the short bridge from Farm into Forest Central yard B and adjusted two of the remaining positions on the curve.

### Release files

- Updated 33 of 57 layouts. The network grew from 19,088 to 20,056 objects and from 6,736 to 7,063 conductor spans. There are now 15 substations. Side-rail geometry is unchanged.
- Added an English map with all 13 active neutral sections and an OWC inset. O identifies the restored IMW–FF separation. C and J remain unused.
- Retained the tested core DLL, equipment models and Vehicle Bridge 100.3.1. The bridge still accepts core 0.3.1 or later. Packaging now selects release notes by core version and checks that minimum separately from the installed version. Fresh source builds read the startup version from UMM.

[Release notes and downloads](docs/RELEASE_0.3.2.md)

## 0.3.1 · Bridge 100.3.1

- Packaged the accepted MB Visual10 network and updated the optional bridge to Knsgf’s public 2.9.2 controller.
- Added the two paid-power options for 2WE3 and the CCL-OCS 1.2.1 power bus. Each vehicle uses its own nominal voltage.
- Added the Ukrainian 2WE3 operating manual and refreshed locomotive downloads. [Release details](docs/RELEASE_0.3.1.md)

### Network included in 0.3.1

- Complete the GF passenger yard and D2–D7 with GF1100 trolley. Pair masts between adjacent D tracks and keep D1S clear. Extend the GF1500 approach to the opposite crane road and provide GF1100 side pickup under the crane.
- Mount the GF1100 and GF1500 terminals on the same west approach mast with one guy. Align the D4 wire between its clamps at the warning sign and preserve the low profile over the road crossing.
- Correct the direction of the steady arms on the GF triangle and approaches, including fixed-end overlaps and neutral sections.

- Fit the underdeck-only insulator to City South A1/A2 and Harbor F1. Lower the City South mounts and the messenger at the two crossings by 0.13145 m to match the Harbor mounting depth. Keep the double contact strands at their accepted height.

- Electrify City South passenger A1 and yard tracks B1/B2 on CMS1500. A1, A2 and B2 use double contact wire. B1 and the passenger crossover use single wire. The western main runs onto A1. The A2 run-off terminates on the left, and the crossover anchors to the existing exit-signal mast without ground stays.
- Restore the original A1/A2 platform wire profile. At each footbridge assembly the messenger sits on three insulator plates and both contact strands run below. Set the twelve platform mast tops to the ordinary cantilever clearance. Join the two A2 approach spans at the existing curved-track mast west of the platform.
- Move the B1 mast and guy foundations clear of the turnout and lever.
- Replace the eastern portal with a one-column half-gantry carrying two separate registrations. Remove the intermediate mast and terminate the two facing anchor spans on their nearer masts, using a short-span variant with the stock fixed end.

- Reroute the five paired registrations at the Harbor military yard turnouts where the arms formed a bow tie. The wires approach side by side. After the two clamps the terminating wire crosses the through wire once on its way to the anchor. Each arm opposes its wire's lateral pull.
- Restore the northern triangle entrance guy and counterweight to their former shaft. The compact portal's single and double registrations attach to opposite columns. Both single-wire registrations on the slim portal at the outer loop exit now use its own arm family.
- Refit the western triangle portal and its narrower neighbour to clear the registration-arm insulators. The yard entrance terminations use separate masts on either side of the turnout.
- Replace the first cantilever mast at the military office gate with an 8.2 m portal. Both wires run directly from this portal to the existing third mast, and the intermediate mast is removed.
- Center the final military headshunt mast 2.2 m behind the buffer stop, using the park C siding-anchor arrangement. A single 43.4 m span reaches the mast. The outer return wire keeps its separate receiver on the quay.
- Give each converging HB1500 contact wire its own registration arm at both Harbor military yard throats and at the southern merge of the approach triangle.
- Electrify the Harbor military yard approach triangle, B4 through B8 and their outer loop with single-contact-wire 1500 V catenary. B1 through B3 stay unwired.
- Move the western F1 portal behind signal D12 to clear its signal head.
- Electrify Harbor passenger tracks F1-LP, F2-LP and F3-SP with HB750 trolley. On the western approach, a neutral-begin board faces each direction at the HB1500/HB750 changeover. F1 carries the wire under its footbridge. On F2 and F3, lower and raise boards mark a wire-free passage under the lower footbridge. The two tracks share an anchor mast on each side. Platform arches follow the canopy beams.
- Feed the former FRC network from IMW1500. Replace neutral section C on the FRC approach to the CP triangle with continuous overhead. The Farm and OR approaches still have neutral sections, and FRC B1L retains its signed water-tower gap.
- Integrate Knsgf's v2.9.0 FF passenger yard, including B1-LP, B2-LP, B3-SP, B4-SP and B5-SP, and the corresponding slim-gantry registration arms.
- Verify SM track B1O against the published v2.9.0 scenery. All 927 objects in the SM station layout already match.

## 0.3.0

### Vehicle compatibility

- Build the 2WE3 bridge from Knsgf's v2.8.0 (`03d9de6`). Preserve its instrument response, field weakening and synchronous traction circuit updates.
- Support both published 2WE3 model variants (2.3.9 sandbox and 2.4.0 with licence).
- Expose this network to the stock CatenaryForCCL pantograph used by WE-4U InDev-0.3.1. Its controller and both WE-4U packages stay separately installable.
- Ship a matched core and vehicle bridge. Replace the previous bridge folder when upgrading.

### FRC

- Bundle the four accepted FRC Visual2 layouts for the Farm, FRC, the CP triangle and the OR connection.
- Electrify B1L and the third through track at FRC. B1L has a signed 49 m gap between anchor masts at the water tower.
- Check the shared CP approach against both its current FRC layout and its accepted CW predecessor.

### City West

- Bundle the six accepted CW Visual7 layouts, including the 750 V yards and service tracks, both neutral sections and the SM approach.
- Preserve the accepted passenger-yard height profile, low urban crossings and transitions at the arch. The two service tracks share one mast beside the cabinets.

### Accepted IMW–MF / save reload fix

- Integrate the twelve user-accepted Visual8 layouts without regenerating geometry.
- Keep FF–OR, remove the agreed IMW/CP branches, and add the IMW–MF 1500 V route.
- MF passenger and military I/O use 750 V trolley; industrial B/C use 1100 V side rails.
- Preserve accepted wire transitions, anchoring, rail alignment, signs and crossings.
- Check Unity object lifetime before accessing the active camera or player transform.
- Bind each player tracker to its own world; stop/unsubscribe it on unload, including
  when Unity has already destroyed its host, and reject stale simulation callbacks.
- Add executable player-tracking regression tests and exact accepted-payload checks.
- A fresh Unity export and core build are required; game reload testing remains pending.

## 0.2.0 — 2WE3 bridge e0b78cb / release tooling

- Pin optional bridge generation to author commit e0b78cb with 49 checked inputs.
- Preserve upstream gauges, resets, circuit/traction updates and delta-time handling.
- Keep the old simulate-argument correction only for the explicit 4d1a6a6 profile.
- Require SDK 10+ for C# 14; retain net48 and the separate controller-only design.
- Package bridge 0.2.0 with the exact core DLL hash and redact local source paths.
- Add paired Release ZIP packaging, hash checks and Ukrainian release/install guides.
- Accepted network geometry and core runtime are unchanged by this bridge update.
- Source preparation and packaging tests pass; Windows/Unity/game validation is pending.

## Scenery — GF station / 6 m Visual 2

- Integrated the accepted GF station, side rails and GF1100 supply.
- Preserved accepted 6 m route profiles, tunnel transitions and 161 frame-pole lifts.
- Integrated relocated N01, GF1500 feed towards FF and agreed deelectrification.
- Split station scenery into route/station/neutral assets: 48 layouts, 14,545 objects.
- Added exact overlay reconstruction checks and current release provenance.
- Requires a fresh Unity OCS export and local game retest; runtime code is unchanged.

## 0.1.0 — foundation / source-test candidate

- Extracted catenary-only runtime and Unity project from supplied `4d1a6a6`.
- Removed locomotive implementation/assets, CCL editor tooling, motor tests,
  obsolete packaging paths and original auto-updater metadata.
- Added independent assembly/UMM identity with a whitelist for legacy JSON labels.
- Preserved author's catenary assets and 31 reference layouts byte-for-byte.
- Added profile-based per-file selection/replacement and separate Debug workspace.
- Carried forward Release template/marker fixes; corrected source-distance math,
  per-world breaker lifecycle, limit serialization and reload cleanup.
- Added source-checked Unity export/build scripts, offline checks and pending
  production-logic C# tests.
- Added an optional local-only 2WE3 controller migration tool; no locomotive
  implementation is shipped in the core source/build.
- Recorded HB–CS–CMS–junction south of SM as the first **planned**, mainline-only
  corridor. No new route geometry is part of this version.

This version has not yet been built in Unity/Windows or tested in game.

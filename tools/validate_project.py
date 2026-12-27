#!/usr/bin/env python3
"""Offline source/data checks. NOT a C# compiler, Unity export or game test.
Standard library only. Run from any directory. --upstream enables byte comparison
and optional adapter preparation against the supplied author's source snapshot.
"""
from __future__ import annotations
import argparse
import collections
import csv
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]


def source_files(root):
    excluded = {root / name for name in (
        '.git', '.vs', '.idea', 'artifacts', 'build', 'dist',
        'unity_project/Library', 'unity_project/Temp', 'unity_project/Logs',
        'unity_project/Obj', 'unity_project/UserSettings',
        'unity_project/Assets/AssetBundles', 'unity_project/Assets/AssetBundles.meta',
    )}
    for folder, dirs, names in os.walk(root):
        folder = Path(folder)
        parts = folder.relative_to(root).parts
        local_outputs = {'bin', 'obj'} if parts and parts[0] in {'src', 'tests', 'compat'} else set()
        dirs[:] = [d for d in dirs if d not in local_outputs and folder / d not in excluded]
        for name in names:
            path = folder / name
            if path not in excluded and path.is_file():
                yield path


def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def literal_balance(text):
    # Lexical sanity only; intentionally not advertised as syntax compilation.
    text=re.sub(r'@"(?:""|[^"])*"|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*.*?\*/',' ',text,flags=re.S)
    stack=[];close={')':'(',']':'[','}':'{'}
    for c in text:
        if c in '([{': stack.append(c)
        elif c in close:
            if not stack or stack.pop()!=close[c]:return False
    return not stack

def run(upstream=None):
    checks = []

    def check(ok, label, detail=None):
        checks.append({'check': label, 'pass': bool(ok), 'detail': detail})
        print(('PASS ' if ok else 'FAIL ') + label)

    source=ROOT/'src/CatenaryDC'; assets=ROOT/'unity_project/Assets'; cat=assets/'Catenary'
    files = list(source_files(ROOT))
    provenance=load(ROOT/'audit/upstream.json'); original=provenance['source_files']
    info=load(ROOT/'info.json'); project=ET.parse(source/'CatenaryDC.csproj')
    check(provenance['zip_commit_comment']=='4d1a6a691415b6f08f9a76fbafdc8357485e277a','Pinned uploaded upstream snapshot')
    check(info['Id']=='DerailValleyCatenaryDC' and info['AssemblyName']=='CatenaryDC.dll' and info['EntryMethod']=='CatenaryDC.Main.Load','Independent UMM/assembly identity')
    check(not info.get('Repository'),'No upstream auto-updater URL inherited')
    check(project.findtext('./PropertyGroup/TargetFramework')=='net48','Game target remains .NET Framework 4.8')
    check(not project.findall('.//Target[@Name="PostBuild"]'),'No legacy post-build install/packaging hook')
    refs=project.findall('.//Reference')
    check(all('$(GameManagedPath)' in (r.findtext('HintPath') or '') for r in refs),'All core game references are configurable, not author E: paths',len(refs))
    check(all(r.findtext('Private')=='false' for r in refs),'No game reference marked CopyLocal')
    cs=[p for p in files if p.suffix == '.cs' and source in p.parents]
    all_cs='\n'.join(p.read_text(encoding='utf-8-sig') for p in cs)
    check(not any((ROOT/p).exists() for p in ['WE6SIM','we6.blend','Tests/TM_rig.cs','unity_project/Assets/_CCL_CARS','unity_project/Assets/CarCreator']),'Locomotive project, CCL tools/models and traction tests removed')
    check(not any((source/p).exists() for p in ['devices','unit_A','unit_B','circuit']),'Core has no locomotive implementation directories')
    check(not re.search(r'^using\s+(?:electric_sim|LocoSim)',all_cs,re.M),'Core has no old engine or locomotive namespace imports')
    check('car_spawn_handler.simulate_all_units' not in all_cs and 'diagnostics?.Value' not in all_cs,'No locomotive ticking or telemetry in core')
    check(all(literal_balance(p.read_text(encoding='utf-8-sig')) for p in cs),'C# lexical brace/quote sanity (NOT compilation)')
    preprocessor=[]
    for p in cs:
        stack=[]
        for ln in p.read_text().splitlines():
            if re.match(r'\s*#if\b',ln):stack.append(ln)
            elif re.match(r'\s*#endif\b',ln):
                if not stack:preprocessor.append(str(p));break
                stack.pop()
        if stack:preprocessor.append(str(p))
    check(not preprocessor,'Balanced conditional compilation blocks',preprocessor)
    phase1=load(ROOT/'audit/phase1_hb_cs_cms_sm.json')
    additions={f['path'] for f in phase1['scenery_files']}
    additions|={p+'.meta' for p in list(additions)}
    import verify_network_release
    phase2=load(ROOT/'audit/phase2_gf.json')
    release=load(ROOT/'audit/network_6m.json')
    scenery_dir=cat/'Scenery'
    gf_additions={(scenery_dir/(n+suffix)).relative_to(ROOT).as_posix()
                  for n in phase2['added_assets'] for suffix in ('','.meta')}
    revisions={(scenery_dir/n).relative_to(ROOT).as_posix() for n in phase2['revised_assets']}
    additions |= gf_additions
    additions |= {(scenery_dir/(n+suffix)).relative_to(ROOT).as_posix()
                  for n in release['added_assets'] for suffix in ('','.meta')}
    revisions |= {(scenery_dir/n).relative_to(ROOT).as_posix() for n in release['revised_assets']}
    imported = release['imw_refeed']['upstream_files_sha256']
    additions.update(name for name in imported if name not in original)
    revisions.update(imported.keys() & original.keys())
    # GF and MB each add a local registration jaw after the imported arm rows.
    arm_catalog = (cat/'cantilevers.csv').relative_to(ROOT).as_posix()
    def prefix_digest(path, appended_rows):
        lines = path.read_bytes().splitlines(keepends=True)
        return hashlib.sha256(b''.join(lines[:-appended_rows])).hexdigest()
    # FF is still the pinned upstream yard with a subsequent DC supply change.
    # Check the original import against the byte-exact predecessor and the
    # working copy against the current manifest in verify_network_release.
    def imported_digest(name):
        if name == arm_catalog:
            return prefix_digest(ROOT/name, 2)
        if name == 'unity_project/Assets/Catenary/Scenery/scenery_FF.json':
            return release['owc_review3']['previous_layouts_sha256']['scenery_FF.json']
        return sha(ROOT/name)
    changed = [name for name, digest in imported.items() if not (ROOT/name).is_file()
               or imported_digest(name) != digest]
    check(not changed, 'Station layouts and imported gantry assets and catalog prefixes match the pinned upstream', changed)
    gantry_catalog = (cat/'gantries.csv').relative_to(ROOT).as_posix()
    revisions.update([arm_catalog, gantry_catalog])
    check(prefix_digest(ROOT/gantry_catalog, 1) == original[gantry_catalog],
          'Original gantry definitions precede the GF half-portal variant')
    for obj, prefab in [('Mesh/Gantries/yard_registration_jaw.obj', 'Gantries/YardRegistrationJaw.prefab'),
                        ('Mesh/Gantries/gantry_shared_registration_jaw.obj', 'Gantries/GantrySharedRegistrationJaw.prefab'),
                        ('Mesh/Trolley/yard_fixed_insulator.obj', 'Trolley/YardFixedInsulator.prefab'),
                        ('Mesh/Wires/wire_single_canopy_end.obj', 'Wires/WireSingleCanopyEnd.prefab'),
                        ('Mesh/bunker_canopy_lug.obj', 'PolesAndCantilevers/BunkerCanopyLug.prefab')]:
        for name in [obj, prefab]:
            path = (cat/name).relative_to(ROOT).as_posix()
            additions.update((path, path+'.meta'))
    anchor_models = [
        ('WireSingleQuayEnd', 'wire_single_quay_end', 'end_anchor_single_quay', 'end_anchor_single'),
        ('WireSingleQuayReturn', 'wire_single_quay_return', 'end_anchor_single_quay_return', 'end_anchor_single'),
        ('WireDualTrimmedEnd', 'wire_dual_trimmed_end', 'end_anchor_dual_trimmed', 'end_anchor_dual'),
    ]
    bridge_wire = ('WireDualUnderdeck', 'wire_dual_underdeck', 'plain_dual_underdeck', 'plain_dual')
    wire_additions = [*anchor_models, bridge_wire]
    for prefab, mesh, _, _ in wire_additions:
        for asset in (cat/'Wires'/(prefab+'.prefab'), cat/'Mesh/Wires'/(mesh+'.obj')):
            relative = asset.relative_to(ROOT).as_posix()
            additions.update([relative, relative+'.meta'])
    wire_catalog = (cat/'wires.csv').relative_to(ROOT).as_posix()
    revisions.add(wire_catalog)
    catalog_lines = (ROOT/wire_catalog).read_bytes().splitlines(keepends=True)
    original_catalog = b''.join(catalog_lines[:-(len(wire_additions)+2)])
    check(hashlib.sha256(original_catalog).hexdigest() == original[wire_catalog],
          'Original wire catalog preserved byte-for-byte before the anchor and footbridge additions')
    for asset in (cat/'Platforms/PedestrianBridgeInsulatorsUnderdeck.prefab',
                  cat/'Mesh/Platforms/bridge_insulators_underdeck.obj'):
        relative = asset.relative_to(ROOT).as_posix()
        additions.update([relative, relative+'.meta'])
    guy_catalog = (cat/'miscellaneous.csv').relative_to(ROOT).as_posix()
    revisions.add(guy_catalog)
    guy_assets = release['gf_visual16']['single_guy_assets']
    additions.update((cat / name).relative_to(ROOT).as_posix() for name in guy_assets if name != 'miscellaneous.csv')
    check(prefix_digest(ROOT / guy_catalog, 2) == original[guy_catalog]
          and all((prefix_digest(cat/name, 1) if name == 'miscellaneous.csv' else sha(cat/name)) == digest
                  for name, digest in guy_assets.items()),
          'Single guy and its catalog entry match the reviewed mesh, with all original entries preserved')
    pole_catalog = (cat/'poles.csv').relative_to(ROOT).as_posix()
    revisions.add(pole_catalog)
    pole_lines = (ROOT/pole_catalog).read_bytes().splitlines(keepends=True)
    check(hashlib.sha256(b''.join(pole_lines[:-2])).hexdigest() == original[pole_catalog],
          'Original pole catalog preserved before the local footbridge variant')
    current = {p.relative_to(ROOT).as_posix(): p for p in files if cat in p.parents}
    prefix = cat.relative_to(ROOT).as_posix() + '/'
    missing_assets = sorted(name for name in original if name.startswith(prefix) and name not in current)
    check(not missing_assets, 'Every original catenary asset and meta file is still present', missing_assets)
    retained = [p for name, p in current.items() if name not in additions and name not in revisions]
    release_result=verify_network_release.verify(ROOT)
    check(release_result['passed'],'Current network and historical accepted layouts verified',release_result)
    check(current.keys() - original.keys() == additions, 'Only declared network assets added')
    check(all(original.get(p.relative_to(ROOT).as_posix())==sha(p) for p in retained),'All retained catenary assets/meta files byte-identical to upload',len(retained))
    check(all(original.get(name)==sha(ROOT/name) for name in ['LICENSE_CC0.txt','LICENSE_MIT.txt']),'Both upstream license texts preserved byte-for-byte')
    check((ROOT/'NOTICE.md').is_file(),'Attribution and scope notice included')
    guids={}; duplicates=[]
    for p in files:
        if p.suffix != '.meta' or assets not in p.parents:continue
        m=re.search(r'^guid:\s*([0-9a-f]{32})\s*$',p.read_text(errors='replace'),re.M)
        if m:
            if m[1] in guids:duplicates.append(m[1])
            guids[m[1]]=p
    unresolved=[]
    settings = assets.parent / 'ProjectSettings'
    for p in files:
        if p.suffix not in {'.prefab','.mat','.asset','.meta','.unity'}:continue
        if assets not in p.parents and settings not in p.parents:continue
        for g in re.findall(r'guid:\s*([0-9a-f]{32})',p.read_text(errors='replace')):
            if g.startswith('0000000000000000'):continue
            if g not in guids:unresolved.append((p.relative_to(ROOT).as_posix(),g))
    check(not duplicates,'Unique retained Unity GUIDs',duplicates)
    check(not unresolved,'Unity YAML references resolve inside retained assets or built-ins',unresolved)
    check('m_Scenes: []' in (ROOT/'unity_project/ProjectSettings/EditorBuildSettings.asset').read_text(),'Removed locomotive scenes from Unity build list')
    check('2019.4.41f2' in (ROOT/'unity_project/ProjectSettings/ProjectVersion.txt').read_text(),'Pinned supplied Unity Editor version')
    tables={}
    for name in ['poles','wires','cantilevers','gantries','side_poles','miscellaneous']:
        with (cat/(name+'.csv')).open(encoding='utf-8-sig', newline='') as table:
            tables[name] = list(csv.DictReader(table))
        check(len(tables[name])>0 and all(None not in r and None not in r.values() for r in tables[name]),'CSV schema '+name,len(tables[name]))
    missing=[]
    for name,rows in tables.items():
        for row in rows:
            for col in ['Asset','FixedPartAsset']:
                if row.get(col) and not (cat/(row[col]+'.prefab')).is_file():missing.append((name,row[col]))
    check(not missing,'CSV prefab assets all present',missing)
    stock_bridge = next(row for row in tables['poles'] if row['Template'] == 'PedestrianBridgeInsulators')
    check(tables['poles'][-2] == dict(stock_bridge, Kind='underdeck', Template='PedestrianBridgeInsulatorsUnderdeck',
                                      Asset='Platforms/PedestrianBridgeInsulatorsUnderdeck'),
          'Underdeck footbridge uses the original placement and registration properties')
    wire_types = {row['Type']: row for row in tables['wires']}
    expected_wires = [dict(wire_types[stock], Type=kind, Template=prefab, Asset='Wires/'+prefab)
                        for prefab, _, kind, stock in wire_additions]
    check(tables['wires'][-(len(wire_additions)+2):-2] == expected_wires,
          'Quay, short anchor and underdeck spans preserve their matching stock electrical properties')
    check(tables['wires'][-2] == dict(wire_types['trolley_anchor'], Type='end_anchor_gf1100',
          Template='YardContactWire', Asset=wire_types['trolley']['Asset'], DefaultLength='44',
          FixedPart='YardFixedInsulator', FixedPartAsset='Trolley/YardFixedInsulator', FixedPartLength='4'),
          'GF terminal keeps the trolley electrical values and a four-metre fixed end')
    check(tables['wires'][-1] == dict(wire_types['wall_anchor_single'], Type='wall_anchor_canopy_single',
          Template='WireSingleCanopyEnd', Asset='Wires/WireSingleCanopyEnd')
          and tables['miscellaneous'][-1] == {'Template':'BunkerCanopyLug','Asset':'PolesAndCantilevers/BunkerCanopyLug'},
          'MB centered bunker termination uses a concrete mount and the stock single-wire electrical properties')
    stock_pole = next(r for r in tables['poles'] if r['Template']=='Pole')
    stock_gantry = next(r for r in tables['gantries'] if r['Template']=='Gantry1HalfTracks')
    check(tables['poles'][-1] == dict(stock_pole, Template='YardAnchorPole', Kind='separate_foot', FoundationTemplate='')
          and tables['gantries'][-1] == dict(stock_gantry, Template='YardHalfGantry', Kind='slim_separate_foot',
                                             FarSidePoleKind='separate_foot'),
          'GF receiver and half portal use the stock shaft with independently placed foundations')
    check(tables['cantilevers'][-2] == {'Template':'YardRegistrationJaw','Asset':'Gantries/YardRegistrationJaw',
          'SteadyArmType':'yard_jaw','CantileverType':'Middle','DualWire':'False','WireOffset':'0'},
          'GF auxiliary jaw is a separate single-wire registration')
    check(tables['cantilevers'][-1] == {'Template':'GantrySharedRegistrationJaw',
          'Asset':'Gantries/GantrySharedRegistrationJaw','SteadyArmType':'gantry_shared_jaw',
          'CantileverType':'Middle','DualWire':'False','WireOffset':'0'},
          'MB auxiliary jaw attaches a second single wire to the slim gantry tube')
    check({'plain_half1_single','plain_half2_single','wall_anchor_half_single'}<={x['Type'] for x in tables['wires']},'New half-section families retained')
    check(any(x['SteadyArmType']=='intermediate' for x in tables['cantilevers']),'Special intermediate steady-arm assets retained')
    layouts=sorted((cat/'Scenery').glob('*.json')); objects=[]; malformed=[]
    prefix='electric_sim.catenary.overhead_equipment+'
    allowed={'wire','pole','cantilever','gantry','substation','side_rail_pole','miscellaneous_object'}
    for path in layouts:
        for index,obj in enumerate(load(path)):
            t=obj.get('$type','');kind=t.split('+')[-1].split(',')[0]
            if not t.startswith(prefix) or kind not in allowed:malformed.append((path.name,index,t))
            objects.append((path.name,index,kind,obj))
    check(len(layouts)==release['total_layouts'],'All accepted network scenery files present',len(layouts))
    check(not malformed,'Only known legacy scenery types in reference layouts',malformed)
    definitions=collections.Counter(o['map_location'] for _,_,k,o in objects if k=='substation')
    check(all(n==1 for n in definitions.values()),'Unique source identifiers',dict(definitions))
    wires=[o for _,_,k,o in objects if k=='wire']; unknown=sorted({o['substation'] for o in wires}-set(definitions)-{'NEUTRAL'})
    check(not unknown,'Every reference wire supply exists',unknown)
    check(all(math.isfinite(o['length']) and 0<o['length']<=2000 and math.isfinite(o['previous_pole_vertical_offset']) for o in wires),'Reference wire lengths/heights pass new input guards')
    fixed={r['Type']:float(r['FixedPartLength']) for r in tables['wires']}
    check(all(o['length']>fixed.get(o['wire_type'],0) for o in wires),'Anchor models fit their serialized span length')
    enums={'wire':('wire_type',{r['Type'] for r in tables['wires']}),'pole':('pole_type',{r['Placement'] for r in tables['poles']}),'side_rail_pole':('kind',{r['Kind'] for r in tables['side_poles']}),'miscellaneous_object':('template_name',{r['Template'] for r in tables['miscellaneous']}|{'GantryArrow'})}
    for kind,(field,values) in enums.items():
        bad=[(f,i,o.get(field)) for f,i,k,o in objects if k==kind and o.get(field) not in values]
        if kind=='side_rail_pole':
            bad=[(f,i,o.get('kind')) for f,i,k,o in objects if k==kind and o.get('kind','SideRail') not in values]
        check(not bad,'Scenery type references: '+kind,bad[:5])
    combos={(r['SteadyArmType'],r['CantileverType'],r['DualWire'].lower()=='true') for r in tables['cantilevers']}
    bad=[(f,i) for f,i,k,o in objects if k=='cantilever' and (o.get('steady_arm_type'),o.get('cantilever_type'),o.get('dual_wire',False)) not in combos]
    check(not bad,'All retained cantilever model combinations exist',bad[:10])
    profile=load(ROOT/'config/network.json')
    check(profile['included_scenery'] is None and profile['name']=='hb-cs-cms-sm','Default profile loads the full accepted network')
    check(not list((ROOT/'Scenery').glob('*.json')),'No hidden route/override installed by default')
    plan=load(ROOT/'plans/phase1_hb_cs_cms.json')
    check(plan['status']=='user_accepted' and plan['geometry_present'] and plan['station_yards'] is False,'Phase 1 accepted; station yard expansion excluded')
    wire=(source/'catenary/wire.cs').read_text(); sub=(source/'catenary/substation.cs').read_text(); engine=(source/'catenary/overhead_equipment.cs').read_text()
    check('#else\n            return _wire_sections[wire_type].template;\n#endif' in wire,'Release get_template fallback retained (CS0571)')
    check('? "ShortWireMarker"' in wire,'Newest supplied Debug short-wire behavior retained')
    check('public override bool reveal()' in sub and '#else\n            return false;\n#endif' in sub,'Release hides substation marker, not its power state')
    check('ElectricalMath.Distance' in sub and 'dz * dz' in (source/'Power/ElectricalMath.cs').read_text(),'Voltage distance accounts for Z squared')
    check('this.maximum_load = maximum_load;' in sub,'Serialization retains nominal load limit (no multiplier compounding)')
    check('Task.Delay' not in sub and 'SubstationState' in sub,'Core breaker restoration is per-world main-thread state')
    check('CatenaryApi.RaiseSimulationStep();' in (source/'catenary/OCS_ticker.cs').read_text(),'Vehicle-neutral pre-substation simulation event')
    binder=(source/'Serialization/SceneryBinder.cs').read_text()
    check('SerializationBinder = new SceneryBinder()' in binder and 'Unsupported scenery class' in binder,'Restrictive legacy JSON type migration binder')
    check('dispose(saveEditor: false)' in engine and '_loaded_bundles.Add(catenary_assets)' in engine,'Partial initialization rollback owns loaded bundles')
    check('WorldMoved -= old.floating_origin_shift' in engine and '_system = null' in engine,'World teardown clears origin listener and singleton')
    check('all_wires.Max(w => w.length)' in engine,'Contact search radius includes the longest serialized span')
    check('GameObject.Destroy(_monitor)' in (source/'catenary_editor/mow_follower.cs').read_text(),'Debug monitor removed when editor vehicle is disposed')
    check('tunnel_ranges.Count > 0' in (source/'catenary/edit_support.cs').read_text(),'Empty tunnel range diagnostic guarded')
    export=(assets/'Editor/CatenaryBundleBuild.cs').read_text()
    check('string[] names = { "catenary", "catenary_parts" }' in export and 'GetAssetPathsFromAssetBundle' in export,'Unity exporter explicitly builds only two catenary bundles')
    check('catenarydc-export.json' in export and 'SHA256.Create' in export,'Unity exporter creates source/bundle hash receipt')
    build=(ROOT/'tools/Build.ps1').read_text()
    check('Compare-Object' in build and 'source_files' in build and 'Sha $full' in build,'Build checks both content hashes and additions/deletions after export')
    check('ready-to-install' in build and 'OutputDirectory must be OUTSIDE' in build and 'No automatic installation' in build,'Build stages outside game; does not deploy')
    check('File]::Replace' not in build,'No problematic installer File.Replace/$null path in build script')
    binaries = sorted(p.relative_to(ROOT).as_posix() for p in files if p.suffix.lower() in {'.dll', '.pdb', '.exe'})
    check(not binaries, 'No game DLLs or generated binaries in source tree', binaries)
    check('geometry_present' in (ROOT/'plans/phase1_hb_cs_cms.json').read_text(),'Plan and runtime payload are separate')
    if upstream:
        upstream=upstream.resolve()
        check(all(sha(upstream/p.relative_to(ROOT))==sha(p) for p in retained),'Direct input-directory comparison: catenary assets unchanged')
        spec=importlib.util.spec_from_file_location('bridge_prepare',ROOT/'tools/prepare_legacy_bridge.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as temp:
            out=Path(temp)/'controller'; report=mod.prepare(upstream,out,Path(temp)/'CatenaryDC.dll', upstream_revision='4d1a6a6')
            check(report['contact_queries_redirected']==2,'Optional bridge: both collector queries migrated')
            check(not (out/'catenary').exists() and not (out/'catenary_editor').exists(),'Optional bridge contains no second network/editor engine')
            text='\n'.join(p.read_text(encoding='utf-8-sig') for p in out.rglob('*.cs'))
            check('overhead_equipment.system.' not in text and 'overhead_equipment.set_up(' not in text,
                  'Optional bridge has no old OCS calls')
            spawn=(out/'car_spawn_handler.cs').read_text()
            check('CatenaryApi.SimulationStep += simulate_all_units' in spawn and 'CatenaryApi.SimulationStep -= simulate_all_units' in spawn,'Optional bridge subscribes/unsubscribes single core tick')
            binfo=load(out/'info.json')
            check(binfo['Id']=='Catenary-DC' and binfo['Requirements']==['DerailValleyCatenaryDC-'+mod.MIN_CORE_VERSION]
                  and tuple(map(int, info['Version'].split('.'))) >= tuple(map(int, mod.MIN_CORE_VERSION.split('.'))),'Optional controller preserves the CCL pack dependency ID')
            check(all(literal_balance(p.read_text(encoding='utf-8-sig')) for p in out.rglob('*.cs')),'Prepared adapter lexical sanity (NOT compilation)')
            unchanged=all(sha(upstream/k)==v for k,v in report['verified_files'].items())
            check(unchanged,'Adapter preparation did not modify original source',len(report['verified_files']))
            try: mod.prepare(upstream,out,Path(temp)/'CatenaryDC.dll', upstream_revision='4d1a6a6');rejected=False
            except ValueError:rejected=True
            check(rejected,'Adapter preparation refuses nonempty output')
    result={'project':'Derail-Valley-Catenary-DC','version':info['Version'],'source_commit':provenance['zip_commit_comment'],
            'passed':sum(c['pass'] for c in checks),'failed':sum(not c['pass'] for c in checks),'checks':checks,
            'scenery_files':len(layouts),'object_counts':dict(collections.Counter(k for _,_,k,_ in objects)),
            'retained_asset_files':len(retained),'core_csharp_files':len(cs),
            'maximum_reference_wire_length_m':max(o['length'] for o in wires),
            'csharp_compiled':False,'csharp_logic_tests_executed':False,'unity_export_executed':False,
            'powershell_executed':False,'game_tested':False,'phase1_route_built':True,'gf_route_built':True,'gf_station_built':True,'scenery_revision':release['revision'],'split_package_game_tested':False}
    (ROOT/'audit').mkdir(exist_ok=True)
    (ROOT/'audit/offline_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(f'RESULT: {result["passed"]}/{len(checks)} offline checks passed. C#/Unity/game NOT executed.')
    return int(result['failed']>0)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--upstream',type=Path)
    args=p.parse_args();raise SystemExit(run(args.upstream))

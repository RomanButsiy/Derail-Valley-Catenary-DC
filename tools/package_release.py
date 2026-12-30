#!/usr/bin/env python3
"""Package a matching pair of Release ready-to-install folders for a release.

Does not build, install, publish, or bundle CCL/models/game DLLs. Validates the
existing build receipts and hashes, then creates two separate UMM ZIP files.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
from prepare_legacy_bridge import BRIDGE_VERSION, MIN_CORE_VERSION, BUILD_FIX_REVISION, DEFAULT_REVISION, UPSTREAM_REVISIONS

UPSTREAM = UPSTREAM_REVISIONS[DEFAULT_REVISION]
REVISION = BUILD_FIX_REVISION
MANUAL = '2WE3-Manual-UK.pdf'
COMMON = {'info.json', 'build-info.json', 'LICENSE_CC0.txt', 'LICENSE_MIT.txt', 'NOTICE.md'}
CORE_FILES = COMMON | {'CatenaryDC.dll', 'catenary', 'catenary_parts', 'network.json', 'Scenery/README.md'}
BRIDGE_FILES = COMMON | {'electric_sim.dll', 'preparation.json', MANUAL}

# 100.3.1 was compiled against the earlier API 1 core. These are the exact
# binaries checked against the ten imported methods for the 0.3.3 release.
CORE_033 = 'eb9098585d26a16f9f45781d8fb25a99176147c647d87c9bce3eb577ee4d623a'
BRIDGE_100_3_1 = 'c9d6d68d9d72468c8936cf6cdb060db2ad851ae4ed52254462b84ec1f22898b3'
BRIDGE_REFERENCE = '40e18bc95ca3bb6ebc97757a8dd326a901782cf91c81446853783db4bc57bebf'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(folder, expected):
    require(folder.is_dir(), 'Missing ready-to-install directory: ' + str(folder))
    paths = list(folder.rglob('*'))
    require(not any(p.is_symlink() for p in paths), 'Ready folders must not contain symbolic links.')
    found = {p.relative_to(folder).as_posix() for p in paths if p.is_file()}
    require(found == expected, 'Unexpected ready-folder contents: missing=' + str(sorted(expected-found))
            + '; extra=' + str(sorted(found-expected)))
    require(all((folder / n).stat().st_size for n in expected), 'Empty release input file.')


def check_hash(folder, name, expected):
    require(sha(folder/name) == expected, 'Build receipt hash mismatch: ' + name)


def validate(core, bridge, *, bridge_archive=None):
    inventory(core, CORE_FILES)
    inventory(bridge, BRIDGE_FILES)
    ci, bi = load(core/'info.json'), load(bridge/'info.json')
    cb, bb = load(core/'build-info.json'), load(bridge/'build-info.json')
    prep = load(bridge/'preparation.json')
    require(ci['Id'] == 'DerailValleyCatenaryDC' and ci['AssemblyName'] == 'CatenaryDC.dll', 'Wrong core mod identity.')
    require(bi['Id'] == 'Catenary-DC' and bi['AssemblyName'] == 'electric_sim.dll', 'Wrong bridge mod identity.')
    require(cb['project'] == 'Derail-Valley-Catenary-DC' and bb['project'] == 'Legacy2WE3 bridge', 'Wrong build receipts.')
    require(cb['configuration'] == bb['configuration'] == 'Release', 'Publish Release builds for both components.')
    require(re.fullmatch(r'\d+\.\d+\.\d+', ci['Version']) is not None, 'Invalid core version.')
    require(ci['Version'] == cb['version'] and bi['Version'] == bb['version'] == prep['bridge_version'] == BRIDGE_VERSION, 'Component versions differ.')
    require(ci['Version'] == load(ROOT/'info.json')['Version'], 'Release version differs from this checkout.')
    require(bi['Requirements'] == ['DerailValleyCatenaryDC-' + MIN_CORE_VERSION]
            and tuple(map(int, ci['Version'].split('.'))) >= tuple(map(int, MIN_CORE_VERSION.split('.'))),
            'Unexpected bridge core dependency.')
    require(bb['upstream_commit'] == prep['upstream_commit'] == UPSTREAM, f'Expected the {DEFAULT_REVISION} bridge.')
    profile = load(ROOT/'compat/Legacy2WE3/upstreams'/(DEFAULT_REVISION + '.json'))
    require(bb.get('release_model_versions') == prep.get('release_model_versions') == profile['release_model_versions'],
            'Incorrect 2WE3 release pack versions.')
    require(bb.get('ccl_contact_contract') == prep.get('ccl_contact_contract') == 2,
            'Missing CCL contact compatibility in bridge receipts.')
    require(bb['build_fix_revision'] == prep['build_fix_revision'] == REVISION, 'Bridge generator/builder mismatch.')
    require(prep['compiled'] is True and prep['catenary_engine_copied'] is False, 'Expected a compiled controller-only bridge.')
    require(prep['simulate_named_arguments_fixed'] == 0, 'Unexpected solver fix in the release controller.')
    require('source' not in prep and 'core_dll_requested' not in prep, 'Public bridge metadata still contains local workspace paths.')
    require(cb['scenery_revision'] == load(ROOT/'audit/network_6m.json')['revision'], 'Core scenery revision is stale.')
    for name, key in [('CatenaryDC.dll', 'core_sha256'), ('catenary', 'catenary_sha256'), ('catenary_parts', 'parts_sha256')]:
        check_hash(core, name, cb[key])
    check_hash(bridge, MANUAL, sha(ROOT/'docs'/MANUAL))
    check_hash(bridge, 'electric_sim.dll', bb['controller_sha256'])
    if bb['core_sha256'] != cb['core_sha256']:
        require(ci['Version'] == '0.3.3' and bi['Version'] == '100.3.1'
                and cb.get('assembly_api_version') == 1 and cb['core_sha256'] == CORE_033
                and bb['core_sha256'] == BRIDGE_REFERENCE and bridge_archive is not None
                and sha(bridge_archive) == BRIDGE_100_3_1,
                'Bridge was built against a different core DLL.')
        with zipfile.ZipFile(bridge_archive) as original:
            require(all(original.read('Derail-Valley-Catenary-DC-2WE3-Bridge/'+n) ==
                        (bridge/n).read_bytes() for n in BRIDGE_FILES), 'Changed 100.3.1 Bridge.')
    require(load(core/'network.json') == load(ROOT/'config/network.json'), 'Unexpected network profile in release core.')
    for folder in (core, bridge):
        for name in ('LICENSE_CC0.txt', 'LICENSE_MIT.txt', 'NOTICE.md'):
            require((folder/name).read_bytes() == (ROOT/name).read_bytes(), 'Missing or stale release notice: ' + name)
    return ci['Version'], cb, bb


def make_zip(source, files, target, mod_folder):
    # Fixed archive timestamps and sorted paths make packaging reproducible for
    # the same binaries/receipts. Each ZIP contains ONE UMM mod root.
    with zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(files):
            entry = zipfile.ZipInfo(mod_folder + '/' + name, date_time=(1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, (source/name).read_bytes())


def package(core, bridge, output, *, bridge_archive=None):
    core, bridge, output = Path(core).resolve(), Path(bridge).resolve(), Path(output).resolve()
    for source in (core, bridge):
        require(output != source and source not in output.parents and output not in source.parents,
                'Release output must be separate from both ready folders.')
    require(not output.exists() or (output.is_dir() and not any(output.iterdir())), 'Output must be new or empty.')
    version, cb, bb = validate(core, bridge, bridge_archive=bridge_archive)
    output.mkdir(parents=True, exist_ok=True)
    components = []
    for source, files, name in [(core, CORE_FILES, 'Derail-Valley-Catenary-DC'),
                                (bridge, BRIDGE_FILES, 'Derail-Valley-Catenary-DC-2WE3-Bridge')]:
        component_version = load(source/'info.json')['Version']
        archive = output / (name + '-' + component_version + '.zip')
        if source == bridge and bridge_archive is not None:
            # Keep the approved ZIP intact even if the local zlib version differs.
            with zipfile.ZipFile(bridge_archive) as original:
                require(sorted(original.namelist()) == sorted(name+'/'+n for n in files)
                        and all(original.read(name+'/'+n) == (source/n).read_bytes() for n in files),
                        'Original bridge archive does not match the verified bridge.')
            archive.write_bytes(Path(bridge_archive).read_bytes())
        else:
            make_zip(source, files, archive, name)
        components.append(dict(file=archive.name, version=component_version, sha256=sha(archive),
                               contents={n:sha(source/n) for n in sorted(files)}))
    (output/'INSTALL_UK.md').write_bytes((ROOT/'docs/INSTALL_RELEASE_UK.md').read_bytes())
    (output/MANUAL).write_bytes((bridge/MANUAL).read_bytes())
    (output/'RELEASE_NOTES.md').write_bytes((ROOT/'docs'/f'RELEASE_{version}.md').read_bytes())
    # Keep the offline README usable with the shorter distribution filenames.
    readme = (ROOT/'README.md').read_text(encoding='utf-8')
    readme = readme.replace('docs/INSTALL_RELEASE_UK.md', 'INSTALL_UK.md').replace('docs/'+MANUAL, MANUAL)
    (output/'docs').mkdir()
    for name in ('README.md', 'CHANGELOG.md'):
        text = readme if name == 'README.md' else (ROOT/name).read_text(encoding='utf-8')
        (output/name).write_bytes(text.replace(f'docs/RELEASE_{version}.md', 'RELEASE_NOTES.md').encode('utf-8'))
    for name in ('LICENSE_CC0.txt', 'LICENSE_MIT.txt', 'NOTICE.md'):
        (output/name).write_bytes((ROOT/name).read_bytes())
    for pattern in ('RELEASE_*.md', f'Catenary-DC-Network-Map-{version}-EN.*'):
        for path in sorted((ROOT/'docs').glob(pattern)):
            if path.name != f'RELEASE_{version}.md' and not path.name.startswith('RELEASE_NOTES_'):
                (output/'docs'/path.name).write_bytes(path.read_bytes())
    commit, dirty = None, None
    try:
        commit = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], stderr=subprocess.DEVNULL, text=True).strip()
        dirty = bool(subprocess.check_output(['git', '-C', str(ROOT), 'status', '--porcelain', '--untracked-files=no'], text=True))
    except (OSError, subprocess.CalledProcessError):
        pass
    report = dict(version=version, bridge_version=BRIDGE_VERSION, ccl_ocs_version='1.2.1', manual_sha256=sha(output/MANUAL), upstream_commit=UPSTREAM, packaging_checkout_commit=commit,
                  packaging_checkout_dirty=dirty, core_sha256=cb['core_sha256'],
                  bridge_min_core_version=MIN_CORE_VERSION, bridge_reference_core_sha256=bb['core_sha256'],
                  bridge_reused=bridge_archive is not None,
                  core_binary_version=cb.get('reused_core_version', version),
                  controller_sha256=bb['controller_sha256'], scenery_revision=cb['scenery_revision'],
                  components=components, ccl_and_vehicle_models_included=False,
                  runtime_tested_by_packager=False, published=False)
    (output/'release.json').write_text(json.dumps(report, indent=2)+'\n')
    files = sorted(p for p in output.rglob('*') if p.is_file())
    (output/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(output).as_posix()+'\n' for p in files))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', required=True, type=Path)
    parser.add_argument('--bridge', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    try:
        result = package(args.core, args.bridge, args.output)
        print('Release files prepared: ' + str(args.output.resolve()))
        for item in result['components']:
            print(item['file'])
        print('Nothing installed or published. Complete the game smoke test before publishing.')
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, 'STOPPED: '+str(error)+'\n')

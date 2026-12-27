#!/usr/bin/env python3
"""Verify the current network and reconstruct the preceding accepted releases.

Checks serialized values and multiplicities, metadata, supplies and the mapping
back to every accepted overlay. This is not a physical clearance or game test.
"""
import argparse
import collections
import hashlib
import gzip
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCENERY = Path('unity_project/Assets/Catenary/Scenery')
# The shared triangle and neutral overlap also use these older scene names.
GF_SHARED_APPROACHES = {'scenery_FF-SM[FF].json', 'scenery_SM-FF[SM].json', 'scenery_[FF]![SM].json'}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=False, allow_nan=False)


def network_digest(layouts):
    rows = sorted(canonical(obj) for layout in layouts.values() for obj in layout)
    return sha(('\n'.join(rows) + '\n').encode())


def verify(root=ROOT, accepted_zip=None, cp_accepted_zip=None, imw_mf_accepted_zip=None,
           cw_accepted_zip=None, frc_accepted_zip=None):
    root = Path(root)
    info = json.loads((root / 'audit/network_6m.json').read_bytes())
    folder = root / SCENERY
    errors = []
    layouts = {}
    payloads = {}
    for p in folder.glob('scenery_*.json'):
        try:
            raw = p.read_bytes()
            value = json.loads(raw)
            if not isinstance(value, list):
                raise ValueError('Expected an array')
            layouts[p.name] = value
            payloads[p.name] = raw
        except (ValueError, UnicodeError) as ex:
            errors.append('Unreadable layout: ' + p.name + ': ' + str(ex))
    if set(layouts) != set(info['assets']):
        errors.append('Missing or unexpected scenery files')
    if len({n.lower() for n in layouts}) != len(layouts):
        errors.append('Case-insensitive scenery basename collision')
    guids = []
    for name, entry in info['assets'].items():
        if name not in layouts:
            continue
        rows = layouts[name]
        if sha(payloads[name]) != entry['sha256'] or len(rows) != entry['objects']:
            errors.append('Changed accepted layout: ' + name)
        feeds = dict(collections.Counter(o['substation'] for o in rows if 'substation' in o))
        if feeds != entry['wire_feeds']:
            errors.append('Changed feed assignments: ' + name)
        meta = folder / (name + '.meta')
        if not meta.is_file():
            errors.append('Missing Unity metadata: ' + name)
            continue
        text = meta.read_text()
        match = re.search(r'^guid: ([0-9a-f]{32})$', text, re.M)
        if (sha(meta.read_bytes()) != entry['meta_sha256'] or not match
                or match[1] != entry['guid']
                or not re.search(r'^  assetBundleName: catenary\s*$', text, re.M)):
            errors.append('Changed Unity metadata: ' + name)
        if match:
            guids.append(match[1])
    if len(set(guids)) != len(guids):
        errors.append('Duplicate Unity GUID')
    total = sum(map(len, layouts.values()))
    if total != info['total_objects'] or len(layouts) != info['total_layouts']:
        errors.append('Unexpected total object/layout count')
    if network_digest(layouts) != info['canonical_network_sha256']:
        errors.append('Network values or multiplicities differ from accepted release')
    sources = collections.Counter(o['map_location'] for rows in layouts.values()
                                  for o in rows if 'map_location' in o)
    if any(n != 1 for n in sources.values()):
        errors.append('Duplicate substation definition')
    feeds = {o['substation'] for rows in layouts.values() for o in rows if 'substation' in o}
    if feeds - set(sources) - {'NEUTRAL'}:
        errors.append('Unknown wire substation')
    for name in info['retired_monoliths']:
        for parent in (folder, root / 'Scenery'):
            if any(p.name.lower() == name for p in parent.glob('*.json')):
                errors.append('Retired monolith duplicates bundled geometry: ' + name)

    # Check each release before restoring the files it replaced. In particular,
    # CW and FRC both include scenery_CW-MF[CP].json with different contents.
    historic_payloads = payloads.copy()
    historic_layouts = layouts.copy()
    mb_bases = {'mb_visual1': 'GF-Final', 'mb_visual2': 'MB Visual1',
                'mb_visual3': 'MB Visual2', 'mb_visual4': 'MB Visual3', 'mb_visual5': 'MB Visual4',
                'mb_visual6': 'MB Visual5', 'mb_visual7': 'MB Visual6', 'mb_visual8': 'MB Visual7',
                'mb_visual9': 'MB Visual8', 'mb_visual10': 'MB Visual9'}
    gf_station_bases = {'gf_visual11': 'GF Visual10', 'gf_visual12': 'GF Visual11',
                        'gf_visual13': 'GF Visual12', 'gf_visual14': 'GF Visual13',
                        'gf_visual15': 'GF Visual14', 'gf_visual16': 'GF Visual15', 'gf_visual17': 'GF Visual16'}
    releases = (
        ('OWC Review3', 'owc_review3', 'pre_owc_review3.json.gz', None),
        ('MB Visual10', 'mb_visual10', 'pre_mb_visual10.json.gz', None),
        ('MB Visual9', 'mb_visual9', 'pre_mb_visual9.json.gz', None),
        ('MB Visual8', 'mb_visual8', 'pre_mb_visual8.json.gz', None),
        ('MB Visual7', 'mb_visual7', 'pre_mb_visual7.json.gz', None),
        ('MB Visual6', 'mb_visual6', 'pre_mb_visual6.json.gz', None),
        ('MB Visual5', 'mb_visual5', 'pre_mb_visual5.json.gz', None),
        ('MB Visual4', 'mb_visual4', 'pre_mb_visual4.json.gz', None),
        ('MB Visual3', 'mb_visual3', 'pre_mb_visual3.json.gz', None),
        ('MB Visual2', 'mb_visual2', 'pre_mb_visual2.json.gz', None),
        ('MB Visual1', 'mb_visual1', 'pre_mb_visual1.json.gz', None),
        ('GF station final', 'gf_visual17', 'pre_gf_visual17.json.gz', None),
        ('GF station Visual16', 'gf_visual16', 'pre_gf_visual16.json.gz', None),
        ('GF station Visual15', 'gf_visual15', 'pre_gf_visual15.json.gz', None),
        ('GF station Visual14', 'gf_visual14', 'pre_gf_visual14.json.gz', None),
        ('GF station Visual13', 'gf_visual13', 'pre_gf_visual13.json.gz', None),
        ('GF station Visual12', 'gf_visual12', 'pre_gf_visual12.json.gz', None),
        ('GF station', 'gf_visual11', 'pre_gf_visual11.json.gz', None),
        ('GF', 'gf_visual10', 'pre_gf_visual10.json.gz', None),
        ('CS', 'cs_yards', 'pre_cs_yards.json.gz', None),
        ('IMW refeed', 'imw_refeed', 'pre_imw_refeed.json.gz', None),
        ('FRC', 'frc', 'pre_frc_visual2.json.gz', frc_accepted_zip),
        ('CW', 'cw', 'pre_cw_visual7.json.gz', cw_accepted_zip),
    )
    for label, key, snapshot, archive_path in releases:
        release = info.get(key, {})
        release_sources = release.get('sources', {})
        for name, entry in release_sources.items():
            if (name not in historic_layouts or sha(historic_payloads[name]) != entry['sha256']
                    or len(historic_layouts[name]) != entry['objects']):
                errors.append(f'{label} review payload differs: {name}' if key in ('owc_review3', *mb_bases, 'imw_refeed', 'cs_yards', 'gf_visual10', *gf_station_bases)
                              else f'Accepted {label} payload differs: {name}')
        if archive_path is not None:
            if not release or sha(Path(archive_path).read_bytes()) != release['accepted_archive_sha256']:
                expected_archive = release.get('accepted_archive', label + ' archive')
                errors.append('Expected the accepted ' + expected_archive)
            else:
                prefix = release['accepted_archive_root']
                with zipfile.ZipFile(archive_path) as archive:
                    names = sorted(n[len(prefix):] for n in archive.namelist()
                                   if n.startswith(prefix) and n.endswith('.json'))
                    if names != sorted(release_sources):
                        errors.append(f'Unexpected accepted {label} archive scenery inventory')
                    for name in names:
                        if historic_payloads.get(name) != archive.read(prefix + name):
                            errors.append(f'Direct accepted {label} archive comparison differs: {name}')
        if release:
            try:
                data = (root / 'audit' / snapshot).read_bytes()
                if sha(data) != release['predecessor_sha256']:
                    raise ValueError('checksum mismatch')
                prior = json.loads(gzip.decompress(data))
                if set(prior) != set(release['replaced_assets']) or not set(prior) <= release_sources.keys():
                    raise ValueError('unexpected inventory')
                if key == 'owc_review3':
                    if set(prior) != set(release_sources) or 'scenery_OWC.json' not in prior:
                        raise ValueError('unexpected OWC review inventory')
                    if {n: sha(t.encode()) for n, t in prior.items()} != release['previous_layouts_sha256']:
                        raise ValueError('v0.3.1 scenery bytes differ')
                if key in mb_bases and key != 'mb_visual1':
                    expected = {'scenery_IME-FF[CME-IME].json'}
                    if set(prior) != expected or set(release_sources) != expected:
                        raise ValueError('unexpected MB fittings inventory')
                    if {n: sha(t.encode()) for n, t in prior.items()} != release['previous_layouts_sha256']:
                        previous = mb_bases[key]
                        raise ValueError(f'{previous} scenery bytes differ')
                if key == 'mb_visual1':
                    expected = {'scenery_GF.json', 'scenery_GF-SM[GF].json', 'scenery_[GF]![CME-IME].json',
                                'scenery_IME-FF[CME-IME].json'}
                    if set(prior) != expected or set(release_sources) != expected:
                        raise ValueError('unexpected MB and GF scenery inventory')
                    if {n: sha(t.encode()) for n, t in prior.items()} != release['previous_layouts_sha256']:
                        raise ValueError('GF-Final scenery bytes differ')
                if key in gf_station_bases:
                    if set(prior) != {'scenery_GF.json'} or set(prior) != set(release_sources):
                        raise ValueError('unexpected GF station inventory')
                    if {k: sha(v.encode()) for k, v in prior.items()} != release['previous_layouts_sha256']:
                        raise ValueError(f'{gf_station_bases[key]} station bytes differ')
                if key == 'gf_visual10':
                    if (set(prior) != set(release_sources) or 'scenery_GF.json' not in prior
                            or any('GF' not in name and name not in GF_SHARED_APPROACHES for name in prior)):
                        raise ValueError('unexpected GF scenery inventory')
                    if {k: sha(v.encode()) for k, v in prior.items()} != release['previous_layouts_sha256']:
                        raise ValueError('CS-HB Visual4 scenery bytes differ')
                for name, text in prior.items():
                    historic_payloads[name] = text.encode('utf-8')
                    historic_layouts[name] = json.loads(text)
                if key in ('owc_review3', *mb_bases, 'gf_visual10', *gf_station_bases) and (
                        sum(map(len, historic_layouts.values())) != release['previous_objects']
                        or network_digest(historic_layouts) != release['previous_network_sha256']):
                    predecessor = ('v0.3.1' if key == 'owc_review3' else
                                   mb_bases.get(key, gf_station_bases.get(key, 'CS-HB Visual4')))
                    raise ValueError(f"{predecessor} network differs")
            except (OSError, EOFError, ValueError, TypeError, KeyError) as ex:
                errors.append(f'Invalid pre-{label} snapshot: {ex}')

    # Rebuild every original overlay in its original order. No regenerated
    # geometry, coordinate rounding, sets or deduplication are involved.
    restored = {n: [None] * item['objects'] for n, item in info['accepted_sources'].items()}
    used_targets = set()
    for run in info['source_mapping']:
        try:
            source = restored[run['source']]
            target = historic_layouts[run['target']]
            a, b, count = run['source_start'], run['target_start'], run['count']
            if count <= 0 or a < 0 or b < 0 or a + count > len(source) or b + count > len(target):
                raise ValueError('Invalid mapping bounds')
            for offset in range(count):
                key = (run['target'], b + offset)
                if source[a + offset] is not None or key in used_targets:
                    raise ValueError('Duplicate mapping')
                source[a + offset] = target[b + offset]
                used_targets.add(key)
        except (KeyError, ValueError, TypeError) as ex:
            errors.append('Invalid source mapping: ' + str(ex))
    for name, rows in restored.items():
        if any(o is None for o in rows) or sha(canonical(rows).encode()) != info['accepted_sources'][name]['canonical_sha256']:
            errors.append('Accepted overlay reconstruction differs: ' + name)

    if accepted_zip is not None:
        accepted_zip = Path(accepted_zip)
        if sha(accepted_zip.read_bytes()) != info['accepted_archive_sha256']:
            errors.append('Expected the accepted Catenary_6m_Visual2.zip')
        else:
            with zipfile.ZipFile(accepted_zip) as archive:
                prefix = info['accepted_archive_root']
                members = [n[len(prefix):] for n in archive.namelist()
                           if n.startswith(prefix) and n.endswith('.json')]
                if sorted(members) != sorted(restored):
                    errors.append('Unexpected accepted archive scenery inventory')
                for name, rows in restored.items():
                    data = archive.read(prefix + name)
                    if sha(data) != info['accepted_sources'][name]['sha256'] or json.loads(data) != rows:
                        errors.append('Direct accepted archive comparison differs: ' + name)
    # CP Visual3 uses eight complete layouts, so no repartitioning or object
    # regeneration is needed. Preserve its reviewed bytes as well as values.
    imw = info.get('imw_mf', {})
    imw_sources = imw.get('sources', {})
    cp_prior = {}
    if imw:
        try:
            data = (root / imw['cp_predecessor_path']).read_bytes()
            if sha(data) != imw['cp_predecessor_sha256']:
                raise ValueError('Changed CP predecessor snapshot')
            cp_prior = json.loads(gzip.decompress(data))
            if set(cp_prior) != set(imw['superseded_cp_sources']):
                raise ValueError('Unexpected CP predecessor inventory')
        except (OSError, ValueError, KeyError, TypeError) as ex:
            errors.append('Invalid CP predecessor: ' + str(ex))
            cp_prior = {}
    cp = info.get('cp_approaches', {})
    cp_sources = cp.get('sources', {})
    cp_payloads = {}
    for name, entry in cp_sources.items():
        target = entry['target']
        # Four complete CP-era files intentionally changed in accepted IMW-MF.
        # Validate their frozen predecessor against the ORIGINAL CP digests;
        # the active files must independently match the accepted IMW-MF bytes.
        if entry.get('superseded_by'):
            if (entry['superseded_by'] != imw.get('revision') or name not in cp_prior
                    or imw_sources.get(name, {}).get('target') != target):
                errors.append('Invalid CP supersession: ' + name)
            raw = cp_prior.get(name, '').encode()
        else:
            raw = historic_payloads.get(target, b'')
        cp_payloads[name] = raw
        try:
            rows = json.loads(raw)
        except ValueError:
            rows = None
        if (rows is None or len(rows) != entry['objects']
                or sha(canonical(rows).encode()) != entry['canonical_sha256']
                or sha(raw) != entry['sha256']):
            errors.append('Accepted CP payload differs: ' + name)
    if cp_accepted_zip is not None:
        archive_path = Path(cp_accepted_zip)
        if not cp or sha(archive_path.read_bytes()) != cp['accepted_archive_sha256']:
            errors.append('Expected the accepted CP-Approaches-Visual3.zip')
        else:
            with zipfile.ZipFile(archive_path) as archive:
                prefix = cp['accepted_archive_root']
                names = [n[len(prefix):] for n in archive.namelist()
                         if n.startswith(prefix) and n.endswith('.json')]
                if sorted(names) != sorted(cp_sources):
                    errors.append('Unexpected accepted CP archive scenery inventory')
                for name, entry in cp_sources.items():
                    if name not in names:
                        continue
                    if archive.read(prefix + name) != cp_payloads[name]:
                        errors.append('Direct accepted CP archive comparison differs: ' + name)
    for name, entry in imw_sources.items():
        target = entry['target']
        rows = historic_layouts.get(target)
        if (rows is None or len(rows) != entry['objects']
                or sha(canonical(rows).encode()) != entry['canonical_sha256']
                or sha(historic_payloads[target]) != entry['sha256']):
            errors.append('Accepted IMW-MF payload differs: ' + name)
    if imw_mf_accepted_zip is not None:
        archive_path = Path(imw_mf_accepted_zip)
        if not imw or sha(archive_path.read_bytes()) != imw['accepted_archive_sha256']:
            errors.append('Expected the accepted IMW-MF-Visual8.zip')
        else:
            with zipfile.ZipFile(archive_path) as archive:
                prefix = imw['accepted_archive_root']
                names = [n[len(prefix):] for n in archive.namelist()
                         if n.startswith(prefix) and n.endswith('.json')]
                if sorted(names) != sorted(imw_sources):
                    errors.append('Unexpected accepted IMW-MF archive scenery inventory')
                for name, entry in imw_sources.items():
                    if name not in names or archive.read(prefix + name) != historic_payloads.get(entry['target']):
                        errors.append('Direct accepted IMW-MF archive comparison differs: ' + name)
    return dict(passed=not errors, revision=info['revision'], layouts=len(layouts),
                objects=total, reconstructed_overlays=len(restored),
                direct_archive_comparison=accepted_zip is not None,
                cp_approach_sources_verified=len(cp_sources),
                cp_archive_comparison=cp_accepted_zip is not None,
                cp_predecessor_sources_verified=len(cp_prior),
                imw_mf_sources_verified=len(imw_sources),
                imw_mf_archive_comparison=imw_mf_accepted_zip is not None,
                cw_sources_verified=len(info.get('cw', {}).get('sources', {})),
                cw_archive_comparison=cw_accepted_zip is not None,
                frc_sources_verified=len(info.get('frc', {}).get('sources', {})),
                frc_archive_comparison=frc_accepted_zip is not None,
                owc_review3_sources_verified=len(info.get('owc_review3', {}).get('sources', {})),
                mb_visual10_sources_verified=len(info.get('mb_visual10', {}).get('sources', {})),
                mb_visual9_sources_verified=len(info.get('mb_visual9', {}).get('sources', {})),
                mb_visual8_sources_verified=len(info.get('mb_visual8', {}).get('sources', {})),
                mb_visual7_sources_verified=len(info.get('mb_visual7', {}).get('sources', {})),
                mb_visual6_sources_verified=len(info.get('mb_visual6', {}).get('sources', {})),
                mb_visual5_sources_verified=len(info.get('mb_visual5', {}).get('sources', {})),
                mb_visual4_sources_verified=len(info.get('mb_visual4', {}).get('sources', {})),
                mb_visual3_sources_verified=len(info.get('mb_visual3', {}).get('sources', {})),
                mb_visual2_sources_verified=len(info.get('mb_visual2', {}).get('sources', {})),
                mb_visual1_sources_verified=len(info.get('mb_visual1', {}).get('sources', {})),
                gf_visual17_station_sources_verified=len(info.get('gf_visual17', {}).get('sources', {})),
                gf_visual16_station_sources_verified=len(info.get('gf_visual16', {}).get('sources', {})),
                gf_visual15_station_sources_verified=len(info.get('gf_visual15', {}).get('sources', {})),
                gf_visual14_station_sources_verified=len(info.get('gf_visual14', {}).get('sources', {})),
                gf_visual13_station_sources_verified=len(info.get('gf_visual13', {}).get('sources', {})),
                gf_visual12_station_sources_verified=len(info.get('gf_visual12', {}).get('sources', {})),
                gf_station_sources_verified=len(info.get('gf_visual11', {}).get('sources', {})),
                gf_sources_verified=len(info.get('gf_visual10', {}).get('sources', {})),
                errors=errors)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--accepted-zip', type=Path)
    parser.add_argument('--cp-accepted-zip', type=Path)
    parser.add_argument('--imw-mf-accepted-zip', type=Path)
    parser.add_argument('--cw-accepted-zip', type=Path)
    parser.add_argument('--frc-accepted-zip', type=Path)
    args = parser.parse_args()
    result = verify(args.root, args.accepted_zip, args.cp_accepted_zip,
                    args.imw_mf_accepted_zip, args.cw_accepted_zip, args.frc_accepted_zip)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['passed'] else 1)

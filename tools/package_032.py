#!/usr/bin/env python3
"""Package 0.3.2 from the exact approved OWC R3 and Vehicle Bridge archives.

No recompilation. The runtime, models and network must be byte-identical
to the reviewed inputs. For newly compiled builds use package_release.py.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import package_release as release
from package_release import ROOT, load, require, sha
from verify_network_release import verify

REVIEW = '8b7efd77e51b05a07d5f67b629281078ee1b412ce5169b36e66d1837e75d3836'
BRIDGE = 'c9d6d68d9d72468c8936cf6cdb060db2ad851ae4ed52254462b84ec1f22898b3'
CORE_DIR = 'Derail-Valley-Catenary-DC'


def package(review, bridge, output):
    require(sha(review) == REVIEW, 'Expected the approved OWC R3 UMM ZIP.')
    require(sha(bridge) == BRIDGE, 'Expected the released 100.3.1 Bridge ZIP.')
    info = load(ROOT/'info.json')
    require(info['Version'] == '0.3.2', 'This recipe targets 0.3.2 only.')
    check = verify(ROOT)
    require(check['passed'], str(check['errors']))
    with TemporaryDirectory() as temp:
        for archive in (review, bridge):
            with ZipFile(archive) as z:
                z.extractall(temp)
        core = Path(temp)/CORE_DIR
        controller = Path(temp)/(CORE_DIR+'-2WE3-Bridge')
        require(load(core/'info.json') == dict(info, Version='0.3.1'), 'Core identity changed.')
        receipt = load(core/'build-info.json')
        require(receipt['network_review']['network_sha256'] ==
                load(ROOT/'audit/network_6m.json')['canonical_network_sha256'],
                'The source no longer matches the reviewed network.')
        receipt.update(version=info['Version'], scenery_source='0.3.2 / OWC R3',
                       reused_core_version=receipt['version'], core_recompiled=False,
                       review_installer_sha256=REVIEW, owc_implemented=True)
        (core/'build-info.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8', newline='\n')
        for name in ['info.json', 'Scenery/README.md']:
            (core/name).write_bytes((ROOT/name).read_bytes())
        report = release.package(core, controller, output, bridge_archive=bridge)
        main, adapter = report['components']
        require(adapter['sha256'] == BRIDGE, 'Bridge archive changed.')
        with ZipFile(review) as original, ZipFile(output/main['file']) as packaged:
            require(sorted(original.namelist()) == sorted(packaged.namelist()), 'Unexpected installer inventory.')
            changed = {name for name in original.namelist() if original.read(name) != packaged.read(name)}
            require(changed == {CORE_DIR+'/'+n for n in ('build-info.json', 'info.json', 'Scenery/README.md')},
                    'Only the release metadata and scenery instructions should change.')
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--bridge', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(package(args.review, args.bridge, args.output), indent=2))

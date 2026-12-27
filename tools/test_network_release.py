"""Regression checks for lost/duplicated geometry and broken split mappings."""
import json
import csv
import gzip
import itertools
import math
from collections import Counter
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile

from verify_network_release import ROOT, SCENERY, verify, sha, network_digest, canonical


def forward_xz(row):
    q = row['orientation']
    return 2 * q['y'] * q['w'], 1 - 2 * q['y'] ** 2


def wire_endpoints(wire):
    start = (wire['x'] / 1000, wire['z'] / 1000)
    end = tuple(p + d * wire['length'] for p, d in zip(start, forward_xz(wire)))
    return start, end


class NetworkReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        audit = ROOT / 'audit'
        fixtures = self.root / 'audit'
        fixtures.mkdir()
        shutil.copy2(audit / 'network_6m.json', fixtures)
        for snapshot in audit.glob('*.json.gz'):
            shutil.copy2(snapshot, fixtures)
        shutil.copytree(ROOT / SCENERY, self.root / SCENERY)

    def test_gf_tunnel_uses_one_chord_across_scenery_files(self):
        west = json.loads((self.root / SCENERY / 'scenery_GF-SM[GF].json').read_bytes())
        east = json.loads((self.root / SCENERY / 'scenery_GF.json').read_bytes())
        first, second = west[148], east[74]
        self.assertEqual((first['wire_type'], second['wire_type']), ('plain_half1_single', 'plain_half2_single'))
        a, m = wire_endpoints(first)
        n, b = wire_endpoints(second)
        self.assertLess(math.dist(m, n), .001)
        self.assertLess(math.dist(m, tuple((v+w)/2 for v,w in zip(a,b))), .001)
        self.assertAlmostEqual(first['y'] + first['previous_pole_vertical_offset'], second['y'], places=6)
        for wire_end, idx, offset in ((a,296,0), (b,1,.3)):
            ax = west[idx]
            dx, dz = forward_xz(ax)
            jaw = (ax['x']/1000 + dz*offset, ax['z']/1000 - dx*offset)
            self.assertLess(math.dist(jaw, wire_end), .001)

    def test_gf_viaduct_signs_share_both_start_masts(self):
        rows = json.loads((self.root / SCENERY / 'scenery_[GF]![CME-IME].json').read_bytes())
        for end, start in ((44,46),(47,43)):
            self.assertEqual(rows[start]['template_name'], 'Signs/NeutralBeginOtherSide')
            self.assertEqual(rows[end], dict(rows[start], template_name='Signs/NeutralEnd'))

    def test_mb_branch_uses_single_wire_and_terminates_at_bunker(self):
        name = 'scenery_IME-FF[CME-IME].json'
        rows = json.loads(json.loads(gzip.decompress((self.root/'audit/pre_mb_visual2.json.gz').read_bytes()))[name])
        before = json.loads(json.loads(gzip.decompress((self.root/'audit/pre_mb_visual1.json.gz').read_bytes()))[name])
        altered = {i for i, (old, new) in enumerate(zip(before,rows)) if old != new}
        self.assertEqual(altered, {10,82,148,149})
        new = rows[len(before):]
        wire = [v for v in new if 'wire_type' in v]
        self.assertEqual({v['substation'] for v in wire}, {'CME/IME1500'})
        self.assertEqual({v['wire_type'] for v in wire}, {'plain_single','end_anchor_single','wall_anchor_single'})
        self.assertEqual(sum(v.get('kind')=='truss' and v.get('tracks')==6 for v in new), 10)
        self.assertEqual(sum(v.get('pole_type')=='TrussBracket' for v in new),
                         sum(v.get('steady_arm_type')=='truss_gantry' for v in new))
        self.assertEqual(sum(v.get('template_name')=='PoleAnchorSingleGuy' for v in new),
                         sum(v['wire_type']=='end_anchor_single' for v in wire))
        wall, = [v for v in wire if v['wire_type']=='wall_anchor_single']
        self.assertLess(math.dist(wire_endpoints(wall)[1],(12313.806,14735.818)),.002)

    def test_mb_visual2_portals_guys_and_wall_runout(self):
        name = 'scenery_IME-FF[CME-IME].json'
        original = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual2.json.gz').read_bytes()))[name])
        scene = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual3.json.gz').read_bytes()))[name])
        self.assertEqual(len(original) - len(scene), 39)
        for field, kind, delta in [('pole_type', 'TrussBracket', -39),
                                   ('template_name', 'PoleAnchor', 11),
                                   ('template_name', 'PoleAnchorSingleGuy', -11),
                                   ('steady_arm_type', 'truss_gantry', 0)]:
            current = sum(r.get(field) == kind for r in scene)
            previous = sum(r.get(field) == kind for r in original)
            self.assertEqual(current - previous, delta)
        fixed, = [r for r in scene if r.get('wire_type') == 'wall_anchor_single']
        prior, = [r for r in original if r.get('wire_type') == 'wall_anchor_single']
        self.assertEqual(wire_endpoints(prior)[0], wire_endpoints(fixed)[0])
        self.assertAlmostEqual(prior['length'] - fixed['length'], 2.25, delta=.05)
        self.assertEqual(fixed['substation'], prior['substation'])

    def test_mb_shared_tubes_and_crosswire_suspensions(self):
        name = 'scenery_IME-FF[CME-IME].json'
        scene = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual4.json.gz').read_bytes()))[name])
        base = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual3.json.gz').read_bytes()))[name])
        removed = {618, 683}
        self.assertTrue(all(base[i]['pole_type'] == 'Bracket' for i in removed))
        carried = dict(zip((i for i in range(len(base)) if i not in removed), scene))
        added = scene[len(carried):]
        self.assertEqual(len(added), 25)
        self.assertTrue(all(r['pole_type'] == 'TrussBracket' for r in added))
        for frame, fork, first, second in [(615, 616, 617, 619), (680, 681, 682, 684)]:
            self.assertEqual(carried[frame], base[frame])
            self.assertEqual(carried[fork]['pole_type'], 'Bracket')
            self.assertEqual(carried[first]['steady_arm_type'], 'gantry')
            self.assertEqual(carried[second]['steady_arm_type'], 'gantry_shared_jaw')
            for field in ('x', 'y', 'z', 'orientation'):
                self.assertEqual(carried[fork][field], carried[first][field])

        # Number the running wires from left to right looking into the depot.
        gaps = {621: [2], 627: [1, 2, 3], 633: [1, 2, 3], 639: [1, 2, 3],
                645: [1, 2, 3], 651: [1, 2, 3], 657: [1, 2, 3], 663: [1, 2, 3],
                669: [2, 3], 675: [2]}
        def project(row, frame):
            fx, fz = forward_xz(frame)
            x, z = (row['x'] - frame['x']) / 1000, (row['z'] - frame['z']) / 1000
            return x*fz-z*fx, x*fx+z*fz
        for i, expected in gaps.items():
            frame = carried[i]
            jaws = []
            for j in range(i + 1, i + (4 if i == 675 else 5)):
                row = carried[j]
                self.assertEqual(row['steady_arm_type'], 'truss_gantry')
                offset = {'Middle': 0, 'MiddleInner': 0, 'Inner': -.3, 'OutwardsInner': -.3,
                          'Outer': .3, 'InwardsOuter': .3}[row['cantilever_type']]
                fx, fz = forward_xz(frame)
                ax, az = forward_xz(row)
                jaws.append(project(row, frame)[0] + (fx*ax+fz*az)*offset)
            jaws.sort()
            mounts = sorted(x - 2.2 for x, along in (project(r, frame) for r in added) if abs(along) < .01)
            self.assertEqual(len(mounts), len(expected))
            for x, j in zip(mounts, expected):
                self.assertAlmostEqual(x, (jaws[j-1]+jaws[j])/2, delta=.001)
        old, wall = base[741], carried[741]
        self.assertEqual(wall['substation'], old['substation'])
        self.assertEqual(wire_endpoints(wall)[0], wire_endpoints(old)[0])
        self.assertAlmostEqual(wall['length'] - old['length'], .08, delta=.001)
        for i, row in enumerate(base):
            # The bunker stay at MB-Visual2 row 738 moves in MB-Visual5.
            if (row.get('template_name') == 'PoleAnchor' and i != 738) or row.get('template_name','').startswith('Signs/'):
                self.assertEqual(carried[i], row)

    def test_mb_turnout_pairs_have_separate_clamps_on_the_crosswire(self):
        name = 'scenery_IME-FF[CME-IME].json'
        rows = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual5.json.gz').read_bytes()))[name])
        old = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual4.json.gz').read_bytes()))[name])
        # Ordered left to right on each MB truss. Reach is measured from the
        # contact wire to the outside of the stock lower clamp and upper brace.
        envelopes = {'MiddleInner': (-.733, .100), 'Inner': (-.733, .100),
                     'OutwardsInner': (-.100, .733)}
        for frame, pair, first_spans in ((620, (621, 624), (688, 717)),
                                         (674, (676, 675), (708, 697))):
            fx, fz = forward_xz(rows[frame])
            bounds = []
            for arm, span in zip(pair, first_spans):
                # The B2 span at the bunker-side turnout ends in this jaw.
                x, z = wire_endpoints(rows[span])[int(span == 708)]
                dx = x - rows[frame]['x'] / 1000
                dz = z - rows[frame]['z'] / 1000
                lo, hi = envelopes[rows[arm]['cantilever_type']]
                bounds.append((dx * fz - dz * fx + lo, dx * fz - dz * fx + hi))
            self.assertGreater(bounds[1][0] - bounds[0][1], .13)
        self.assertEqual(rows[670], dict(old[670], cantilever_type='Inner'))
        for k in (731, 735):
            self.assertLess(math.dist(wire_endpoints(rows[k])[1], wire_endpoints(old[k])[1]), .002)

    def test_mb_turnout_sleeves_stagger_and_bunker_stay(self):
        name = 'scenery_IME-FF[CME-IME].json'
        scene = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual6.json.gz').read_bytes()))[name])
        previous = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual5.json.gz').read_bytes()))[name])

        def offset(row, frame):
            fx, fz = forward_xz(frame)
            dx, dz = (row['x'] - frame['x']) / 1000, (row['z'] - frame['z']) / 1000
            return dx*fz - dz*fx, dx*fx + dz*fz

        for frame, arms in ((620, (621, 622, 623, 624)), (674, (675, 676, 677))):
            for i in arms:
                self.assertEqual(scene[i]['cantilever_type'], previous[i]['cantilever_type'])
                self.assertEqual(scene[i]['y'], previous[i]['y'])
                # The stock 18 mm crosswire runs 4.982 mm behind the frame
                # origin. The coaxial sleeve bores lie within 0.2 mm of local Z=0.
                self.assertAlmostEqual(offset(scene[i], scene[frame])[1], -.004982, delta=.001)
        self.assertAlmostEqual(offset(scene[621], previous[621])[0], .06, delta=.001)
        self.assertAlmostEqual(offset(scene[624], previous[624])[0], 0, delta=.001)
        self.assertAlmostEqual(offset(scene[743], previous[743])[0], .03, delta=.001)

        # The complete two-footing prefab moves from the far to the near
        # column while the fixed overhead termination still meets the far leg.
        def guy_axis(guy, frame):
            across, along = offset(guy, frame)
            fx, fz = forward_xz(frame)
            gx, gz = forward_xz(guy)
            return across + 2.2*(fx*gx + fz*gz), along + 2.2*(fx*gz - fz*gx)

        frame = scene[679]
        for guy, shift in ((previous[736], -8.86), (scene[736], 0)):
            self.assertEqual(guy['template_name'], 'PoleAnchor')
            self.assertLess(math.dist(guy_axis(guy, frame), (2.2 + shift, 0)), .002)
        self.assertLess(math.dist(wire_endpoints(previous[735])[1], wire_endpoints(scene[735])[1]), .002)

    def test_mb_bunker_tensioner_and_pair_of_guys_share_the_right_column(self):
        name = 'scenery_IME-FF[CME-IME].json'
        scene = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual7.json.gz').read_bytes()))[name])
        base = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual6.json.gz').read_bytes()))[name])
        self.assertEqual(len(scene), len(base))
        self.assertEqual([i for i, (a, b) in enumerate(zip(base, scene)) if a != b], [676, 678, 735])
        self.assertEqual(scene[676], dict(base[676], cantilever_type='Inner'))
        self.assertEqual(scene[678], dict(base[678], anchored=True))
        self.assertEqual(scene[736]['template_name'], 'PoleAnchor')

        def shaft(row, shift):
            fx, fz = forward_xz(row)
            return row['x']/1000 + shift*fz, row['z']/1000 - shift*fx

        # The slim frame is seen looking towards the bunker. Its explicit
        # ground pole is the right-hand column, 8.86 m across from the old end.
        right = shaft(scene[678], 2.2)
        left = shaft(scene[679], 2.2 - 8.86*scene[679]['stretch'])
        self.assertLess(math.dist(shaft(scene[736], 2.2), right), .002)
        old_start, old_tip = wire_endpoints(base[735])
        start, tip = wire_endpoints(scene[735])
        self.assertLess(math.dist(old_tip, left), .09)
        self.assertLess(math.dist(tip, right), .09)
        self.assertGreater(math.dist(tip, left), 8.7)
        self.assertEqual(start, old_start)
        self.assertLess(math.dist(start, wire_endpoints(scene[708])[1]), .002)
        self.assertEqual(scene[735]['wire_type'], 'end_anchor_single')
        self.assertEqual(scene[735]['substation'], 'CME/IME1500')
        self.assertAlmostEqual(scene[735]['previous_pole_vertical_offset'] + .2, .48, places=4)
        anchors = [wire_endpoints(w)[1] for w in scene if w.get('wire_type') == 'end_anchor_single']
        self.assertEqual(sum(math.dist(p, right) < .30 for p in anchors), 1)
        self.assertFalse(any(math.dist(p, left) < .30 for p in anchors))

    def test_mb_last_mast_and_centered_bunker_termination(self):
        name = 'scenery_IME-FF[CME-IME].json'
        base = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual7.json.gz').read_bytes()))[name])
        rows = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual8.json.gz').read_bytes()))[name])
        self.assertEqual(len(rows), len(base) + 1)
        self.assertEqual([i for i, pair in enumerate(zip(base, rows)) if pair[0] != pair[1]],
                         [682, 683, 684, 685, 737, 738, 739, 741, 742])
        self.assertEqual(rows[-1]['template_name'], 'BunkerCanopyLug')

        def shaft(row):
            fx, fz = forward_xz(row)
            return row['x']/1000 + 2.2*fz, row['z']/1000 - 2.2*fx

        pole = shaft(rows[683])
        self.assertAlmostEqual(math.dist(pole, shaft(base[683])), 4.4, places=3)
        for i in (684, 738, 741, 742):
            self.assertLess(math.dist(shaft(rows[i]), pole), .002)
        self.assertEqual([rows[i]['template_name'] for i in (684, 738, 741, 742)],
                         ['PoleFoundation', 'PoleAnchor', 'Signs/DropPantographs', 'Signs/RaisePantographsOtherSide'])
        self.assertLess(math.dist(wire_endpoints(rows[737])[1], pole), .1)
        self.assertEqual(wire_endpoints(rows[737])[0], wire_endpoints(base[737])[0])
        wall = rows[739]
        self.assertEqual((wall['wire_type'], wall['substation']), ('wall_anchor_canopy_single', 'CME/IME1500'))
        self.assertEqual(wire_endpoints(wall)[0], wire_endpoints(base[739])[0])
        self.assertAlmostEqual(wall['previous_pole_vertical_offset'], .039*(wall['length'] - 4), places=6)
        # The lug lies on the surveyed opening centerline. Its front projects
        # 18 cm from the facade. Both terminal pins seat in this single lug.
        fx, fz = forward_xz(rows[-1])
        x, z = wire_endpoints(wall)[1]
        dx, dz = x - rows[-1]['x']/1000, z - rows[-1]['z']/1000
        self.assertAlmostEqual(dx*fz - dz*fx, 0, delta=.001)
        self.assertAlmostEqual(dx*fx + dz*fz, -.2865, delta=.001)
        self.assertGreater(math.dist(wire_endpoints(base[739])[1], (x, z)), 3.4)

    def test_mb_recessed_canopy_and_both_wire_ends(self):
        name = 'scenery_IME-FF[CME-IME].json'
        previous = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual8.json.gz').read_bytes()))[name])
        rows = json.loads(json.loads(gzip.decompress((self.root / 'audit/pre_mb_visual9.json.gz').read_bytes()))[name])
        self.assertEqual(len(rows), len(previous))
        self.assertEqual([i for i, pair in enumerate(zip(previous, rows)) if pair[0] != pair[1]], [739, 768])
        old, lug = previous[768], rows[768]
        self.assertEqual(lug['template_name'], 'BunkerCanopyLug')
        q = lug['orientation']
        self.assertAlmostEqual(sum(v*v for v in q.values()), 1)
        self.assertAlmostEqual(1 - 2*(q['x']**2 + q['z']**2), -1)
        inward = forward_xz(old)
        self.assertAlmostEqual(2*(q['x']*q['z'] + q['y']*q['w']), inward[0])
        self.assertAlmostEqual(1 - 2*(q['x']**2 + q['y']**2), inward[1])
        wire, old_wire = rows[739], previous[739]
        self.assertEqual((wire['wire_type'], wire['substation']), ('wall_anchor_canopy_single', 'CME/IME1500'))
        start, tip = wire_endpoints(wire)
        old_start, old_tip = wire_endpoints(old_wire)
        self.assertEqual(start, old_start)
        self.assertAlmostEqual(wire['previous_pole_vertical_offset'], .039*(wire['length'] - 4), places=6)
        for axis, component, end, old_end in zip(('x', 'z'), inward, tip, old_tip):
            shift = (lug[axis] - old[axis])/1000
            self.assertAlmostEqual(shift, .14*component, delta=.001)
            self.assertAlmostEqual(end - old_end, shift, delta=.001)

    def test_mb_bunker_recess_and_original_heights(self):
        name = 'scenery_IME-FF[CME-IME].json'
        def previous(snapshot):
            sources = json.loads(gzip.decompress((self.root / 'audit' / snapshot).read_bytes()))
            return json.loads(sources[name])
        mb8 = previous('pre_mb_visual9.json.gz')
        mb9 = previous('pre_mb_visual10.json.gz')
        scene = json.loads((self.root / SCENERY / name).read_bytes())
        # The only edits on this shared line are a remote pole and its shorter arm.
        baseline = previous('pre_owc_review3.json.gz')
        self.assertEqual(baseline[:-1], mb9[:-1])
        self.assertEqual(len(scene), len(baseline))
        self.assertEqual([i for i, pair in enumerate(zip(scene, baseline)) if pair[0] != pair[1]], [67, 215])
        self.assertEqual(scene[67]['pole_type'], 'Ground')
        self.assertEqual(scene[215]['cantilever_type'], 'MiddleInner')
        self.assertAlmostEqual(math.dist(self.shaft(scene[67]), self.shaft(baseline[67])), .3, delta=.001)
        self.assertLess(math.dist(self.shaft(scene[67]), self.shaft(scene[215])), .006)
        for i in (67, 215):
            self.assertAlmostEqual(scene[i]['y'], baseline[i]['y'], places=7)
        self.assertEqual(scene[739], mb8[739])
        block = scene[-1]
        self.assertEqual(block, dict(mb9[-1], y=mb8[-1]['y']))
        self.assertEqual(block['template_name'], 'BunkerCanopyLug')
        # Depth is measured perpendicular to the photographed front wall.
        x, z = block['x']/1000 - 12319.363373, block['z']/1000 - 14732.516541
        center_depth = -.9951388*x - .09848237*z
        self.assertAlmostEqual(center_depth - .30 - 3.0416, .0392, delta=.001)
        # Check the rendered geometry, including Unity's per-span vertical shear.
        path = ROOT / SCENERY.parent / 'Mesh/Wires/wire_single_canopy_end.obj'
        vertices, groups = [], {}
        for line in path.read_text().splitlines():
            if line.startswith('o '):
                group = groups.setdefault(line[2:], set())
            elif line.startswith('v '):
                vertices.append(tuple(map(float, line.split()[1:])))
            elif line.startswith('f '):
                group.update(int(c.split('/')[0]) - 1 for c in line.split()[1:])
        wire = scene[739]
        def height(i):
            _, y, z = vertices[i]
            return wire['y'] + y + z/40*wire['previous_pole_vertical_offset']
        mb8_heights = {
            'Contact.003': (221.5235217, 222.3141236),
            'Messenger.004': (222.3199564, 223.3231691),
            'Dropper7.004': (222.1919992, 222.9556352),
            'TerminationInsulator.004': (223.1307521, 223.3382059),
            'TerminationInsulator.005': (222.1776203, 222.3800424),
        }
        for part, (bottom, top) in mb8_heights.items():
            with self.subTest(part=part):
                ys = [height(i) for i in groups[part]]
                self.assertAlmostEqual(min(ys), bottom, delta=.00001)
                self.assertAlmostEqual(max(ys), top, delta=.00001)

    def test_mb_canopy_lug_has_two_outward_facing_caps(self):
        mesh = ROOT / SCENERY.parent / 'Mesh/bunker_canopy_lug.obj'
        points, faces = [], []
        for line in mesh.read_text().splitlines():
            if line.startswith('v '):
                points.append(tuple(map(float, line.split()[1:])))
            elif line.startswith('f '):
                faces.append([int(c.split('/')[0]) - 1 for c in line.split()[1:]])
        edges = Counter()
        cap_area = [0.0, 0.0]
        for face in faces:
            self.assertEqual(len(face), 3)
            edges.update(tuple(sorted((p, q))) for p, q in zip(face, face[1:] + face[:1]))
            a, b, c = [points[i] for i in face]
            # Y component of the outward normal times the triangle area.
            area_y = ((b[2]-a[2])*(c[0]-a[0]) - (b[0]-a[0])*(c[2]-a[2]))/2
            if abs(area_y) > .0001:
                top = min(a[1], b[1], c[1]) > 1.79
                self.assertEqual(area_y > 0, top)
                cap_area[int(top)] += abs(area_y)
        self.assertEqual(set(edges.values()), {2})
        for area in cap_area:
            self.assertAlmostEqual(area, .6*.6, places=5)

    def test_mb_snapshot_verifies_gf_final_even_if_archive_hash_is_updated(self):
        manifest = self.root / 'audit/network_6m.json'
        snapshot = self.root / 'audit/pre_mb_visual1.json.gz'
        prior = json.loads(gzip.decompress(snapshot.read_bytes()))
        prior['scenery_GF.json'] += ' '
        raw = gzip.compress(json.dumps(prior).encode(), mtime=0)
        snapshot.write_bytes(raw)
        release = json.loads(manifest.read_bytes())
        release['mb_visual1']['predecessor_sha256'] = sha(raw)
        manifest.write_text(json.dumps(release))
        self.assertIn('Invalid pre-MB Visual1 snapshot: GF-Final scenery bytes differ', verify(self.root)['errors'])

    def test_gf_predecessor_matches_cs_hb_visual4_bytes(self):
        path = self.root / 'audit/pre_gf_visual10.json.gz'
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes())
        prior = json.loads(gzip.decompress(path.read_bytes()))
        prior['scenery_GF.json'] += '\n'
        raw = gzip.compress(json.dumps(prior).encode(), mtime=0)
        path.write_bytes(raw)
        info['gf_visual10']['predecessor_sha256'] = sha(raw)
        manifest.write_text(json.dumps(info))
        self.assertIn('Invalid pre-GF snapshot: CS-HB Visual4 scenery bytes differ',
                      verify(self.root)['errors'])

    def test_gf_station_restores_visual10_before_checking_approaches(self):
        manifest = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        old = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual11.json.gz').read_bytes()))
        self.assertEqual(set(old), {'scenery_GF.json'})
        data = old['scenery_GF.json'].encode()
        self.assertEqual(sha(data), manifest['gf_visual10']['sources']['scenery_GF.json']['sha256'])
        self.assertEqual(len(json.loads(data)), 642)

    def test_gf_visual12_canopies_and_crane_rails_match_visual10(self):
        name = 'scenery_GF.json'
        old = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual13.json.gz').read_bytes()))
        here = json.loads(old[name])
        source = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual11.json.gz').read_bytes()))
        visual10 = json.loads(source[name])

        def parts(rows):
            return [row for row in rows if row.get('kind') in ('PlatformTrolleyArch', 'PlatformArch')
                    or row.get('wire_type') in ('side_rail', 'termination_rail')
                    or ('+side_rail_pole,' in row['$type'] and row.get('kind', 'SideRail') == 'SideRail')]

        self.assertEqual(parts(here), parts(visual10))
        self.assertFalse(any(row.get('steady_arm_type') == 'intermediate' for row in here))
        self.assertEqual(sum(row.get('template_name') == 'PoleAnchor' for row in here),
                         sum(row.get('template_name') == 'PoleAnchor' for row in visual10) + 1)

    def test_gf_warehouse_rail_and_crane_end(self):
        name = 'scenery_GF.json'
        def earlier(version):
            packed = (self.root / 'audit' / f'pre_gf_visual{version}.json.gz').read_bytes()
            return json.loads(json.loads(gzip.decompress(packed))[name])
        here = json.loads((self.root / SCENERY / name).read_bytes())
        original, visual11, visual12 = earlier(10), earlier(12), earlier(13)
        self.assertEqual((here[149], here[154]), (original[149], original[154]))
        self.assertEqual(here[634], visual11[634])
        self.assertEqual(here[635:639], visual11[676:680])
        self.assertEqual(here[132], visual12[132])  # D1, between the tracks
        self.assertTrue(all(here[i] == visual12[i] for i in (536, 537, 538, 676)))

    def test_gf_d_yard_photo_receivers(self):
        rows = json.loads((self.root / SCENERY / 'scenery_GF.json').read_bytes())
        for span, receiver in ((667, 489), (663, 433), (665, 429), (657, 367)):
            wire, pole = rows[span], rows[receiver]
            q = pole['orientation']
            axis = (pole['x'] / 1000 + 2.2 * (1 - 2 * q['y'] ** 2),
                    pole['z'] / 1000 - 4.4 * q['y'] * q['w'])
            self.assertEqual(wire['wire_type'], 'end_anchor_gf1100')
            self.assertEqual(wire['substation'], 'GF1100')
            self.assertTrue(pole['anchored'])
            self.assertAlmostEqual(math.dist(wire_endpoints(wire)[1], axis), 0.118, delta=0.004)
        self.assertTrue(all(not rows[i]['anchored'] for i in (31, 365)))
        self.assertEqual(rows[373].get('template_name'), 'PoleFoundation')

    def test_gf_c3_exit_and_c4_shared_mast(self):
        name = 'scenery_GF.json'
        saved = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual15.json.gz').read_bytes()))
        rows = json.loads(saved[name])
        original = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual14.json.gz').read_bytes()))
        before = json.loads(original[name])
        changes = {i for i, (a, b) in enumerate(zip(before, rows)) if a != b}
        self.assertEqual(changes, {33, 363, 364, 365, 372, 373, 395, 396, 397, 411, 412})
        self.assertEqual(len(rows), len(before) + 1)
        self.assertEqual((rows[365]['kind'], rows[365]['tracks']), ('slim', 1))
        for arm, fork in ((363, 373), (364, 677)):
            self.assertEqual((rows[arm]['steady_arm_type'], rows[fork]['pole_type']), ('gantry', 'Bracket'))
            self.assertEqual((rows[arm]['x'], rows[arm]['z']), (rows[fork]['x'], rows[fork]['z']))
        self.assertTrue(rows[33]['cantilever_on_near_side'] and rows[33]['cantilever_on_far_side'])
        def shaft(r):
            q = r['orientation']
            return r['x'] / 1000 + 2.2 * (1 - 2 * q['y'] ** 2), r['z'] / 1000 - 4.4 * q['y'] * q['w']
        for arm in (34, 372):
            self.assertLess(math.dist(shaft(rows[33]), shaft(rows[arm])), .002)
        self.assertEqual(rows[34], before[34])
        for i in (395, 396, 397, 411, 412):
            self.assertEqual((rows[i]['substation'], rows[i]['wire_type']), ('GF1100', 'trolley'))

    def test_gf15_inline_c3_mast_and_both_wire_seats(self):
        name = 'scenery_GF.json'
        frozen = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual16.json.gz').read_bytes()))
        rows = json.loads(frozen[name])
        live = json.loads((self.root / SCENERY / name).read_bytes())
        kept = (33, 34, 363, 364, 365, 372, 373, 380, 395, 396, 411, 412)
        self.assertEqual([live[i] for i in kept], [rows[i] for i in kept])
        saved = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual15.json.gz').read_bytes()))
        prior = json.loads(saved[name])
        changes = [i for i, pair in enumerate(zip(prior, rows)) if pair[0] != pair[1]]
        self.assertEqual(changes, [363, 364, 365, 373, 380, 395, 396, 411, 412])
        self.assertEqual((len(rows), prior[-1].get('pole_type')), (len(prior) - 1, 'Bracket'))
        mast, foot = rows[365], rows[373]
        self.assertEqual((mast['pole_type'], mast['kind'], foot['template_name']),
                         ('Ground', 'separate_foot', 'PoleFoundation'))
        self.assertTrue(mast['cantilever_on_near_side'] and mast['cantilever_on_far_side'])
        self.assertTrue(all(mast[k] == foot[k] for k in ('x', 'y', 'z', 'orientation')))
        def axis(row, offset):
            dx, dz = forward_xz(row)
            return row['x'] / 1000 + offset * dz, row['z'] / 1000 - offset * dx
        # Native C3 foundation centre and forward axis from the stationary signal.
        x, z = axis(mast, 2.2)
        dx, dz = x - 13084.3721, z - 10955.499
        self.assertAlmostEqual(dx * .87970084 + dz * .47552818, .7565, delta=.002)
        self.assertLess(abs(-dx * .47552818 + dz * .87970084), .002)
        for arm, seat, wires in ((363, .3, (411, 412)), (364, 0, (395, 396))):
            row = rows[arm]
            self.assertEqual(row['steady_arm_type'], 'cantilever')
            self.assertEqual(row['y'], prior[arm]['y'])
            self.assertLess(math.dist(axis(row, 2.2), (x, z)), .002)
            for w in wires:
                self.assertEqual(rows[w]['substation'], 'GF1100')
                self.assertLess(min(math.dist(axis(row, seat), p) for p in wire_endpoints(rows[w])), .002)
        self.assertEqual(rows[380], dict(prior[380], cantilever_type='Middle'))
        self.assertEqual([rows[i] for i in (33, 34, 372)], [prior[i] for i in (33, 34, 372)])

    def test_gf_d4_wire_is_straight_between_clamps_at_warning_sign(self):
        name = 'scenery_GF.json'
        rows = json.loads((self.root / SCENERY / name).read_bytes())
        saved = gzip.decompress((self.root / 'audit/pre_gf_visual17.json.gz').read_bytes())
        prior = json.loads(json.loads(saved)[name])
        self.assertEqual(rows[8], dict(prior[8], cantilever_type='MiddleInner'))
        self.assertEqual(rows[180], prior[180])
        spans = rows[76:88]
        joints = [wire_endpoints(wire) for wire in spans]
        a, b = joints[0][0], joints[-1][1]
        for pole, pt in ((8, a), (10, b)):
            arm = rows[pole]
            offset = {'MiddleInner': 0., 'Inner': .3}[arm['cantilever_type']]
            dx, dz = forward_xz(arm)
            seat = arm['x']/1000 + offset*dz, arm['z']/1000 - offset*dx
            self.assertLess(math.dist(seat, pt), .001)
        for (_, previous_end), (next_start, _) in zip(joints, joints[1:]):
            self.assertLess(math.dist(previous_end, next_start), .001)
            cross = (b[0]-a[0])*(next_start[1]-a[1]) - (b[1]-a[1])*(next_start[0]-a[0])
            self.assertLess(abs(cross) / math.dist(a, b), .001)
        for new, old in zip(spans, prior[76:88]):
            self.assertEqual(new['substation'], 'GF1100')
            self.assertEqual(new['y'], old['y'])
            self.assertEqual(new['previous_pole_vertical_offset'], old['previous_pole_vertical_offset'])

    def test_gf16_common_voltage_mast_and_two_jaws(self):
        name = 'scenery_GF.json'
        rows = json.loads((self.root / SCENERY / name).read_bytes())
        snapshot = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual16.json.gz').read_bytes()))
        prior = json.loads(snapshot[name])
        self.assertEqual(len(rows), len(prior))
        def axis(r):
            dx, dz = forward_xz(r)
            return r['x']/1000 + 2.2*dz, r['z']/1000 - 2.2*dx
        self.assertEqual(rows[478]['steady_arm_type'], 'yard_jaw')
        old_right = axis(prior[479])
        self.assertGreater(min(math.dist(axis(r), old_right) for r in rows if r.get('pole_type') == 'Ground'), 2)
        for i, feed in ((114,'HB1500'), (479,'GF1100')):
            self.assertEqual(rows[i]['substation'], feed)
            self.assertTrue(rows[i]['wire_type'].startswith('end_anchor'))
            self.assertLess(math.dist(wire_endpoints(rows[i])[1], axis(rows[3])), .125)
        heights = [r['y'] + r['previous_pole_vertical_offset'] for r in (prior[665], rows[665])]
        self.assertAlmostEqual(heights[0]-heights[1], .62, places=6)
        self.assertEqual(rows[115]['template_name'], 'PoleAnchorSingleGuy')
        for sign,mast in ((179,4), (180,7), (181,4)):
            self.assertLess(math.dist(axis(rows[sign]), axis(rows[mast])), .002)
        self.assertEqual(sum(r.get('template_name') == 'PoleAnchorSingleGuy' for r in rows), 1)

    def test_gf_visual12_restores_reviewed_station(self):
        manifest = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        old = json.loads(gzip.decompress((self.root / 'audit/pre_gf_visual12.json.gz').read_bytes()))
        self.assertEqual(set(old), {'scenery_GF.json'})
        data = old['scenery_GF.json'].encode()
        self.assertEqual(sha(data), manifest['gf_visual11']['sources']['scenery_GF.json']['sha256'])
        self.assertEqual(len(json.loads(data)), 680)

    def test_cs_yards_restore_previous_layouts(self):
        info = json.loads((self.root / 'audit/network_6m.json').read_bytes())['cs_yards']
        path = self.root / 'audit/pre_cs_yards.json.gz'
        before = json.loads(gzip.decompress(path.read_bytes()))
        self.assertEqual(set(before), set(info['replaced_assets']))
        for name, data in before.items():
            self.assertEqual(sha(data.encode()), info['previous_layouts_sha256'][name])
        path.write_bytes(b'broken')
        self.assertTrue(any('Invalid pre-CS snapshot' in e for e in verify(self.root)['errors']))

    def test_underdeck_footbridges_follow_reviewed_decks(self):
        mounts = []
        bridge_spans = []
        for path in (self.root / SCENERY).glob('*.json'):
            for row in json.loads(path.read_bytes()):
                if row.get('wire_type') == 'plain_dual_underdeck':
                    bridge_spans.append((path.name, row))
                if row.get('kind') == 'underdeck':
                    self.assertEqual(row['pole_type'], 'BridgeInsulators')
                    mounts.append((path.name, row['x'], row['z'], round(row['y'], 6)))
        gf_mounts = sorted(row for row in mounts if row[0] == 'scenery_GF.json')
        self.assertEqual(len(gf_mounts), 3)
        for (_, x, z, height), (cx, cz) in zip(gf_mounts, [(13036341, 11118305), (13042530, 11106738), (13044917, 11102278)]):
            self.assertLess(math.hypot(x - cx, z - cz), 5)  # serialized millimetres
            self.assertAlmostEqual(height, 139.414899, places=5)
        original_mounts = [row for row in mounts if row[0] != 'scenery_GF.json']
        self.assertEqual(sorted(original_mounts), [
            ('scenery_CS.json', 9789480, 1357917, 135.342664),
            ('scenery_CS.json', 9789480, 1370782, 135.342664),
            ('scenery_HB.json', 13582664, 3560688, 112.812),
        ])
        self.assertEqual(len(bridge_spans), 2)
        for name, span in bridge_spans:
            self.assertEqual((name, span['substation']), ('scenery_CS.json', 'CMS1500'))
            x0, x1 = sorted(p[0] for p in wire_endpoints(span))
            self.assertLess(x0, 9789.480)
            self.assertGreater(x1, 9789.480)
            self.assertAlmostEqual(span['length'], 40.0, delta=0.02)
        for name, _, _, height in original_mounts:
            deck_origin = 136.1 if name == 'scenery_CS.json' else 113.569336
            self.assertAlmostEqual(deck_origin - height, 0.757336, places=5)

    def harbor_additions(self):
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        passenger = release['hb_passenger']
        rows = json.loads((self.root / SCENERY / passenger['source_asset']).read_bytes())
        end = len(rows) - release['hb_military']['new_objects']
        return rows[end - passenger['new_objects']:end]

    def pre_cw_bytes(self, target):
        for snapshot in ('pre_cw_visual7.json.gz', 'pre_frc_visual2.json.gz', 'pre_imw_refeed.json.gz',
                         'pre_owc_review3.json.gz'):
            prior = json.loads(gzip.decompress((self.root / 'audit' / snapshot).read_bytes()))
            if target in prior:
                return prior[target].encode()
        return (self.root / SCENERY / target).read_bytes()

    def test_corrupt_pre_frc_history_is_rejected(self):
        (self.root / 'audit/pre_frc_visual2.json.gz').write_bytes(b'broken')
        self.assertTrue(any('Invalid pre-FRC snapshot' in e for e in verify(self.root)['errors']))

    def test_previous_frc_release_can_be_reconstructed(self):
        path = self.root / 'audit/pre_imw_refeed.json.gz'
        name = 'scenery_FRC-CP-OR.json'
        original = json.loads(gzip.decompress(path.read_bytes()))[name].encode()
        manifest = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        self.assertEqual(sha(original), manifest['frc']['sources'][name]['sha256'])
        path.write_bytes(b'broken')
        self.assertTrue(any('Invalid pre-IMW refeed snapshot' in e for e in verify(self.root)['errors']))

    def test_harbor_edits_preserve_the_existing_freight_layout(self):
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        manifest, military = release['hb_passenger'], release['hb_military']
        current = json.loads((self.root / SCENERY / manifest['source_asset']).read_bytes())
        original = current[:-(manifest['new_objects'] + military['new_objects'])]
        for edit in sorted(manifest['edits'] + military['edits'], key=lambda e: e['index']):
            i = edit['index']
            if edit['action'] == 'remove':
                original.insert(i, edit['previous'])
            else:
                original[i] = edit['previous']
        self.assertEqual(len(original), manifest['source_object_count'])
        self.assertEqual(sha(canonical(original).encode()), manifest['source_canonical_sha256'])
        additions = self.harbor_additions()
        self.assertEqual(sum(row.get('map_location') == 'HB750' for row in additions), 1)
        supplied = {row['substation'] for row in additions if 'substation' in row}
        self.assertEqual(supplied, {'HB1500', 'NEUTRAL', 'HB750'})

    def test_harbor_military_single_wire_and_excluded_tracks(self):
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        current = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        rows = current[-release['hb_military']['new_objects']:]
        wires = [r for r in rows if 'wire_type' in r]
        self.assertEqual({r['substation'] for r in wires}, {'HB1500'})
        self.assertLessEqual({r['wire_type'] for r in wires},
                             {'plain_single', 'end_anchor_single', 'middle_anchor_single',
                              'end_anchor_single_quay', 'end_anchor_single_quay_return'})
        # At this surveyed cross-section the tracks run B1, B2, B3, B4–B8, outer loop.
        xs = []
        for wire in wires:
            (x, z), (end_x, end_z) = wire_endpoints(wire)
            if min(z, end_z) <= 2850 < max(z, end_z):
                xs.append(x + (2850 - z) * (end_x - x) / (end_z - z))
        self.assertEqual(len(xs), 6)
        for actual, centre in zip(sorted(xs, reverse=True),
                                  (12377.92, 12372.97, 12368.01, 12363.05, 12358.09, 12353.12)):
            self.assertAlmostEqual(actual, centre, delta=0.70)
        for bare in (12402.39, 12397.42, 12392.48):
            self.assertTrue(all(abs(x - bare) > 1.5 for x in xs))

    def test_harbor_entrance_anchor_receivers(self):
        info = json.loads((self.root / 'audit/network_6m.json').read_bytes())['hb_military']
        rows = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        anchors = [wire_endpoints(r) for r in rows[-info['new_objects']:]
                   if r.get('wire_type') in {'end_anchor_single', 'end_anchor_single_quay',
                                              'end_anchor_single_quay_return'}]

        def station(p):
            return .4178124 * (p[0] - 12456.06847) + .90853332 * (p[1] - 3052.27973)

        entrance = [(a, b) for a, b in anchors if abs(station(a) - 22.) < .1]
        self.assertEqual(len(entrance), 2)
        stations = sorted(station(b) for a, b in entrance)
        # The incoming turnout separates the new receiver and the existing right-hand mast.
        self.assertTrue(32.5 < stations[0] < 50. and 50. < stations[1] < 60.)
        for a, b in entrance:
            self.assertGreater((station(b) - station(a)) / math.dist(a, b), math.cos(math.radians(12.)))

    def test_harbor_quay_receiver_is_centered_behind_the_buffer_without_guys(self):
        rows = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        bumper = (12255.765, 2616.829)
        previous = (12256.121, 2617.560)
        length = math.dist(bumper, previous)
        dx, dz = ((a - b) / length for a, b in zip(bumper, previous))

        def axis(row):
            # The 3D model's concrete shaft is 2.2 m to the right of its placement origin.
            sin_yaw, cos_yaw = forward_xz(row)
            return (row['x']/1000 + 2.2*cos_yaw, row['z']/1000 - 2.2*sin_yaw)

        post, = [r for r in rows if r.get('siding_anchor') and math.dist(axis(r), bumper) < 10.]
        self.assertTrue(post['anchored'])
        x, z = (p - b for p, b in zip(axis(post), bumper))
        self.assertAlmostEqual(dx*x + dz*z, 2.2, delta=.015)
        self.assertAlmostEqual(dz*x - dx*z, 0., delta=.015)
        self.assertFalse(any(math.dist(axis(r), axis(post)) < .25 for r in rows
                             if r.get('template_name') == 'PoleAnchor'))
        anchors = [r for r in rows if r.get('wire_type', '').startswith('end_anchor_single_quay')]
        self.assertEqual(len(anchors), 2)
        self.assertEqual({r['wire_type'] for r in anchors}, {'end_anchor_single_quay_return'})
        arrivals = [wire_endpoints(r)[1] for r in anchors]
        self.assertEqual(sum(math.dist(end, axis(post)) < .16 for end in arrivals), 1)
        self.assertEqual(sum(math.dist(end, (12258.914, 2629.013)) < .06 for end in arrivals), 1)

    def test_harbor_park_turnout_wires_have_individual_registrations(self):
        rows = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        military = json.loads((self.root / 'audit/network_6m.json').read_bytes())['hb_military']
        rows = rows[-military['new_objects']:]
        # Centres of the ten junctions where the original wire runs shared a jaw.
        centres = [(12479.557, 3103.116), (12468.135, 3070.946), (12465.268, 3072.264),
                   (12458.348, 3039.124), (12448.486, 3043.659), (12321.843, 2741.978),
                   (12303.517, 2712.984), (12286.855, 2684.323), (12284.100, 2685.590),
                   (12273.067, 2654.342)]
        with (ROOT / SCENERY.parent / 'cantilevers.csv').open(encoding='utf-8-sig') as catalog:
            offsets = {(r['SteadyArmType'], r['CantileverType']): float(r['WireOffset'])
                       for r in csv.DictReader(catalog) if r['DualWire'] == 'False'}
        ends = Counter()
        jaws = []
        for r in rows:
            if 'wire_type' in r:
                for x, z in wire_endpoints(r):
                    ends[round(x, 3), round(z, 3)] += 1
            if r.get('wire_attached') and r.get('dual_wire') is False:
                offset = offsets[r['steady_arm_type'], r['cantilever_type']]
                yaw_sin, yaw_cos = forward_xz(r)
                jaws.append((r['x']/1000 + yaw_cos*offset, r['z']/1000 - yaw_sin*offset))
        self.assertLessEqual(max(ends.values()), 2)
        for centre in centres:
            with self.subTest(centre=centre):
                # At the wider registrations the outer jaw sits up to 1.18 m
                # from its old shared seat. Other lines lie at least 2.5 m away.
                pair = [p for p in ends if math.dist(p, centre) < 1.25]
                self.assertEqual(len(pair), 2)
                self.assertGreater(math.dist(*pair), .20)
                for p in pair:
                    self.assertEqual(ends[p], 2)
                    self.assertEqual(sum(math.dist(p, jaw) < .006 for jaw in jaws), 1)

    def test_harbor_truss_arms_oppose_the_wire_pull(self):
        rows = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        rows = rows[-release['hb_military']['new_objects']:]
        # Unity-local X from the wire jaw to the upper mounting lug on the truss models.
        lug_side = {'Inner': -1, 'InwardsOuter': -1, 'MiddleInner': -1,
                    'OutwardsInner': 1, 'Outer': 1, 'Middle': 1}
        with (ROOT / SCENERY.parent / 'cantilevers.csv').open(encoding='utf-8-sig') as f:
            offsets = {r['CantileverType']: float(r['WireOffset']) for r in csv.DictReader(f)
                       if r['SteadyArmType'] == 'truss_gantry' and r['DualWire'] == 'False'}
        ends = []
        for wire in (r for r in rows if 'wire_type' in r):
            a, b = wire_endpoints(wire)
            dx, dz = forward_xz(wire)
            ends.extend(((a, dx, dz), (b, -dx, -dz)))
        arms = [r for r in rows if r.get('steady_arm_type') == 'truss_gantry']
        self.assertTrue(arms)
        for arm in arms:
            style = arm['cantilever_type']
            sin_yaw, cos_yaw = forward_xz(arm)
            x = arm['x'] / 1000 + cos_yaw * offsets[style]
            z = arm['z'] / 1000 - sin_yaw * offsets[style]
            with self.subTest(jaw=(x, z), style=style):
                spans = [(dx, dz) for p, dx, dz in ends if math.dist(p, (x, z)) < .006]
                self.assertEqual(len(spans), 2)
                pull = sum(dx * cos_yaw - dz * sin_yaw for dx, dz in spans)
                self.assertLessEqual(pull * lug_side[style], .0002)

    def test_harbor_yard_turnouts_cross_only_on_the_runout_side(self):
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        scene = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        military = scene[-release['hb_military']['new_objects']:]
        # All yard conductors run south of the common approach to the triangle.
        spans = [(r, sorted(wire_endpoints(r), key=lambda p: p[1]))
                 for r in military if 'wire_type' in r and
                 max(p[1] for p in wire_endpoints(r)) < 3173.]
        # Surveyed centres of the five pairs where one of the incoming wires
        # runs out to an anchor after the clamp and its neighbour continues.
        pairs = [(12458.348, 3039.124), (12448.486, 3043.659),
                 (12321.843, 2741.978), (12303.517, 2712.984), (12284.100, 2685.590)]
        crossings = Counter()

        def x_at(span, z):
            (x0, z0), (x1, z1) = span
            return x0 + (z - z0) * (x1 - x0) / (z1 - z0)

        self.assertTrue(spans)
        for (ra, a), (rb, b) in itertools.combinations(spans, 2):
            start, end = max(a[0][1], b[0][1]), min(a[1][1], b[1][1])
            if start >= end:
                continue
            gaps = [x_at(a, z) - x_at(b, z) for z in (start, end)]
            # A millimetre-rounded endpoint may meet the incoming span at its jaw.
            if min(gaps) < -.002 and max(gaps) > .002:
                runouts = [r for r in (ra, rb) if r['wire_type'] == 'end_anchor_single']
                self.assertEqual(len(runouts), 1, (a, b))
                jaw = wire_endpoints(runouts[0])[0]
                nearby = [p for p in pairs if math.dist(jaw, p) < 1.3]
                self.assertEqual(len(nearby), 1, jaw)
                working = rb if ra is runouts[0] else ra
                self.assertEqual(working['wire_type'], 'plain_single')
                self.assertLess(min(math.dist(p, nearby[0]) for p in wire_endpoints(working)), 1.3)
                crossings[nearby[0]] += 1
        self.assertEqual(crossings, Counter(pairs))

    def test_harbor_north_bridge_and_exit_use_their_native_registrations(self):
        rows = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())

        def arms_at(centre, radius):
            return [r for r in rows if r.get('wire_attached') and
                    math.dist(centre, (r['x']/1000, r['z']/1000)) < radius]

        # Looking into the compact portal, the double fitting and single fitting
        # are suspended from opposing sides, as specified by the native prefabs.
        compact = arms_at((12593.596, 3474.067), .01)
        self.assertCountEqual([(r['steady_arm_type'], r['cantilever_type'], r['dual_wire'])
                               for r in compact], [('tunnel', 'Inner', True), ('tunnel', 'Outer', False)])
        self.assertLess(math.dist(forward_xz(compact[0]), forward_xz(compact[1])), 1e-6)

        # The return wire and through wire occupy distinct single-wire seats on
        # the same slim portal at the outer loop exit.
        slim = arms_at((12284.100, 2685.590), 1.3)
        self.assertCountEqual([(r['steady_arm_type'], r['dual_wire']) for r in slim],
                              [('gantry', False), ('gantry', False)])
        self.assertEqual(len({(r['x'], r['y'], r['z']) for r in slim}), 1)
        self.assertEqual(len({r['cantilever_type'] for r in slim}), 2)

    def test_harbor_gate_wires_reach_the_third_support_directly(self):
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        scene = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        rows = scene[-release['hb_military']['new_objects']:]
        gate, removed, third = (12536.323, 3246.702), (12534.795, 3241.145), (12530.737, 3230.600)

        def position(row):
            return row['x'] / 1000, row['z'] / 1000

        frames = [r for r in rows if 'tracks' in r and math.dist(position(r), gate) < 7.]
        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0].get('kind', 'slim'), 'slim')
        self.assertFalse(any(r.get('pole_type') == 'Ground' and math.dist(position(r), removed) < 1.
                             for r in rows))
        last = [r for r in rows if math.dist(position(r), third) < .01]
        self.assertEqual(sum(r.get('pole_type') == 'Ground' for r in last), 1)
        self.assertEqual(sum(r.get('wire_attached', False) for r in last), 2)
        links = []
        for r in rows:
            if r.get('wire_type') == 'plain_single':
                a, b = wire_endpoints(r)
                if math.dist(a, third) < math.dist(b, third):
                    a, b = b, a
                if math.dist(a, gate) < 2. and math.dist(b, third) < .7:
                    links.append((a, b))
        self.assertEqual(len(links), 2)
        for points in zip(*links):
            self.assertGreater(math.dist(*points), .20)

    def test_quay_anchors_join_the_approach_contact_messenger_and_stitch(self):
        models = ROOT / 'unity_project/Assets/Catenary/Mesh/Wires'

        def end_ring(model, group_prefix, last):
            vertices = []
            active = False
            for line in (models / model).read_text().splitlines():
                if line.startswith('o '):
                    active = line[2:].startswith(group_prefix)
                elif active and line.startswith('v '):
                    vertices.append(tuple(map(float, line.split()[1:])))
            self.assertTrue(vertices, (model, group_prefix))
            z = (max if last else min)(p[2] for p in vertices)
            ring = {p for p in vertices if abs(p[2] - z) < .25}
            self.assertEqual(len(ring), 4)
            return ring

        rows = json.loads((self.root / SCENERY / 'scenery_HB.json').read_bytes())
        with (models.parents[1] / 'wires.csv').open(encoding='utf-8-sig') as catalog:
            types = {r['Type']: r for r in csv.DictReader(catalog)}

        def placed(ring, row):
            family = types[row['wire_type']]
            fixed = float(family['FixedPartLength'])
            scale = (row['length'] - fixed) / (float(family['DefaultLength']) - fixed)
            rise = row['previous_pole_vertical_offset'] + (.2 if fixed else 0)
            sin_yaw, cos_yaw = forward_xz(row)
            # Unity mirrors OBJ X. The runtime scales z and shears y along the span.
            return [(row['x']/1000 - x*cos_yaw + scale*z*sin_yaw,
                     row['y'] + y + scale*z*rise/row['length'],
                     row['z']/1000 + x*sin_yaw + scale*z*cos_yaw) for x, y, z in ring]

        anchors = [r for r in rows if r.get('wire_type') == 'end_anchor_single_quay_return']
        self.assertEqual(len(anchors), 2)
        for anchor in anchors:
            jaw = wire_endpoints(anchor)[0]
            approach, = [r for r in rows if r.get('wire_type') == 'plain_single'
                         and math.dist(wire_endpoints(r)[1], jaw) < .006]
            for old_group, new_group in (('Contact.', 'Contact.'), ('Messenger.', 'Messenger.'),
                                         ('StitchWire1.', 'StitchWire2.')):
                old = placed(end_ring('wire_single.obj', old_group, True), approach)
                new = placed(end_ring('wire_single_quay_return.obj', new_group, False), anchor)
                with self.subTest(jaw=jaw, group=new_group):
                    for tip in old:
                        self.assertLess(min(math.dist(tip, other) for other in new), .02)

    def test_harbor_neutral_has_one_entrance_plaque_in_each_direction(self):
        plaques = sorted((r for r in self.harbor_additions()
                          if r.get('template_name', '').startswith('Signs/Neutral')), key=lambda r: r['x'])
        self.assertEqual(len(plaques), 2)
        # The two plaques face arrivals from the west and east, respectively.
        for plaque, expected_x, facing in zip(plaques, (13100.417, 13163.853), (-1, 1)):
            name = plaque['template_name']
            self.assertEqual(name.removesuffix('OtherSide'), 'Signs/NeutralBegin')
            self.assertAlmostEqual(plaque['x'] / 1000, expected_x, delta=0.02)
            normal_x = forward_xz(plaque)[0] * (-1 if name.endswith('OtherSide') else 1)
            self.assertGreater(normal_x * facing, 0.8)

    def test_harbor_footbridge_clearance_and_f1_continuity(self):
        rows = self.harbor_additions()
        mounts = [r for r in rows if r.get('pole_type', '').startswith('BridgeInsulators')]
        self.assertEqual([(r['pole_type'], r['x'], r['z']) for r in mounts],
                         [('BridgeInsulators', 13582664, 3560688)])
        crossing = (13582.664, 3560.688)
        def crossing_frame(x, z):
            return (0.9986662*x - 0.0516387*z, 0.0516387*x + 0.9986662*z)

        connections = 0
        for wire in (r for r in rows if 'wire_type' in r):
            start, end = wire_endpoints(wire)
            delta = (end[0] - start[0], end[1] - start[1])
            if wire.get('substation') == 'HB750' and wire['wire_type'] == 'trolley':
                connections += sum(math.dist(p, crossing) < 0.003 for p in (start, end))
            # Project into the walkway frame over F2/F3. The outboard stairs
            # extend along the platforms beyond this wire-free crossing.
            p_local = crossing_frame(start[0] - 13556.925, start[1] - 3547.02)
            d_local = crossing_frame(*delta)
            lo, hi = 0., 1.
            for p, d, bounds in zip(p_local, d_local, ((-2.0, 2.0), (-4.5, 4.5))):
                if abs(d) < 1e-9:
                    if not bounds[0] <= p <= bounds[1]:
                        hi = -1.
                        break
                    continue
                first, last = sorted((edge - p) / d for edge in bounds)
                lo, hi = max(lo, first), min(hi, last)
            self.assertGreater(lo, hi, f"Wire enters the F2/F3 bridge gap: {wire}")
        self.assertEqual(connections, 2, 'F1 must have trolley on both sides of its bridge holder')

    def test_harbor_low_bridge_shared_anchor_masts(self):
        rows = self.harbor_additions()
        anchors = [r for r in rows if r.get('wire_type') == 'trolley_anchor'
                   and 13530 < r['x'] / 1000 < 13585]
        self.assertEqual(len(anchors), 4)
        mast_centres = []
        for r in rows:
            if r.get('pole_type') == 'Ground':
                dx, dz = forward_xz(r)
                mast_centres.append((r['x'] / 1000 + 2.2 * dz, r['z'] / 1000 - 2.2 * dx))
        # Each stock mast sits halfway between the two surveyed rail centrelines.
        for x, count in ((13520., 1), (13541., 2), (13572., 2), (13590., 1)):
            arms = [r for r in rows if r.get('steady_arm_type') == 'trolley'
                    and abs(r['x']/1000 - x) < .5 and 3540 < r['z']/1000 < 3552]
            self.assertEqual(len(arms), count)
            self.assertEqual({round(r['y'] + 6, 3) for r in arms}, {119.30})
        for site in ((13554.792, 3547.131), (13559.086, 3546.911)):
            matches = [m for m in mast_centres if math.dist(m, site) < .025]
            self.assertEqual(len(matches), 1, site)
            ends_by_track = {}
            for anchor in anchors:
                start, end = wire_endpoints(anchor)
                if math.dist(end, matches[0]) <= 0.20:
                    self.assertEqual(anchor['substation'], 'HB750')
                    midline_z = 3547.0 - 0.0517 * (start[0] - 13557.0)
                    offset = start[1] - midline_z
                    # Rail centres here are 4.9 m apart; the jaws stagger over each rail.
                    self.assertAlmostEqual(abs(offset), 2.45, delta=0.7)
                    track = 'F2' if offset > 0 else 'F3'
                    self.assertNotIn(track, ends_by_track)
                    ends_by_track[track] = anchor['y'] + 6 + anchor['previous_pole_vertical_offset']
            self.assertEqual(set(ends_by_track), {'F2', 'F3'})
            self.assertAlmostEqual(ends_by_track['F2'] - ends_by_track['F3'], 0.30, delta=.005)

    def test_harbor_low_bridge_pantograph_signs_face_each_approach(self):
        rows = self.harbor_additions()
        plaques = [r for r in rows if 'Pantographs' in r.get('template_name', '')
                   and 13445 < r['x'] / 1000 < 13660]
        for east_side in (False, True):
            side = [r for r in plaques if (r['x'] > 13557000) == east_side]
            by_action = {r['template_name'].removeprefix('Signs/').removesuffix('OtherSide'): r for r in side}
            self.assertEqual(len(side), 3)
            self.assertEqual(set(by_action), {'DropPantographsWarning', 'DropPantographs', 'RaisePantographs'})
            # Warnings and drop signs face the arriving driver. Raise signs face departures.
            approaching = 1 if east_side else -1
            self.assertGreater((by_action['DropPantographsWarning']['x'] - by_action['DropPantographs']['x'])
                               * approaching, 0)
            for action, r in by_action.items():
                facing_x = forward_xz(r)[0] * (-1 if r['template_name'].endswith('OtherSide') else 1)
                self.assertGreater(facing_x * approaching * (-1 if action == 'RaisePantographs' else 1), 0.9)
                # F2 and F3 share these signs. F1 runs beyond this intertrack.
                midline_z = 3547.0 - 0.0517 * (r['x'] / 1000 - 13557.0)
                self.assertLess(abs(r['z'] / 1000 - midline_z), 3.0)

    def test_frc_refeed_preserves_other_neutrals_and_water_tower_signs(self):
        name = 'scenery_FRC-CP-OR.json'
        snapshot = json.loads(gzip.decompress((self.root / 'audit/pre_imw_refeed.json.gz').read_bytes()))
        previous = json.loads(snapshot[name])
        current = json.loads((self.root / SCENERY / name).read_bytes())

        def inside_cp_section(row):
            # Millimetres, encompassing both warning signs on the FRC side of CP.
            return 3_050_000 <= row['x'] <= 3_450_000 and 8_480_000 <= row['z'] <= 8_580_000

        def neutral_or_sign(row):
            return row.get('substation') == 'NEUTRAL' or row.get('template_name', '').startswith('Signs/')

        expected = Counter(canonical(row) for row in previous if neutral_or_sign(row) and not inside_cp_section(row))
        before = json.loads(gzip.decompress((self.root / 'audit/pre_owc_review3.json.gz').read_bytes()))
        self.assertEqual(expected, Counter(canonical(row) for row in json.loads(before[name]) if neutral_or_sign(row)))
        # Shorter braces shifted two signed poles 300 mm and reversed the mounting side.
        moved = {(6405707, 7005791): (6405655, 7005496), (6211877, 6989930): (6212001, 6989657)}
        signs = [r for r in json.loads(before[name]) if neutral_or_sign(r)]
        for row in signs:
            pos = row['x'], row['z']
            if pos not in moved or 'template_name' not in row:
                continue
            row['x'], row['z'] = moved[pos]
            rot = row['orientation']
            rot['y'], rot['w'] = rot['w'], -rot['y']
            key = row['template_name']
            row['template_name'] = key.removesuffix('OtherSide') if key.endswith('OtherSide') else key + 'OtherSide'
        self.assertEqual(Counter(map(canonical, signs)), Counter(canonical(r) for r in current if neutral_or_sign(r)))
        self.assertEqual({row['substation'] for row in current if inside_cp_section(row) and 'substation' in row},
                         {'IMW1500'})
        for file in (self.root / SCENERY).glob('scenery_*.json'):
            self.assertFalse(any(row.get('map_location') == 'FRC1500' or row.get('substation') == 'FRC1500'
                                 for row in json.loads(file.read_bytes())), file.name)

    def test_shared_cp_approach_requires_frc_bytes(self):
        name = 'scenery_CW-MF[CP].json'
        prior = json.loads(gzip.decompress((self.root / 'audit/pre_frc_visual2.json.gz').read_bytes()))
        (self.root / SCENERY / name).write_bytes(prior[name].encode())
        errors = verify(self.root)['errors']
        self.assertIn('Accepted FRC payload differs: ' + name, errors)
        self.assertNotIn('Accepted CW payload differs: ' + name, errors)

    def test_corrupt_pre_cw_history_is_rejected(self):
        (self.root / 'audit/pre_cw_visual7.json.gz').write_bytes(b'broken')
        self.assertTrue(any('Invalid pre-CW snapshot' in e for e in verify(self.root)['errors']))

    def test_cw_superseded_assets_use_current_payloads(self):
        name = 'scenery_SM-CMS[SM].json'
        (self.root / SCENERY / name).write_bytes(self.pre_cw_bytes(name))
        self.assertIn('OWC Review3 review payload differs: ' + name, verify(self.root)['errors'])

    def edit_layout(self, change, name='scenery_GF.json'):
        path = self.root / SCENERY / name
        rows = json.loads(path.read_bytes())
        change(rows)
        path.write_text(json.dumps(rows))

    def layout(self, scene):
        return json.loads((self.root / SCENERY / f'scenery_{scene}.json').read_bytes())

    def test_owc_predecessor_restores_031(self):
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes())
        snapshot = self.root / 'audit/pre_owc_review3.json.gz'
        previous = json.loads(gzip.decompress(snapshot.read_bytes()))
        name = 'scenery_FF.json'
        imported = info['imw_refeed']['upstream_files_sha256'][(SCENERY / name).as_posix()]
        self.assertEqual(sha(previous[name].encode()), imported)
        previous[name] += ' '
        raw = gzip.compress(json.dumps(previous).encode(), mtime=0)
        snapshot.write_bytes(raw)
        info['owc_review3']['predecessor_sha256'] = sha(raw)
        manifest.write_text(json.dumps(info))
        self.assertIn('Invalid pre-OWC Review3 snapshot: v0.3.1 scenery bytes differ',
                      verify(self.root)['errors'])

    def test_harbor_feed_stops_at_i_and_gf_gap(self):
        def feed(name):
            return Counter(r['substation'] for r in self.layout(name) if 'substation' in r)
        self.assertEqual(feed('[HB]![GF]'), {'HB1500': 8})
        self.assertFalse(any('Neutral' in r.get('template_name', '') for r in self.layout('[HB]![GF]')))
        self.assertEqual(feed('GF-HB[GF]'), {'HB1500': 322})
        self.assertEqual(feed('[GF]![CME-IME]'), {'NEUTRAL': 14})
        self.assertEqual(feed('GF'), {'HB1500': 1, 'GF1500': 5, 'GF1100': 283})
        self.assertEqual(feed('GF-SM[GF]'), {'GF1500': 102})

    def test_ff_and_imw_supply_boundary(self):
        for name in ('FF', 'FF-OR[FF]', 'FF-IMW[FF]'):
            self.assertEqual({r['substation'] for r in self.layout(name) if 'substation' in r}, {'GF1500'})
        self.assertFalse(any(r.get('map_location') == 'FF1500' for r in self.layout('FF')))
        for name, feed in [('IMW-FF[IMW]', 'IMW1500'), ('[FF]![IMW]', 'NEUTRAL')]:
            self.assertEqual({r['substation'] for r in self.layout(name) if 'substation' in r}, {feed})

    def test_owc_water_gap_and_through_track(self):
        rows = self.layout('OWC')
        tower = (4715.32, 6292.19)
        ends = []
        for r in rows:
            if 'wire_type' not in r:
                continue
            a, b = wire_endpoints(r)
            # Distance from the fill point to the finite wire, including dead anchor tails.
            v = tuple(y-x for x, y in zip(a, b))
            t = sum((x-y)*z for x, y, z in zip(tower, a, v)) / r['length']**2
            q = tuple(x + max(0, min(1, t))*y for x, y in zip(a, v))
            self.assertGreater(math.dist(tower, q), 6.5)
            if r['wire_type'] == 'end_anchor_single' and math.dist(tower, b) < 10:
                ends.append(b)
        self.assertEqual(len(ends), 2)
        self.assertAlmostEqual(math.dist(*ends), 13.4, delta=.3)
        for i in (31, 32, 33, 34, 35):
            pole = rows[i]
            self.assertTrue(pole['cantilever_on_near_side'] and pole['cantilever_on_far_side'])
            self.assertTrue(any(r.get('steady_arm_type') in ('gantry', 'truss_gantry')
                                and math.dist((r['x'], r['z']), (pole['x'], pole['z'])) < 7
                                for r in rows))

    def test_cw_wye_and_transition(self):
        rows = self.layout('CW-SM[SM]')
        self.assertFalse(any(r.get('template_name') == 'PoleAnchor' and r['x'] == 3377024 for r in rows))
        tails = [r for r in rows if 3550000 < r['x'] < 3570000
                 and r.get('wire_type', '').startswith('end_anchor') and r['z'] > 5700000]
        self.assertEqual({r['wire_type'] for r in tails}, {'end_anchor_single', 'end_anchor_dual'})
        self.assertEqual({r['substation'] for r in tails}, {'SM1500'})
        self.assertEqual(sum(r.get('template_name') == 'PoleAnchor' and 3500000 < r['x'] < 3610000
                             and r['z'] > 5700000 for r in rows), 2)

    def test_short_registrations_on_intercity_routes(self):
        # Preserve the three yard locations at FRC and the three unaffected original SM masts.
        routes = ('CMS-SM[CMS]', 'CMS', 'CP-CW[IMW]', 'CS-CMS', 'CS-HB[CMS]', 'CW-SM[SM]',
                  'FRC-CP-OR', 'GF-HB[GF]', 'GF-SM[GF]', 'HB-CS[HB]', 'HB-GF[HB]', 'HB-SM[HB]',
                  'IME-GF[CME-IME]', 'IMW-MF[IMW]', 'SM-CMS[SM]', 'SM-HB[SM]', '[CMS]![SM]',
                  '[GF]![CME-IME]', '[HB]![CMS]', '[HB]![SM]', 'IMW-FF[IMW]', '[FF]![IMW]', 'FF-IMW[FF]')
        remaining = [(row['x'], row['z']) for name in routes for row in self.layout(name)
                     if row.get('steady_arm_type') == 'cantilever' and row.get('cantilever_type') == 'InwardsOuter']
        self.assertCountEqual(remaining, [
            (5724410, 8697882), (5699478, 8647145), (5868441, 8893829),
            (10910058, 3570889), (10891493, 3595396), (8926617, 5205078),
            (9325246, 5255632),
        ])

    @staticmethod
    def shaft(row):
        fx, fz = forward_xz(row)
        return row['x']/1000 + 2.2*fz, row['z']/1000 - 2.2*fx

    def test_neutral_boards_follow_masts(self):
        west = self.layout('[CMS]![SM]')
        east = self.layout('[HB]![CMS]')
        for a, b, pole in [(west[22], west[24], self.layout('SM-CMS[SM]')[2]),
                           (east[28], east[24], self.layout('HB-CS[HB]')[267]),
                           (east[25], east[27], east[14])]:
            self.assertEqual([r['template_name'] for r in (a, b)],
                             ['Signs/NeutralEndOtherSide', 'Signs/NeutralBeginOtherSide'])
            for board in (a, b):
                self.assertLess(math.dist(self.shaft(board), self.shaft(pole)), .001)
            self.assertLess(sum(x*y for x, y in zip(forward_xz(a), forward_xz(b))), -.999)
        self.assertFalse(east[14]['anchored'])
        old = self.layout('CS-HB[CMS]')[2]
        self.assertAlmostEqual(math.dist(self.shaft(old), self.shaft(east[14])), 16.4, delta=.1)

    def test_river_turnout_one_mast_two_registrations(self):
        cs, sm = self.layout('HB-CS[HB]'), self.layout('HB-SM[HB]')
        local = [r for r in cs + sm + self.layout('SM-HB[SM]')
                 if math.dist((r['x']/1000, r['z']/1000), (11569.24, 3062.20)) < 3]
        poles = [r for r in local if r.get('pole_type') == 'Ground']
        self.assertEqual(len(poles), 1)
        self.assertLess(math.dist(self.shaft(poles[0]), (11570.266, 3064.141)), .001)
        self.assertCountEqual([r['steady_arm_type'] for r in local if 'steady_arm_type' in r],
                              ['yard_jaw', 'cantilever'])
        self.assertEqual(cs[357]['steady_arm_type'], 'yard_jaw')
        joint = wire_endpoints(cs[384])[0]
        self.assertLess(math.dist(wire_endpoints(cs[373])[1], joint), .001)
        self.assertLess(math.dist(joint, (cs[357]['x']/1000, cs[357]['z']/1000)), .006)
        self.assertAlmostEqual(math.dist(joint, wire_endpoints(sm[80])[0]), .85, delta=.002)

    def test_hb_gf_runoffs_on_full_masts_and_no_j_hardware(self):
        gf = self.layout('GF-HB[GF]')
        for line, old, new in [(953, 719, 717), (579, 279, 282)]:
            self.assertFalse(gf[old]['anchored'])
            self.assertTrue(gf[new]['anchored'])
            self.assertEqual(gf[new+1]['steady_arm_type'], 'cantilever')
            self.assertEqual(gf[line+1]['template_name'], 'PoleAnchor')
            post = self.shaft(gf[new])
            self.assertLess(math.dist(post, self.shaft(gf[line+1])), .001)
            self.assertAlmostEqual(math.dist(post, wire_endpoints(gf[line])[1]), .073, delta=.001)
        platform = [r for r in gf + self.layout('[HB]![GF]') + self.layout('HB-GF[HB]')
                    if 11653000 < r['x'] < 11802000 and 7255000 < r['z'] < 7446000]
        self.assertFalse(any(r.get('template_name') == 'PoleAnchor' or r.get('anchored')
                             or 'anchor' in r.get('wire_type', '') for r in platform))
        self.assertEqual(sum(r.get('pole_type') == 'Ground' for r in platform), 9)

    def test_imw_throats_and_owc_turnout_connections(self):
        yard, east = self.layout('IMW'), self.layout('IMW-FF[IMW]')
        self.assertEqual([r['tracks'] for r in yard + east if 'tracks' in r and
                          math.dist((r['x']/1000, r['z']/1000), (2271, 13171)) < 6], [3])
        for arm, support in ((yard[50], yard[28]), (east[173], east[2])):
            self.assertEqual(arm['steady_arm_type'], 'gantry')
            self.assertEqual(support['pole_type'], 'Bracket')
        for pole, start in [(yard[51], (1896.625, 13604.986)), (yard[70], (1896.264, 13604.640))]:
            fx, fz = forward_xz(pole)
            self.assertLess(math.dist((pole['x']/1000, pole['z']/1000),
                                      (start[0]+fz, start[1]-fx)), .001)
        owc, cw = self.layout('OWC'), self.layout('CW-SM[SM]')
        self.assertFalse(cw[704]['anchored'])
        for line, post in [(owc[253], cw[706]), (owc[273], owc[36])]:
            self.assertTrue(post['anchored'])
            self.assertAlmostEqual(math.dist(wire_endpoints(line)[1], self.shaft(post)), .073, delta=.003)
        # Registration on the relocated western mast is 0.3 m towards the post.
        fx, fz = forward_xz(cw[707])
        self.assertEqual(cw[707]['cantilever_type'], 'Inner')
        grip = (cw[707]['x']/1000 + .3*fz, cw[707]['z']/1000 - .3*fx)
        for joint in (wire_endpoints(owc[172])[0], wire_endpoints(cw[740])[1]):
            self.assertLess(math.dist(joint, grip), .001)
        for left, right, arm, kind in [(188, 272, 270, 'gantry_shared_jaw'), (272, 273, 271, 'yard_jaw')]:
            end = wire_endpoints(owc[left])[1]
            self.assertLess(math.dist(end, wire_endpoints(owc[right])[0]), .001)
            self.assertEqual(owc[arm]['steady_arm_type'], kind)
            self.assertLess(math.dist(end, (owc[arm]['x']/1000, owc[arm]['z']/1000)), .002)

    def test_owc_relocated_anchor_sets_and_fuel_stop(self):
        owc, cw = self.layout('OWC'), self.layout('CW-SM[SM]')
        masts = [self.shaft(r) for r in owc + cw if r.get('pole_type') == 'Ground']
        for bare in [(4808.034, 6270.541), (4768.259, 6265.761), (4728.299, 6261.665)]:
            self.assertGreater(min(math.dist(p, bare) for p in masts), .5)
        for mast, i, target in [(cw[706], 253, (4452.630, 6244.610)),
                                (owc[261], 262, (5219.331, 6338.177))]:
            line, stay = owc[i:i+2]
            self.assertTrue(mast['anchored'])
            self.assertEqual(line['wire_type'], 'end_anchor_single')
            self.assertEqual(line['substation'], 'SM1500')
            self.assertEqual(stay['template_name'], 'PoleAnchor')
            self.assertLess(math.dist(self.shaft(mast), target), .002)
            self.assertLess(math.dist(self.shaft(stay), self.shaft(mast)), .001)
            self.assertLess(math.dist(forward_xz(stay), forward_xz(line)), 1e-6)
            self.assertAlmostEqual(math.dist(wire_endpoints(line)[1], self.shaft(mast)), .073, delta=.002)

    def test_ring_jaws_and_short_frc_bridge(self):
        ring = self.layout('SM-HB[SM]')
        for x, z in ((6727.878, 5284.891), (6762.465, 5264.481)):
            nearby = [r for r in ring if math.hypot(r['x']/1000-x, r['z']/1000-z) < .8]
            self.assertEqual(sum(r.get('steady_arm_type') == 'yard_jaw' for r in nearby), 1)
            self.assertEqual(sum(r.get('steady_arm_type') == 'cantilever' for r in nearby), 1)
        bridge = [r for r in self.layout('FRC-CP-OR') if r.get('pole_type') == 'Bridge'
                  and 5613000 < r['x'] < 5625500 and 8440000 < r['z'] < 8530000]
        self.assertEqual(len(bridge), 4)


    def test_accepted_network_passes(self):
        self.assertTrue(verify(self.root)['passed'])

    def test_changed_position_is_rejected(self):
        self.edit_layout(lambda rows: rows[1].update(y=rows[1]['y'] + .01))
        self.assertIn('OWC Review3 review payload differs: scenery_GF.json', verify(self.root)['errors'])

    def test_changed_original_overlay_position_is_rejected(self):
        self.edit_layout(lambda rows: rows[1].update(y=rows[1]['y'] + .01), 'scenery_CMS.json')
        errors = verify(self.root)['errors']
        self.assertIn('OWC Review3 review payload differs: scenery_CMS.json', errors)

    def test_duplicate_object_is_rejected(self):
        self.edit_layout(lambda rows: rows.append(rows[-1].copy()))
        errors = verify(self.root)['errors']
        self.assertTrue(any('multiplicities' in e for e in errors))

    def test_missing_object_is_rejected(self):
        self.edit_layout(lambda rows: rows.pop())
        self.assertFalse(verify(self.root)['passed'])

    def test_wrong_bundle_is_rejected(self):
        path = self.root / SCENERY / 'scenery_GF-SM[GF].json.meta'
        path.write_text(path.read_text().replace('assetBundleName: catenary', 'assetBundleName: wrong'))
        self.assertTrue(any('Unity metadata' in e for e in verify(self.root)['errors']))

    def test_duplicate_mapping_is_rejected(self):
        path = self.root / 'audit/network_6m.json'
        data = json.loads(path.read_bytes())
        data['source_mapping'].append(data['source_mapping'][0])
        path.write_text(json.dumps(data))
        self.assertTrue(any('Duplicate mapping' in e for e in verify(self.root)['errors']))

    def test_retired_monolith_is_rejected(self):
        folder = self.root / 'Scenery'
        folder.mkdir()
        (folder / 'Scenery_GF_Station_Transit.json').write_text('[]')
        self.assertTrue(any('Retired monolith' in e for e in verify(self.root)['errors']))

    def test_cp_reviewed_geometry_survives_inventory_refresh(self):
        path = self.root / SCENERY / 'scenery_CP.json'
        rows = json.loads(path.read_bytes())
        rows[-1]['y'] += .1
        path.write_text(json.dumps(rows))
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes())
        info['assets'][path.name]['sha256'] = sha(path.read_bytes())
        layouts = {p.name: json.loads(p.read_bytes()) for p in (self.root / SCENERY).glob('*.json')}
        info['canonical_network_sha256'] = network_digest(layouts)
        manifest.write_text(json.dumps(info))
        self.assertTrue(any('Accepted CP payload differs' in e for e in verify(self.root)['errors']))

    def test_cp_archive_exact_comparison(self):
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes())
        cp = info['cp_approaches']
        prior = json.loads(gzip.decompress((self.root / info['imw_mf']['cp_predecessor_path']).read_bytes()))
        archive_path = self.root / 'accepted-cp.zip'
        with zipfile.ZipFile(archive_path, 'w') as archive:
            for name, entry in cp['sources'].items():
                raw = prior[name].encode() if entry.get('superseded_by') else self.pre_cw_bytes(entry['target'])
                archive.writestr(cp['accepted_archive_root'] + name, raw)
        cp['accepted_archive_sha256'] = sha(archive_path.read_bytes())
        manifest.write_text(json.dumps(info))
        result = verify(self.root, cp_accepted_zip=archive_path)
        self.assertTrue(result['passed'], result['errors'])
        self.assertTrue(result['cp_archive_comparison'])
        self.assertEqual(result['cp_approach_sources_verified'], 8)

    def test_changed_imw_payload_is_rejected_after_inventory_refresh(self):
        path = self.root / SCENERY / 'scenery_MF-Military.json'
        rows = json.loads(path.read_bytes()); rows[-1]['y'] += .1
        path.write_text(json.dumps(rows))
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes())
        info['assets'][path.name]['sha256'] = sha(path.read_bytes())
        layouts = {p.name: json.loads(p.read_bytes()) for p in (self.root / SCENERY).glob('*.json')}
        info['canonical_network_sha256'] = network_digest(layouts)
        manifest.write_text(json.dumps(info))
        self.assertTrue(any('Accepted IMW-MF payload differs' in e for e in verify(self.root)['errors']))

    def test_cp_predecessor_corruption_is_rejected(self):
        (self.root / 'audit/cp_pre_imw_mf.json.gz').write_bytes(b'broken')
        self.assertTrue(any('Invalid CP predecessor' in e for e in verify(self.root)['errors']))

    def test_cp_supersession_cannot_hide_unrelated_geometry(self):
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes())
        info['cp_approaches']['sources']['scenery_cp.json']['superseded_by'] = 'imw-mf-visual8'
        manifest.write_text(json.dumps(info))
        self.assertTrue(any('Invalid CP supersession' in e for e in verify(self.root)['errors']))

    def test_imw_archive_exact_comparison(self):
        manifest = self.root / 'audit/network_6m.json'
        info = json.loads(manifest.read_bytes()); imw = info['imw_mf']
        archive_path = self.root / 'accepted-imw.zip'
        with zipfile.ZipFile(archive_path, 'w') as archive:
            for name, entry in imw['sources'].items():
                archive.writestr(imw['accepted_archive_root'] + name, self.pre_cw_bytes(entry['target']))
        imw['accepted_archive_sha256'] = sha(archive_path.read_bytes())
        manifest.write_text(json.dumps(info))
        result = verify(self.root, imw_mf_accepted_zip=archive_path)
        self.assertTrue(result['passed'], result['errors'])
        self.assertEqual(result['imw_mf_sources_verified'], 12)
        self.assertTrue(result['imw_mf_archive_comparison'])

    def test_wrong_imw_archive_is_rejected(self):
        path = self.root / 'wrong.zip'; path.write_bytes(b'wrong')
        self.assertTrue(any('Expected the accepted IMW-MF' in e for e in verify(self.root, imw_mf_accepted_zip=path)['errors']))

    def test_wrong_cp_archive_is_rejected(self):
        archive_path = self.root / 'wrong.zip'
        archive_path.write_bytes(b'not the reviewed archive')
        result = verify(self.root, cp_accepted_zip=archive_path)
        self.assertTrue(any('Expected the accepted CP-' in e for e in result['errors']))


if __name__ == '__main__':
    unittest.main()

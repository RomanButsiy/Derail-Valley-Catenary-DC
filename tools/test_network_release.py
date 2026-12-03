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
        (self.root / 'audit').mkdir()
        shutil.copy2(ROOT / 'audit/network_6m.json', self.root / 'audit/network_6m.json')
        shutil.copy2(ROOT / 'audit/cp_pre_imw_mf.json.gz', self.root / 'audit/cp_pre_imw_mf.json.gz')
        shutil.copy2(ROOT / 'audit/pre_cw_visual7.json.gz', self.root / 'audit/pre_cw_visual7.json.gz')
        shutil.copy2(ROOT / 'audit/pre_frc_visual2.json.gz', self.root / 'audit/pre_frc_visual2.json.gz')
        shutil.copy2(ROOT / 'audit/pre_imw_refeed.json.gz', self.root / 'audit/pre_imw_refeed.json.gz')
        shutil.copy2(ROOT / 'audit/pre_cs_yards.json.gz', self.root / 'audit/pre_cs_yards.json.gz')
        shutil.copytree(ROOT / SCENERY, self.root / SCENERY)

    def test_cs_yards_restore_previous_layouts(self):
        info = json.loads((self.root / 'audit/network_6m.json').read_bytes())['cs_yards']
        path = self.root / 'audit/pre_cs_yards.json.gz'
        before = json.loads(gzip.decompress(path.read_bytes()))
        self.assertEqual(set(before), set(info['replaced_assets']))
        for name, data in before.items():
            self.assertEqual(sha(data.encode()), info['previous_layouts_sha256'][name])
        path.write_bytes(b'broken')
        self.assertTrue(any('Invalid pre-CS snapshot' in e for e in verify(self.root)['errors']))

    def test_underdeck_footbridges_are_scoped_to_cs_and_harbor(self):
        mounts = []
        bridge_spans = []
        for path in (self.root / SCENERY).glob('*.json'):
            for row in json.loads(path.read_bytes()):
                if row.get('wire_type') == 'plain_dual_underdeck':
                    bridge_spans.append((path.name, row))
                if row.get('kind') == 'underdeck':
                    self.assertEqual(row['pole_type'], 'BridgeInsulators')
                    mounts.append((path.name, row['x'], row['z'], round(row['y'], 6)))
        self.assertEqual(sorted(mounts), [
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
        for name, _, _, height in mounts:
            deck_origin = 136.1 if name == 'scenery_CS.json' else 113.569336
            self.assertAlmostEqual(deck_origin - height, 0.757336, places=5)

    def harbor_additions(self):
        release = json.loads((self.root / 'audit/network_6m.json').read_bytes())
        passenger = release['hb_passenger']
        rows = json.loads((self.root / SCENERY / passenger['source_asset']).read_bytes())
        end = len(rows) - release['hb_military']['new_objects']
        return rows[end - passenger['new_objects']:end]

    def pre_cw_bytes(self, target):
        for snapshot in ('pre_cw_visual7.json.gz', 'pre_frc_visual2.json.gz', 'pre_imw_refeed.json.gz'):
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
        self.assertEqual(expected, Counter(canonical(row) for row in current if neutral_or_sign(row)))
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
        self.assertIn('Accepted CW payload differs: ' + name, verify(self.root)['errors'])

    def edit_layout(self, change):
        path = self.root / SCENERY / 'scenery_GF.json'
        rows = json.loads(path.read_bytes())
        change(rows)
        path.write_text(json.dumps(rows))

    def test_accepted_network_passes(self):
        self.assertTrue(verify(self.root)['passed'])

    def test_changed_position_is_rejected(self):
        self.edit_layout(lambda rows: rows[1].update(y=rows[1]['y'] + .01))
        errors = verify(self.root)['errors']
        self.assertTrue(any('reconstruction differs' in e for e in errors))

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

"""Development cases for compact placement, separate from unseen transfer maps."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import map_compact
from map_layout import (WIDTH, GUTTER, LayoutRefusal, build, constraints, direction_violations,
                        expanded_arcs, make_connections, place)
from test_map_layout import document, edge, square


def compact(data):
    return map_compact.compact_place(data, constraints(data), make_connections(expanded_arcs(data)), WIDTH, 80, GUTTER)


def footprint(rooms):
    return (max(r['x'] for r in rooms.values()) - min(r['x'] for r in rooms.values()) + WIDTH) * (max(r['y'] for r in rooms.values()) - min(r['y'] for r in rooms.values()) + 80)


class CompactTests(unittest.TestCase):
    def test_rank_reuse_preserves_branches(self):
        data = document(('A', 'B', 'C', 'D', 'E', 'F'))
        data['exits'] = [edge('A', 'east', 'B'), edge('A', 'south', 'C'), edge('B', 'south', 'D'),
                         edge('C', 'south', 'E'), edge('D', 'east', 'F')]
        seed = {r['id']: (i, i) for i, r in enumerate(data['rooms'])}
        old = place(data, seed, expanded_arcs(data), 80)
        rooms, report = compact(data)
        self.assertLess(footprint(rooms), footprint(old))
        self.assertEqual(direction_violations(data, rooms), [])
        self.assertEqual(len({(r['x'], r['y']) for r in rooms.values()}), 6)
        self.assertEqual(report['strategy'], 'compact-v1')

    def test_repairable_collision_and_determinism(self):
        data = document(('A', 'B', 'C', 'D', 'E'))
        data['exits'] = [edge('A', 'east', 'B'), edge('A', 'south', 'D'), edge('B', 'south', 'C'), edge('D', 'east', 'E')]
        original = copy.deepcopy(data)
        rooms, report = compact(data)
        self.assertGreater(report['separations'], 0)
        self.assertEqual(compact(data), (rooms, report))
        self.assertEqual(data, original)
        self.assertEqual(direction_violations(data, rooms), [])
        self.assertEqual(len({(r['x'], r['y']) for r in rooms.values()}), 5)

    def test_collision_with_locked_x_axis(self):
        data = document(('A', 'B', 'C'))
        data['exits'] = [edge('A', 'south', 'B'), edge('C', 'north', 'A')]
        rooms, report = compact(data)
        self.assertEqual(report['separations'], 1)
        self.assertEqual(len({r['x'] for r in rooms.values()}), 1)
        self.assertNotEqual(rooms['B']['y'], rooms['C']['y'])
        self.assertEqual(direction_violations(data, rooms), [])

    def test_true_impossibilities_remain_refusals(self):
        cycle = document(('A', 'B'))
        cycle['exits'] = [edge('A', 'east', 'B'), edge('B', 'east', 'A')]
        with self.assertRaisesRegex(ValueError, 'contradictory x'):
            compact(cycle)
        forced = document()
        forced['exits'] = [edge('A', 'east', 'B'), edge('C', 'west', 'A'), edge('B', 'north', 'D'), edge('C', 'north', 'D')]
        with self.assertRaisesRegex(ValueError, 'compass equalities force'):
            compact(forced)

    def test_budget_fallback_is_visible_and_safe(self):
        data = document(('A', 'B', 'C'))
        data['exits'] = [edge('A', 'south', 'B'), edge('C', 'north', 'A')]
        with patch.object(map_compact, 'MAX_SEPARATIONS', 0):
            rooms, report = compact(data)
        self.assertEqual(report['separations'], 0)
        self.assertTrue(report['blocks'][0]['ordinal_budget_fallback'])
        self.assertEqual(direction_violations(data, rooms), [])
        self.assertEqual(len({(r['x'], r['y']) for r in rooms.values()}), 3)

    def test_gated_constraints_and_soft_other_links(self):
        data = document(('A', 'B', 'C', 'D'))
        data['regions'].append({'id': 'other', 'name': 'Other'})
        data['rooms'][-1]['region'] = 'other'
        data['exits'] = [edge('A', 'east', 'B', kind='action', state='dynamic', trigger='Open gate'),
                         edge('B', 'south', 'C', layout='listed', layout_reason='Bent corridor'),
                         edge('C', 'east', 'D'), edge('D', 'up', 'A')]
        data['transitions'] = [{'id': 'fall', 'from': 'B', 'kind': 'forced', 'trigger': 'Enter', 'outcomes': [{'to': 'C', 'description': 'Fall'}]}]
        rooms, report = compact(data)
        self.assertEqual(len(constraints(data)), 1)
        self.assertEqual(sorted(len(b['rooms']) for b in report['blocks']), [1, 1, 2])
        self.assertGreater(rooms['B']['x'], rooms['A']['x'])
        self.assertEqual(rooms['B']['y'], rooms['A']['y'])

    def test_portal_alignment_and_translation_bound(self):
        data = document()
        data['regions'].append({'id': 'other', 'name': 'Other'})
        for room in data['rooms'][2:]:
            room['region'] = 'other'
        data['exits'] = [edge('A', 'east', 'B'), edge('C', 'north', 'D'), edge('B', 'east', 'C')]
        rooms, report = compact(data)
        self.assertGreater(rooms['C']['x'], rooms['B']['x'])
        self.assertEqual(rooms['C']['y'], rooms['B']['y'])
        self.assertTrue(all(t['trials'] <= 64 for t in report['packing_trials']))
        self.assertEqual(direction_violations(data, rooms), [])

    def test_reciprocal_and_random_portal_weights(self):
        data = document(('A', 'B', 'C'))
        data['exits'] = [edge('A', 'east', 'B'), edge('B', 'west', 'A'),
                         edge('C', 'out', 'A', kind='random', outcomes=['A', 'B'])]
        links = map_compact.portals(data, make_connections(expanded_arcs(data)), {'A': 0, 'B': 1, 'C': 2})
        self.assertEqual(len(links), 3)
        self.assertEqual(sum(link[2] for link in links), 4.5)

    def test_custom_vector_and_isolated_rooms(self):
        data = document(('A', 'B', 'C'))
        data['directions'] = [{'id': 'flow', 'label': 'WITH CURRENT', 'class': 'planar', 'dx': -1, 'dy': 0}]
        data['exits'] = [edge('A', 'flow', 'B')]
        rooms, report = compact(data)
        self.assertLess(rooms['B']['x'], rooms['A']['x'])
        self.assertEqual(direction_violations(data, rooms), [])
        self.assertEqual(len(report['blocks']), 2)
        self.assertEqual(len({(r['x'], r['y']) for r in rooms.values()}), 3)

    def test_export_integration_and_legacy_default(self):
        data = square()
        raw = json.dumps(data).encode()
        results = []
        with tempfile.TemporaryDirectory() as temporary:
            for name, kwargs in [('default', {}), ('explicit', {'placement': 'legacy'}), ('compact', {'placement': 'compact'})]:
                path = Path(temporary) / name
                path.mkdir()
                report = build(data, raw, path, **kwargs)
                self.assertTrue(report['metrics']['topology']['pass'])
                self.assertEqual(report['metrics']['direction_violations'], [])
                results.append((path / 'layout.json').read_bytes())
            self.assertEqual(results[0], results[1])
            self.assertEqual(json.loads(results[2])['placement']['strategy'], 'compact-v1')
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(LayoutRefusal, 'unknown placement'):
                build(data, raw, Path(temporary), placement='unknown')


if __name__ == '__main__':
    unittest.main()

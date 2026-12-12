"""Additive checks for bounded endpoint swaps; existing tests are unchanged."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from map_docking import fan_out
from map_geometry import connection_relations, measure
from map_refinement import PROTECTED, acceptable, affected_findings, refine_docking


def inverted_routes():
    rooms = {"A": {"x": 0, "y": 0, "w": 208, "h": 80},
             "B": {"x": 400, "y": -160, "w": 208, "h": 80},
             "C": {"x": 400, "y": 160, "w": 208, "h": 80}}
    lines = []
    for number, (target, port, sign) in enumerate((("B", "ese", -1), ("C", "ene", 1))):
        lines.append({"id": f"c{number}", "from": "A", "to": target,
                      "start_label": "OUT", "end_label": "", "exceptional": True,
                      "start_port": port, "end_port": "w",
                      "start_backend_port": "e", "end_backend_port": "w",
                      "start_fan_margin": 24 + 2 * number, "end_fan_margin": 24,
                      "points": [[104, 0], [180, sign * 100], [296, sign * 160]]})
    backend = {line["id"]: copy.deepcopy(line["points"]) for line in lines}
    fan_out(rooms, lines)
    return rooms, lines, backend


class RefinementTests(unittest.TestCase):
    def test_inverted_endpoint_negative_control_and_improvement(self):
        rooms, lines, backend = inverted_routes()
        original_rooms, original_backend, original_lines = copy.deepcopy((rooms, backend, lines))
        before = affected_findings(rooms, lines, [])
        self.assertTrue(before["route_crossings"], "negative control must contain an actual crossing")
        self.assertFalse(before["label_label_overlaps"])
        report = refine_docking(rooms, lines, backend)
        after = affected_findings(rooms, lines, [])
        self.assertLess(len(after["route_crossings"]), len(before["route_crossings"]))
        self.assertTrue(acceptable(before, after))
        self.assertEqual(report["after"], [len(after["route_crossings"]), after["proper_intersections"]])
        self.assertEqual(rooms, original_rooms)
        self.assertEqual(backend, original_backend)
        for line, original in zip(lines, original_lines):
            for key in ("id", "from", "to", "start_label", "end_label", "exceptional", "start_fan_margin", "end_fan_margin"):
                self.assertEqual(line[key], original[key])

    def test_pair_count_tie_can_reduce_two_endpoint_crossings(self):
        before = {key: set() for key in PROTECTED}
        before.update(route_crossings={("a", "b")}, proper_intersections=2)
        after = copy.deepcopy(before)
        after["proper_intersections"] = 1
        self.assertTrue(acceptable(before, after))
        self.assertFalse(acceptable(before, before))
        after["route_crossings"].add(("a", "c"))
        self.assertFalse(acceptable(before, after))

    def test_new_protected_findings_reject_even_a_crossing_improvement(self):
        before = {key: set() for key in PROTECTED}
        before.update(route_crossings={("a", "b")}, proper_intersections=2)
        for key in PROTECTED:
            after = copy.deepcopy(before)
            after["route_crossings"] = set()
            after["proper_intersections"] = 0
            after[key].add(("new", "finding"))
            self.assertFalse(acceptable(before, after), key)

    def test_incremental_pair_metrics_match_full_measurement(self):
        rooms, lines, _backend = inverted_routes()
        extra = copy.deepcopy(lines[0])
        extra.update(id="distant", points=[[900, 900], [1000, 1000]])
        lines.append(extra)
        full = measure(rooms, lines)
        local = affected_findings(rooms, lines[:1], lines[1:])
        for key in ("route_crossings", "route_contacts", "shared_route_segments"):
            expected = {tuple(sorted(pair)) for pair in full[key] if "c0" in pair}
            self.assertEqual(local[key], expected)
        self.assertEqual(local["proper_intersections"], sum(connection_relations(lines[0], other)["crossing"] for other in lines[1:]))

    def test_deterministic_and_bounded(self):
        rooms, lines, backend = inverted_routes()
        a, b = copy.deepcopy(lines), copy.deepcopy(lines)
        self.assertEqual(refine_docking(rooms, a, backend), refine_docking(rooms, b, backend))
        self.assertEqual(a, b)
        with patch("map_refinement.MAX_TRIALS", 1):
            report = refine_docking(rooms, copy.deepcopy(lines), backend)
        self.assertEqual(report["trials"], 1)
        self.assertLessEqual(tuple(report["after"]), tuple(report["before"]))

    def test_ordinary_endpoints_are_not_reassigned(self):
        rooms, lines, backend = inverted_routes()
        for line in lines:
            line["exceptional"] = False
        original = copy.deepcopy(lines)
        report = refine_docking(rooms, lines, backend)
        self.assertEqual(lines, original)
        self.assertEqual(report["trials"], 0)
        self.assertTrue(report["before"][0])

    def test_crossing_free_geometry_is_left_alone(self):
        rooms, lines, backend = inverted_routes()
        lines.pop()
        original = copy.deepcopy(lines)
        report = refine_docking(rooms, lines, backend)
        self.assertEqual(report["trials"], 0)
        self.assertEqual(lines, original)


if __name__ == "__main__":
    unittest.main()

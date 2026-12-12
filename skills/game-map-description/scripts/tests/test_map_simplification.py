"""Additive checks for a single guarded middle-span shortcut."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from map_geometry import label_box, segment_relation
from map_refinement import PROTECTED, affected_findings
from map_simplification import label_contact, route_stats, simplify_routes


def detour():
    rooms = {"A": {"x": 0, "y": 0, "w": 20, "h": 20},
             "B": {"x": 200, "y": 0, "w": 20, "h": 20}}
    lines = [{"id": "c0", "from": "A", "to": "B", "exceptional": True,
              "start_port": "e", "end_port": "w", "start_label": "UP", "end_label": "IN",
              "forward": [{"kind": "conditional", "condition": "key held"}], "reverse": [],
              "points": [[10, 0], [40, 0], [40, 60], [160, 60], [160, 0], [190, 0]]}]
    return rooms, lines


class SimplificationTests(unittest.TestCase):
    def test_positive_and_exact_endpoint_semantic_identity(self):
        rooms, lines = detour()
        original_rooms, original = copy.deepcopy((rooms, lines))
        old = affected_findings(rooms, lines, [])
        report = simplify_routes(rooms, lines)
        new = affected_findings(rooms, lines, [])
        self.assertEqual(len(report["accepted"]), 1)
        self.assertEqual(report["before"], {"length": 300.0, "bends": 4})
        self.assertEqual(report["after"], {"length": 180.0, "bends": 0})
        self.assertTrue(all(new[key] <= old[key] for key in PROTECTED))
        self.assertEqual(new["route_crossings"], old["route_crossings"])
        self.assertEqual(rooms, original_rooms)
        self.assertEqual(lines[0]["points"][:2], original[0]["points"][:2])
        self.assertEqual(lines[0]["points"][-2:], original[0]["points"][-2:])
        self.assertEqual({k: v for k, v in lines[0].items() if k != "points"},
                         {k: v for k, v in original[0].items() if k != "points"})

    def test_room_obstacle_rejects_clear_length_win(self):
        rooms, lines = detour()
        rooms["blocker"] = {"x": 100, "y": 0, "w": 20, "h": 20}
        original = copy.deepcopy(lines)
        self.assertFalse(simplify_routes(rooms, lines)["accepted"])
        self.assertEqual(lines, original)

    def test_new_crossing_rejected(self):
        rooms, lines = detour()
        rooms.update(C={"x": 100, "y": -40, "w": 20, "h": 20},
                     D={"x": 100, "y": 40, "w": 20, "h": 20})
        lines.append({"id": "other", "from": "C", "to": "D", "start_port": "s", "end_port": "n",
                      "start_label": "", "end_label": "", "points": [[100, -30], [100, 30]]})
        old = affected_findings(rooms, lines, [])
        self.assertFalse(old["route_crossings"])
        self.assertEqual(segment_relation([40, 0], [160, 0], [100, -30], [100, 30]), "crossing")
        original = copy.deepcopy(lines)
        self.assertFalse(simplify_routes(rooms, lines)["accepted"])
        self.assertEqual(lines, original)

    def test_label_background_rejected_even_without_room_collision(self):
        rooms, lines = detour()
        rooms["C"] = {"x": 100, "y": -30, "w": 20, "h": 20}
        # Its south-dock label lies on the proposed chord; the room does not.
        lines.append({"id": "label", "from": "C", "to": "C", "start_port": "s", "end_port": "s",
                      "start_label": "DOWN", "end_label": "", "points": [[100, -20], [100, -15]]})
        self.assertTrue(label_contact([40, 0], [160, 0], label_box([100, -20], "s", "DOWN")))
        original = copy.deepcopy(lines)
        self.assertFalse(simplify_routes(rooms, lines)["accepted"])
        self.assertEqual(lines, original)

    def test_label_boundary_contact_counts(self):
        self.assertTrue(label_contact([0, 9], [30, 9], [10, 10, 20, 20]))
        self.assertFalse(label_contact([0, 8], [30, 8], [10, 10, 20, 20]))

    def test_self_loop_and_no_gain_are_left_alone(self):
        rooms, lines = detour()
        lines[0]["to"] = "A"
        original = copy.deepcopy(lines)
        self.assertEqual(simplify_routes(rooms, lines)["trials"], 0)
        self.assertEqual(lines, original)
        rooms, lines = detour()
        lines[0]["points"] = [[10, 0], [40, 0], [80, 0], [120, 0], [160, 0], [190, 0]]
        original = copy.deepcopy(lines)
        self.assertFalse(simplify_routes(rooms, lines)["accepted"])
        self.assertEqual(lines, original)

    def test_backtracking_and_zero_segments_in_bend_count(self):
        self.assertEqual(route_stats([[0, 0], [10, 0], [10, 0], [5, 0]])["bends"], 1)
        self.assertEqual(route_stats([[0, 0], [10, 0], [10, 0], [20, 0]])["bends"], 0)

    def test_deterministic_and_global_trial_bound(self):
        rooms, lines = detour()
        a, b = copy.deepcopy(lines), copy.deepcopy(lines)
        self.assertEqual(simplify_routes(rooms, a), simplify_routes(rooms, b))
        self.assertEqual(a, b)
        for number in range(1, 4):
            extra = copy.deepcopy(lines[0])
            extra["id"] = f"c{number}"
            lines.append(extra)
        with patch("map_simplification.MAX_TRIALS", 2):
            report = simplify_routes(rooms, lines)
        self.assertEqual(report["trials"], 2)
        self.assertTrue(report["budget_exhausted"])


if __name__ == "__main__":
    unittest.main()

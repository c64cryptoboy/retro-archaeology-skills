"""Development and negative-control tests, separate from held-out evaluation."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from map_geometry import boxes_overlap, hits_box, segment_relation
from map_layout import LayoutRefusal, build, constraints, direction_violations, make_connections, expanded_arcs
from trizbort_export import audit_trizbort


def document(ids=("A", "B", "C", "D")):
    return {"format": "game-map-description-v1", "title": "Development square",
            "regions": [{"id": "world", "name": "World"}],
            "rooms": [{"id": key, "name": "Room " + key, "region": "world"} for key in ids], "exits": []}


def edge(source, direction, target, **extra):
    return {"from": source, "direction": direction, "to": target, **extra}


def square():
    data = document()
    data["exits"] = [edge("A", "east", "B"), edge("B", "west", "A"), edge("A", "south", "C"), edge("C", "north", "A"),
                     edge("B", "south", "D"), edge("D", "north", "B"), edge("C", "east", "D"), edge("D", "west", "C")]
    return data


class LayoutTests(unittest.TestCase):
    def generate(self, data, adjustments=None):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name)
        raw = json.dumps(data).encode()
        original = copy.deepcopy(data)
        report = build(data, raw, path, adjustments)
        self.assertEqual(data, original)
        return path, report

    def test_square_and_determinism(self):
        first, report = self.generate(square())
        second, other = self.generate(square())
        self.assertEqual(report["status"], "candidate")
        self.assertTrue(report["metrics"]["topology"]["pass"])
        self.assertEqual(report["metrics"]["topology"]["expected_arcs"], 8)
        self.assertEqual((first / "layout.json").read_bytes(), (second / "layout.json").read_bytes())
        self.assertEqual((first / "map.trizbort").read_bytes(), (second / "map.trizbort").read_bytes())

    def test_mismatched_return_and_xml_escaping(self):
        data = document(("A&1", "B<2"))
        data["exits"] = [edge("A&1", "east", "B<2", layout="listed", layout_reason="Direction mismatch"),
                         edge("B<2", "east", "A&1", layout="listed", layout_reason="Direction mismatch")]
        path, report = self.generate(data)
        self.assertTrue(report["metrics"]["topology"]["pass"])
        self.assertEqual(report["counts"]["connections"], 1)
        self.assertIn("A&amp;1", (path / "map.trizbort").read_text())

    def test_custom_direction_label_overrides_builtin_id(self):
        data = document(("A", "B"))
        data["directions"] = [{"id": "north", "label": "ENTER", "class": "nonplanar"}]
        data["exits"] = [edge("A", "north", "B")]
        path, report = self.generate(data)
        self.assertTrue(report["metrics"]["topology"]["pass"])
        root = ET.parse(path / "map.trizbort").getroot()
        line = root.find("./map/line")
        self.assertEqual(line.get("startText"), "ENTER")
        self.assertIn(">ENTER</text>", (path / "map.svg").read_text())
        line.set("startText", "N")
        ET.ElementTree(root).write(path / "wrong-label.trizbort")
        layout = json.loads((path / "layout.json").read_text())
        self.assertFalse(audit_trizbort(path / "wrong-label.trizbort", data, layout)["pass"])

    def test_custom_direction_id_can_match_internal_event_key(self):
        data = document(("A", "B"))
        data["directions"] = [{"id": "@fall", "label": "CLIMB", "class": "nonplanar"}]
        data["exits"] = [edge("A", "@fall", "B")]
        data["transitions"] = [{"id": "fall", "from": "B", "kind": "forced", "trigger": "Enter",
                                "outcomes": [{"to": "A", "description": "Fall to the start"}]}]
        path, report = self.generate(data)
        with self.subTest("distinct labels"):
            self.assertTrue(report["metrics"]["topology"]["pass"])
        with self.subTest("event marker substituted for direction"):
            tree = ET.parse(path / "map.trizbort")
            tree.find("./map/line[@startText='CLIMB']").set("startText", "T1")
            altered = path / "wrong-label.trizbort"
            tree.write(altered)
            layout = json.loads((path / "layout.json").read_text())
            audit = audit_trizbort(altered, data, layout)
            self.assertFalse(audit["pass"])
            self.assertEqual(audit["missing"], [["A", "CLIMB", "B"]])
            self.assertEqual(audit["extra"], [["A", "T1", "B"]])
        with self.subTest("ambiguous source labels"):
            data["directions"][0]["label"] = "T1"
            with self.assertRaisesRegex(ValueError, "ambiguous encoded direction/event labels"):
                self.generate(data)

    def test_ambiguous_custom_direction_labels_refused(self):
        data = document(("A", "B"))
        data["exits"] = [edge("A", "left", "B"), edge("B", "right", "A")]
        for label in ("GO IN", "GO  IN"):
            with self.subTest(label=label):
                data["directions"] = [{"id": "left", "label": "GO IN", "class": "nonplanar"},
                                      {"id": "right", "label": label, "class": "nonplanar"}]
                with self.assertRaisesRegex(ValueError, "ambiguous encoded direction/event labels"):
                    self.generate(data)

    def test_random_self_loop_and_event(self):
        data = document(("A", "B", "C"))
        data["exits"] = [edge("A", "out", "B", kind="random", outcomes=["A", "B", "C"])]
        data["transitions"] = [{"id": "fall", "from": "C", "kind": "forced", "trigger": "Enter", "outcomes": [{"to": "A", "description": "Fall to the start"}, {"description": "Death"}]}]
        path, report = self.generate(data)
        self.assertTrue(report["metrics"]["topology"]["pass"])
        self.assertEqual(report["counts"]["expanded_arcs"], 4)
        self.assertIn("Death", (path / "WORKSHEET.md").read_text())

    def test_missing_event_description_stays_invalid(self):
        data = document(("A",))
        data["transitions"] = [{"id": "fall", "from": "A", "kind": "forced", "trigger": "Enter", "outcomes": [{"to": "A"}]}]
        with self.assertRaisesRegex(LayoutRefusal, "description must be nonempty"):
            self.generate(data)

    def test_contradiction_refused(self):
        data = document(("A", "B"))
        data["exits"] = [edge("A", "east", "B"), edge("B", "east", "A")]
        with self.assertRaisesRegex(LayoutRefusal, "contradictory x"):
            self.generate(data)

    def test_reference_coordinates_refused(self):
        data = document(("A",))
        data["rooms"][0]["position"] = {"x": 0, "y": 0}
        with self.assertRaisesRegex(LayoutRefusal, "no room positions"):
            self.generate(data)

    def test_assisted_direction_violation_refused(self):
        with self.assertRaisesRegex(LayoutRefusal, "violate declared compass"):
            self.generate(square(), {"rooms": {"B": {"x": -1000, "y": -1000}}})

    def test_xml_edge_and_region_negative_controls(self):
        path, _ = self.generate(square())
        layout = json.loads((path / "layout.json").read_text())
        original = (path / "map.trizbort").read_bytes()
        root = ET.fromstring(original)
        root.find("./map/line").set("flow", "oneWay")
        ET.ElementTree(root).write(path / "changed.trizbort")
        result = audit_trizbort(path / "changed.trizbort", square(), layout)
        self.assertFalse(result["pass"])
        self.assertEqual(len(result["missing"]), 1)
        root = ET.fromstring(original)
        root.find("./settings/regions")[0].attrib.pop("Name")
        ET.ElementTree(root).write(path / "changed.trizbort")
        self.assertIn("unresolved room region", audit_trizbort(path / "changed.trizbort", square(), layout)["errors"])

    def test_xml_room_moved_to_another_existing_region(self):
        data = document(("A", "B"))
        data["regions"].append({"id": "cellar", "name": "Cellar"})
        data["rooms"][0]["region"] = "cellar"
        data["exits"] = [edge("A", "up", "B")]
        path, report = self.generate(data)
        self.assertTrue(report["metrics"]["topology"]["pass"])
        layout = json.loads((path / "layout.json").read_text())
        tree = ET.parse(path / "map.trizbort")
        room = tree.find(f"./map/room[@id='{layout['editor_ids']['A']}']")
        self.assertEqual(room.get("region"), "Region2")
        room.set("region", "Region1")
        altered = path / "wrong-region.trizbort"
        tree.write(altered)
        audit = audit_trizbort(altered, data, layout)
        self.assertFalse(audit["pass"], audit)
        self.assertIn("room region mismatch: A", audit["errors"])

    def test_geometry_negative_controls(self):
        self.assertTrue(hits_box((0, 5), (20, 5), (5, 0, 10, 10)))
        self.assertFalse(hits_box((0, 0), (20, 0), (5, 0, 10, 10)))
        self.assertTrue(boxes_overlap((0, 0, 10, 10), (5, 5, 15, 15)))
        self.assertFalse(boxes_overlap((0, 0, 10, 10), (10, 0, 20, 10)))
        self.assertEqual(segment_relation((0, 0), (10, 10), (0, 10), (10, 0)), "crossing")
        self.assertEqual(segment_relation((0, 0), (10, 0), (5, 0), (20, 0)), "overlap")

    def test_one_way_is_not_paired_with_random_return(self):
        data = document(("A", "B"))
        data["exits"] = [edge("A", "east", "B"), edge("B", "out", "A", kind="random", outcomes=["A"])]
        self.assertEqual(len(make_connections(expanded_arcs(data))), 2)


if __name__ == "__main__":
    unittest.main()

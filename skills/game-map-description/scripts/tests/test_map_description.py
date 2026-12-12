#!/usr/bin/env python3

from contextlib import redirect_stdout
from copy import deepcopy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[2]
SCRIPT = SKILL / "scripts" / "map_description.py"
EXAMPLE = SKILL / "assets" / "example-map.json"
SPEC = importlib.util.spec_from_file_location("map_description", SCRIPT)
assert SPEC and SPEC.loader
map_description = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(map_description)


class MapDescriptionTests(unittest.TestCase):
    def setUp(self):
        self.raw = EXAMPLE.read_bytes()
        self.data = json.loads(self.raw)

    def validate(self, data=None):
        value = self.data if data is None else data
        raw = (json.dumps(value, sort_keys=True) + "\n").encode()
        return map_description.validate_map(value, raw)

    def test_example_validates_and_builds(self):
        report = map_description.validate_map(self.data, self.raw)
        self.assertEqual("PASS", report["status"])
        self.assertEqual([], report["errors"])
        self.assertEqual(5, report["counts"]["rooms"])
        self.assertEqual(7, report["counts"]["exits"])
        self.assertEqual(5, report["counts"]["planarValidatedExits"])
        text = map_description.generate_markdown(self.data, report)
        self.assertIn("| 0 | [1] Gate | [2] Courtyard |", text)
        self.assertIn("**UP → [4] Belfry.**", text)
        self.assertIn("DYNAMIC; ACTION; Trigger: Pull the brass lever", text)
        self.assertIn("**Transition `gear-redirect` (FORCED-RANDOM):**", text)
        gear = text.split("#### [5] Gear Maze", 1)[1].split("\n#### ", 1)[0]
        self.assertIn("**No directional exits.**", gear)
        self.assertIn("**Transition `gear-redirect` (FORCED-RANDOM):**", gear)
        self.assertIn("ONE-WAY DIRECT EDGE", text)

    def test_transition_markers_follow_source_order_across_rooms(self):
        def lift(key, condition):
            return {"id": key, "from": "1", "kind": "conditional", "trigger": "Call lift",
                    "outcomes": [{"to": "2", "description": "Ascend", "condition": condition}]}

        red, blue = lift("red-lift", "red key"), lift("blue-lift", "blue key")
        fall = {"id": "fall", "from": "2", "kind": "forced", "trigger": "Step off",
                "outcomes": [{"description": "Death"}]}
        self.data["transitions"] = [red, fall, blue]
        first = map_description.generate_markdown(self.data, self.validate())
        self.data["transitions"] = [fall, red, blue]
        second = map_description.generate_markdown(self.data, self.validate())
        self.assertNotEqual(first, second)
        self.assertIn("`T1` **Transition `red-lift`", first)
        self.assertIn("`T2` **Transition `fall`", first)
        self.assertIn("`T3` **Transition `blue-lift`", first)
        self.assertIn("`T2` **Transition `red-lift`", second)

    def test_shared_direction_labels_identify_the_command_in_both_sections(self):
        self.data["directions"] = [
            {"id": "enter-left", "label": "ENTER", "class": "nonplanar"},
            {"id": "enter-right", "label": "ENTER", "class": "nonplanar"},
        ]
        for label in ("ENTER", "  ENTER\t"):
            with self.subTest(label=label):
                self.data["directions"][1]["label"] = label
                left = {"from": "1", "direction": "enter-left", "to": "3", "kind": "conditional", "condition": "red key"}
                right = {"from": "2", "direction": "enter-right", "to": "3", "kind": "conditional", "condition": "blue key"}
                self.data["exits"] = [left, right]
                first = map_description.generate_markdown(self.data, self.validate())
                left["direction"], right["direction"] = right["direction"], left["direction"]
                second = map_description.generate_markdown(self.data, self.validate())
                self.assertNotEqual(first, second)
                for section in first.split("### Room-entry order and exits", 1):
                    self.assertIn("ENTER (`enter-left`) →", section)
                    self.assertIn("ENTER (`enter-right`) →", section)
                self.assertEqual(label, self.data["directions"][1]["label"])

    def test_mismatched_return_identifies_actual_and_expected_commands(self):
        self.data["directions"] = [
            {"id": "leave", "label": "LEAVE", "class": "nonplanar", "opposite": "left"},
            {"id": "left", "label": "ENTER", "class": "nonplanar", "opposite": "leave"},
            {"id": "right", "label": "ENTER", "class": "nonplanar"},
        ]
        self.data["exits"] = [{"from": "1", "direction": "leave", "to": "2"},
                              {"from": "2", "direction": "right", "to": "1"}]
        text = map_description.generate_markdown(self.data, self.validate())
        self.assertIn("**LEAVE →", text)
        self.assertIn("Return uses ENTER (`right`), not ENTER (`left`)", text)

    def test_explicit_planar_request_without_coordinates_reports_error(self):
        edge = next(edge for edge in self.data["exits"] if edge["from"] == "1" and edge["direction"] == "east")
        edge["layout"] = "planar"
        room = next(room for room in self.data["rooms"] if room["id"] == "2")
        del room["position"]
        report = self.validate()
        self.assertEqual("FAIL", report["status"])
        self.assertTrue(any("requests planar layout" in error for error in report["errors"]))

    def test_reversed_east_placement_is_rejected(self):
        data = deepcopy(self.data)
        room = next(room for room in data["rooms"] if room["id"] == "2")
        room["position"] = {"x": -1, "y": 0}
        report = self.validate(data)
        self.assertEqual("FAIL", report["status"])
        self.assertTrue(any("geometry contradicts east" in error for error in report["errors"]))

    def test_explicit_listed_mode_allows_exceptional_cardinal_link(self):
        data = deepcopy(self.data)
        edge = next(edge for edge in data["exits"] if edge["from"] == "1" and edge["direction"] == "east")
        edge["layout"] = "listed"
        edge["layout_reason"] = "Teleport uses an EAST command but has no physical geometry"
        room = next(room for room in data["rooms"] if room["id"] == "2")
        room["position"] = {"x": -1, "y": 0}
        workshop = next(room for room in data["rooms"] if room["id"] == "3")
        workshop["position"] = {"x": -1, "y": 1}
        # The reverse WEST edge also contradicts geometry and must be explicit.
        reverse = next(edge for edge in data["exits"] if edge["from"] == "2" and edge["direction"] == "west")
        reverse["layout"] = "listed"
        reverse["layout_reason"] = "Return from the same teleport"
        report = self.validate(data)
        self.assertEqual([], report["errors"])
        self.assertEqual(3, report["counts"]["planarValidatedExits"])

    def test_listed_links_identify_distinct_sources_for_the_same_exit(self):
        data = {
            "format": "game-map-description-v1",
            "title": "Twin ladders",
            "regions": [{"id": "mill", "name": "Mill"}],
            "rooms": [
                {"id": "A", "name": "Dye room", "region": "mill"},
                {"id": "B", "name": "Loom room", "region": "mill"},
                {"id": "C", "name": "Roof", "region": "mill"},
            ],
            "exits": [
                {"from": "A", "direction": "up", "to": "C"},
                {"from": "B", "direction": "up", "to": "C"},
            ],
        }
        report = self.validate(data)
        self.assertEqual([], report["errors"])
        text = map_description.generate_markdown(data, report)
        listed, entries = text.split("### Explicitly listed links")[1].split("### Room-entry order and exits")
        self.assertIn("From [A] Dye room: **UP → [C] Roof.**", listed)
        self.assertIn("From [B] Loom room: **UP → [C] Roof.**", listed)
        self.assertEqual(2, entries.count("- **UP → [C] Roof.** ONE-WAY DIRECT EDGE."))

    def test_mismatched_return_is_derived(self):
        data = deepcopy(self.data)
        reverse = next(edge for edge in data["exits"] if edge["from"] == "2" and edge["direction"] == "west")
        reverse["direction"] = "up"
        report = self.validate(data)
        self.assertEqual([], report["errors"])
        text = map_description.generate_markdown(data, report)
        self.assertIn("Return uses UP, not WEST", text)
        self.assertIn("Return uses EAST, not DOWN", text)

    def test_duplicate_direction_slot_is_rejected(self):
        data = deepcopy(self.data)
        data["exits"].append({"from": "1", "direction": "east", "to": "3"})
        report = self.validate(data)
        self.assertTrue(any("duplicate exit slot" in error for error in report["errors"]))

    def test_unknown_room_and_evidence_are_rejected(self):
        data = deepcopy(self.data)
        data["exits"][0]["to"] = "missing"
        data["rooms"][0]["evidence"] = ["unknown-source"]
        report = self.validate(data)
        self.assertTrue(any("unknown room 'missing'" in error for error in report["errors"]))
        self.assertTrue(any("unknown source 'unknown-source'" in error for error in report["errors"]))

    def test_malformed_position_reports_error_instead_of_crashing(self):
        data = deepcopy(self.data)
        data["rooms"][0]["position"] = {"x": "zero", "y": 0}
        report = self.validate(data)
        self.assertTrue(any("position x/y must be integers" in error for error in report["errors"]))

    def test_cli_refuses_path_collisions_before_writing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, sheet = root / "map.json", root / "map.md"
            (root / "reports").mkdir()
            alias = root / "reports" / ".." / "map.json"
            for args in (
                ["validate", source, "--report", alias],
                ["build", source, "--output", source],
                ["build", source, "--output", sheet, "--report", source],
                ["build", source, "--output", sheet, "--report", sheet],
                ["check", source, sheet, "--report", sheet],
            ):
                with self.subTest(args=args):
                    source.write_bytes(self.raw)
                    sheet.write_bytes(b"prior worksheet")
                    with redirect_stdout(io.StringIO()) as output:
                        status = map_description.run(list(map(str, args)))
                    self.assertEqual(self.raw, source.read_bytes())
                    self.assertEqual(b"prior worksheet", sheet.read_bytes())
                    self.assertEqual(1, status)
                    self.assertIn("distinct paths", output.getvalue())

    def test_cli_build_and_stale_check(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            input_path = root / "map.json"
            output_path = root / "map.md"
            report_path = root / "report.json"
            input_path.write_bytes(self.raw)
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(0, map_description.run(["build", str(input_path), "--output", str(output_path), "--report", str(report_path)]))
                self.assertEqual(0, map_description.run(["check", str(input_path), str(output_path)]))
                output_path.write_text(output_path.read_text() + "stale\n")
                self.assertEqual(1, map_description.run(["check", str(input_path), str(output_path), "--report", str(report_path)]))
            self.assertIn("generated worksheet is stale", output.getvalue())
            result = json.loads(report_path.read_text())
            self.assertEqual("FAIL", result["status"])
            self.assertEqual(["generated worksheet is stale"], result["errors"])


if __name__ == "__main__":
    unittest.main()

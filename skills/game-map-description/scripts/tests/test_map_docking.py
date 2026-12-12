"""Additive docking tests; earlier layout tests and fixtures remain unchanged."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from map_docking import allocate_ports, fan_out, halo, perimeter_path
from map_geometry import PORT_OFFSETS, PORT_SIDES, dock, hits_box, measure, room_box
from map_layout import build
from test_map_layout import document, edge


def room(x=0, y=0):
    return {"x": x, "y": y, "w": 208, "h": 80}


def connection(number, target="B", label="E", exceptional=True):
    return {"id": f"c{number}", "from": "A", "to": target, "start_port": "e", "end_port": "w",
            "start_label": label, "end_label": "", "exceptional": exceptional,
            "points": [[104, 0], [200, 0]]}


class DockingTests(unittest.TestCase):
    def test_native_quarter_side_coordinates(self):
        self.assertEqual(len(PORT_OFFSETS), 16)
        self.assertEqual(len(PORT_SIDES), 12)
        self.assertEqual(dock(room(), "nne"), [52, -40])
        self.assertEqual(dock(room(), "ene"), [104, -20])
        self.assertEqual(dock(room(), "ssw"), [-52, 40])
        self.assertEqual(dock(room(), "wsw"), [-104, 20])
        self.assertEqual(dock(room(), "nw"), [-104, -40])

    def test_crowded_dock_negative_control_and_improvement(self):
        rooms = {"A": room(), "B": room(304)}
        lines = [connection(i) for i in range(3)]
        self.assertEqual(len(measure(rooms, lines)["label_label_overlaps"]), 3)
        before = copy.deepcopy(rooms)
        allocate_ports(rooms, lines)
        fan_out(rooms, lines)
        self.assertEqual(rooms, before)
        self.assertEqual(len({line["start_port"] for line in lines}), 3)
        self.assertFalse(measure(rooms, lines)["label_label_overlaps"])
        self.assertFalse(measure(rooms, lines)["route_room_intersections"])
        for line in lines:
            self.assertEqual(line["points"][0], dock(rooms["A"], line["start_port"]))
            self.assertEqual(line["points"][-1], dock(rooms["B"], line["end_port"]))
            self.assertEqual(line["start_label"], "E")

    def test_side_spill_does_not_cut_through_endpoint_room(self):
        rooms = {"A": room(), "B": room(304)}
        lines = [connection(i) for i in range(6)]
        allocate_ports(rooms, lines)
        fan_out(rooms, lines)
        self.assertEqual(len({line["start_port"] for line in lines}), 6)
        self.assertEqual(len({line["start_fan_margin"] for line in lines}), 6)
        self.assertTrue(all(24 <= line["start_fan_margin"] <= 46 for line in lines))
        for line in lines:
            for a, b in zip(line["points"], line["points"][1:]):
                self.assertFalse(hits_box(a, b, room_box(rooms["A"])))
                self.assertFalse(hits_box(a, b, room_box(rooms["B"])))

    def test_short_route_declines_local_rewrite_not_whole_map(self):
        rooms = {"A": room(), "B": room(232)}
        lines = [connection(i) for i in range(2)]
        for line in lines:
            line["points"] = [[104, 0], [128, 0]]
        original = copy.deepcopy(lines)
        allocate_ports(rooms, lines)
        fan_out(rooms, lines)
        self.assertIn("declined", lines[1]["docking_note"])
        for line, before in zip(lines, original):
            self.assertEqual(line["points"], before["points"])
            self.assertEqual(line["start_port"], before["start_port"])
            self.assertEqual(line["end_port"], before["end_port"])
        self.assertTrue(measure(rooms, lines)["label_label_overlaps"])

    def test_ordinary_corridor_keeps_midpoint_and_backbone(self):
        rooms = {"A": room(), "B": room(304)}
        lines = [connection(0), connection(1, exceptional=False)]
        original = copy.deepcopy(lines[1])
        allocate_ports(rooms, lines)
        fan_out(rooms, lines)
        self.assertEqual(lines[1]["start_port"], original["start_port"])
        self.assertEqual(lines[1]["points"], original["points"])

    def test_allocation_is_deterministic(self):
        rooms = {"A": room(), "B": room(304)}
        a = [connection(i) for i in range(7)]
        b = copy.deepcopy(a)
        for lines in (a, b):
            allocate_ports(rooms, lines)
            fan_out(rooms, lines)
        self.assertEqual(a, b)

    def test_capacity_overflow_stays_visible(self):
        rooms = {"A": room(), "B": room(304)}
        lines = [connection(i, label="LONG LABEL") for i in range(14)]
        allocate_ports(rooms, lines)
        fan_out(rooms, lines)
        self.assertTrue(measure(rooms, lines)["label_label_overlaps"])

    def test_perimeter_path_stays_outside_room(self):
        r = room()
        points = perimeter_path([136, 0], [0, -72], halo(r))
        for a, b in zip(points, points[1:]):
            self.assertFalse(hits_box(a, b, room_box(r)))

    def test_xml_ports_and_labels_match_geometry(self):
        data = document(("A", "B", "C", "D"))
        data["exits"] = [edge("A", "out", "B", kind="random", outcomes=["A", "B", "C", "D"])]
        original = copy.deepcopy(data)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            report = build(data, json.dumps(data).encode(), path)
            self.assertEqual(data, original)
            self.assertTrue(report["metrics"]["topology"]["pass"])
            self.assertEqual(report["metrics"]["topology"]["expected_arcs"], 4)
            layout = json.loads((path / "layout.json").read_text())
            root = ET.parse(path / "map.trizbort").getroot()
            for xml_room in root.findall("./map/room"):
                for attribute in ("ellipse", "roundedCorners", "octagonal"):
                    self.assertEqual(xml_room.get(attribute), "no")
            for xml, line in zip(root.findall("./map/line"), layout["connections"]):
                docks = sorted(xml.findall("dock"), key=lambda element: int(element.get("index")))
                self.assertEqual(docks[0].get("port"), line["start_port"])
                self.assertEqual(docks[1].get("port"), line["end_port"])
                self.assertEqual(xml.get("startText"), "OUT")
                self.assertEqual(xml.get("flow"), "oneWay")
                self.assertEqual(line["points"][0], dock(layout["rooms"][line["from"]], line["start_port"]))
                self.assertEqual(line["points"][-1], dock(layout["rooms"][line["to"]], line["end_port"]))
                self.assertTrue(all(a != b for a, b in zip(line["points"], line["points"][1:])))


if __name__ == "__main__":
    unittest.main()

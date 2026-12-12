"""Portable Trizbort XML and an explicitly non-native SVG preview."""
from __future__ import annotations

from collections import Counter
from html import escape
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from map_geometry import label_box


def export_trizbort(data, layout, path):
    root = ET.Element("trizbort", version="1.7.3.0")
    info = ET.SubElement(root, "info")
    ET.SubElement(info, "title").text = data["title"]
    ET.SubElement(info, "description").text = "Generated candidate.  Explicit endpoint labels govern movement; crossings are not junctions.  See companion worksheet for gates and events."
    canvas = ET.SubElement(root, "map")
    ids = layout["editor_ids"]
    regions = {region["id"]: f"Region{index}" for index, region in enumerate(data["regions"], 1)}
    for room in data["rooms"]:
        position = layout["rooms"][room["id"]]
        flags = room.get("flags", [])
        attrs = {"id": str(ids[room["id"]]), "name": f'{room["id"]} {room["name"]}', "subtitle": ", ".join(flags),
                 "x": str(position["x"] - position["w"] / 2), "y": str(position["y"] - position["h"] / 2),
                 "w": str(position["w"]), "h": str(position["h"]), "region": regions[room["region"]],
                 "description": json.dumps(room, ensure_ascii=False), "borderstyle": "Solid", "handDrawn": "no",
                 "ellipse": "no", "roundedCorners": "no", "octagonal": "no"}
        if any(flag.casefold() == "dark" for flag in flags):
            attrs.update(isDark="yes", roomFill="#D1D5DB")
        ET.SubElement(canvas, "room", attrs)
    for index, line in enumerate(layout["connections"], len(ids) + 1):
        description = {"connection_id": line["id"], "forward": line["forward"]["record"], "reverse": line["reverse"]["record"] if line["reverse"] else None}
        attrs = {"id": str(index), "name": "", "description": json.dumps(description, ensure_ascii=False),
                 "startText": line["start_label"], "endText": line["end_label"], "flow": "twoWay" if line["reverse"] else "oneWay"}
        if line["exceptional"]:
            attrs["style"] = "dashed"
        element = ET.SubElement(canvas, "line", attrs)
        ET.SubElement(element, "dock", index="0", id=str(ids[line["from"]]), port=line["start_port"])
        for vertex, (x, y) in enumerate(line["points"][1:-1], 1):
            ET.SubElement(element, "point", index=str(vertex), x=str(x), y=str(y))
        ET.SubElement(element, "dock", index=str(len(line["points"]) - 1), id=str(ids[line["to"]]), port=line["end_port"])
    settings = ET.SubElement(root, "settings")
    colors = ET.SubElement(settings, "colors")
    for key, value in {"canvas": "White", "border": "#1F2937", "line": "#374151", "smallText": "Black", "lineText": "Black"}.items():
        ET.SubElement(colors, key).text = value
    region_element = ET.SubElement(settings, "regions")
    # The native loader requires BOTH the XML element and its Name attribute.
    for region in data["regions"]:
        ET.SubElement(region_element, regions[region["id"]], Name=regions[region["id"]], TextColor="Black").text = "White"
    fonts = ET.SubElement(settings, "fonts")
    for key, size in (("room", "12"), ("object", "10"), ("subTitle", "10"), ("line", "10")):
        ET.SubElement(fonts, key, size=size).text = "Arial"
    lines = ET.SubElement(settings, "lines")
    for key, value in (("width", "2"), ("arrowSize", "10"), ("textOffset", "4")):
        ET.SubElement(lines, key).text = value
    rooms = ET.SubElement(settings, "rooms")
    ET.SubElement(rooms, "connectionStalkLength").text = "0"
    ET.SubElement(rooms, "darknessStripeSize").text = "12"
    grid = ET.SubElement(settings, "grid")
    ET.SubElement(grid, "visible").text = "no"
    ET.SubElement(grid, "snapTo").text = "no"
    ET.SubElement(grid, "size").text = "16"
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)


def audit_trizbort(path, data, layout):
    from map_description import DEFAULT_DIRECTIONS, clean_text
    from map_layout import ABBREVIATIONS

    directions = {direction["id"]: direction for direction in data.get("directions", DEFAULT_DIRECTIONS)}
    labels = {key: direction["label"] if "directions" in data else ABBREVIATIONS.get(key, direction["label"]) for key, direction in directions.items()}
    # Custom direction IDs may start with "@".  Only displayed labels share a namespace.
    events = data.get("transitions", [])
    event_labels = [f"T{index}" for index, _ in enumerate(events, 1)]
    encoded_labels = [*labels.values(), *event_labels]
    if len({clean_text(label) for label in encoded_labels}) != len(encoded_labels):
        raise ValueError("ambiguous encoded direction/event labels")
    expected = Counter()
    for edge in data.get("exits", []):
        for target in edge.get("outcomes") or [edge["to"]]:
            expected[(edge["from"], labels[edge["direction"]], target)] += 1
    for event, label in zip(events, event_labels):
        for outcome in event["outcomes"]:
            if outcome.get("to"):
                expected[(event["from"], label, outcome["to"])] += 1
    root = ET.parse(path).getroot()
    id_map = {str(number): key for key, number in layout["editor_ids"].items()}
    observed, errors = Counter(), []
    elements = list(root.find("map"))
    all_ids = [element.get("id") for element in elements]
    if len(set(all_ids)) != len(all_ids):
        errors.append("duplicate editor element ID")
    actual_rooms = {room.get("id") for room in root.findall("./map/room")}
    if actual_rooms != set(id_map):
        errors.append("room identity mismatch")
    region_names = {region.get("Name") for region in root.find("./settings/regions")}
    # Derive native names from source order, not the XML declarations or room descriptions.
    native_names = {region["id"]: f"Region{index}" for index, region in enumerate(data["regions"], 1)}
    expected_regions = {room["id"]: native_names[room["region"]] for room in data["rooms"]}
    for room in root.findall("./map/room"):
        source_id = id_map.get(room.get("id"))
        if room.get("region") not in region_names:
            errors.append("unresolved room region")
        elif source_id is not None and room.get("region") != expected_regions.get(source_id):
            errors.append(f"room region mismatch: {source_id}")
    for line in root.findall("./map/line"):
        docks = sorted(line.findall("dock"), key=lambda value: int(value.get("index")))
        if len(docks) != 2 or any(dock.get("id") not in id_map for dock in docks):
            errors.append("invalid line endpoints")
            continue
        a, b = (id_map[dock.get("id")] for dock in docks)
        observed[(a, line.get("startText", ""), b)] += 1
        if line.get("flow", "twoWay") == "twoWay":
            observed[(b, line.get("endText", ""), a)] += 1
        elif line.get("flow") != "oneWay":
            errors.append("unknown line flow")
    missing = [list(value) for value in (expected - observed).elements()]
    extra = [list(value) for value in (observed - expected).elements()]
    return {"pass": not errors and not missing and not extra, "expected_arcs": sum(expected.values()),
            "observed_arcs": sum(observed.values()), "missing": missing, "extra": extra, "errors": errors,
            "scope": "Actual room-to-room outcomes, exact endpoint labels, flow, IDs, and region references; full source semantics retained separately"}


def export_svg(data, layout, path):
    room_records = {room["id"]: room for room in data["rooms"]}
    rooms, lines = layout["rooms"], layout["connections"]
    extents = [[room["x"] + dx * room["w"] / 2, room["y"] + dy * room["h"] / 2] for room in rooms.values() for dx in (-1, 1) for dy in (-1, 1)]
    extents += [point for line in lines for point in line["points"]]
    x0, y0 = min(p[0] for p in extents) - 90, min(p[1] for p in extents) - 120
    width, height = max(p[0] for p in extents) - x0 + 90, max(p[1] for p in extents) - y0 + 90
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="{x0} {y0} {width} {height}">',
           '<defs><marker id="arrow" markerWidth="9" markerHeight="9" refX="8" refY="3" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,0 L8,3 L0,6 Z" fill="#374151"/></marker></defs>',
           f'<rect x="{x0}" y="{y0}" width="{width}" height="{height}" fill="white"/>',
           f'<text x="{x0 + 20}" y="{y0 + 28}" font-family="sans-serif" font-size="20">{escape(data["title"])}</text>',
           f'<text x="{x0 + 20}" y="{y0 + 51}" font-family="sans-serif" font-size="12">Non-native preview.  Labels govern movement.  Dashed: exceptional; arrow: one-way.  Crossings are not junctions.</text>']
    for line in lines:
        points = " ".join(f"{x},{y}" for x, y in line["points"])
        dash = ' stroke-dasharray="6 4"' if line["exceptional"] else ""
        arrow = ' marker-end="url(#arrow)"' if not line["reverse"] else ""
        out.append(f'<polyline points="{points}" fill="none" stroke="#374151" stroke-width="1.5"{dash}{arrow}/>')
    for key, room in rooms.items():
        x, y = room["x"] - room["w"] / 2, room["y"] - room["h"] / 2
        dark = any(flag.casefold() == "dark" for flag in room_records[key].get("flags", []))
        fill = "#D1D5DB" if dark else "#F8FAFC"
        out.append(f'<rect x="{x}" y="{y}" width="{room["w"]}" height="{room["h"]}" fill="{fill}" stroke="#1F2937" stroke-width="2"/>')
        texts = layout["room_text"][key]
        for index, label in enumerate(texts):
            ty = room["y"] - (len(texts) - 1) * 9 + index * 18 + 5
            out.append(f'<text x="{room["x"]}" y="{ty}" text-anchor="middle" font-family="monospace" font-size="13">{escape(label)}</text>')
    for line in lines:
        for end, point, port in (("start", line["points"][0], line["start_port"]), ("end", line["points"][-1], line["end_port"])):
            label = line[end + "_label"]
            if label:
                a, b, c, d = label_box(point, port, label)
                out += [f'<rect x="{a-2}" y="{b-1}" width="{c-a+4}" height="{d-b+2}" fill="white"/>',
                        f'<text x="{a}" y="{d-2}" font-family="monospace" font-size="13">{escape(label)}</text>']
    out.append("</svg>")
    path.write_text("\n".join(out) + "\n", encoding="utf-8")

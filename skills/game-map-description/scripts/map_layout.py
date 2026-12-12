#!/usr/bin/env python3
"""Generate a bounded, auditable adventure-map candidate using Graphviz neato."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import subprocess
import textwrap

import networkx as nx

from map_description import DEFAULT_DIRECTIONS, generate_markdown, load_json, validate_map
from map_geometry import EPS, dock, measure
from map_docking import allocate_ports, fan_out
from map_refinement import refine_docking
from map_simplification import simplify_routes
from map_compact import compact_place
from trizbort_export import export_trizbort, audit_trizbort, export_svg

MAX_ROOMS, MAX_ARCS = 200, 800
WIDTH, GUTTER = 208, 96
ABBREVIATIONS = {"north": "N", "east": "E", "south": "S", "west": "W", "up": "UP", "down": "DOWN", "in": "IN", "out": "OUT"}


class LayoutRefusal(ValueError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def expanded_arcs(data):
    """Render actual outcomes when supplied; retain nominal records in source JSON."""
    arcs = []
    directions = {d["id"]: d for d in data.get("directions", DEFAULT_DIRECTIONS)}
    for index, edge in enumerate(data.get("exits", [])):
        label = directions[edge["direction"]]["label"] if "directions" in data else ABBREVIATIONS.get(edge["direction"], directions[edge["direction"]]["label"])
        targets = edge.get("outcomes") or [edge["to"]]
        for outcome, target in enumerate(targets):
            arcs.append({"key": f"exit:{index}:{outcome}", "from": edge["from"], "to": target,
                         "direction": edge["direction"], "label": label, "record": edge,
                         "exceptional": bool(edge.get("outcomes")) or edge.get("kind", "ordinary") != "ordinary" or edge.get("state", "initial") != "initial" or edge.get("layout") == "listed" or directions[edge["direction"]]["class"] != "planar",
                         "pairable": not edge.get("outcomes") and edge.get("kind") not in ("random", "forced", "data-only")})
    for index, event in enumerate(data.get("transitions", [])):
        for outcome, result in enumerate(event["outcomes"]):
            if result.get("to"):
                arcs.append({"key": f"transition:{index}:{outcome}", "from": event["from"], "to": result["to"],
                             "direction": "@" + event["id"], "label": f"T{index + 1}", "record": event,
                             "exceptional": True, "pairable": False})
    return arcs


def make_connections(arcs):
    used, result = set(), []
    for index, arc in enumerate(arcs):
        if index in used:
            continue
        used.add(index)
        reverse = None
        if arc["pairable"] and arc["from"] != arc["to"]:
            # Pair only unambiguous opposite endpoints; never invent a reciprocal exit.
            matches = [(j, other) for j, other in enumerate(arcs) if j not in used and other["pairable"] and other["from"] == arc["to"] and other["to"] == arc["from"]]
            forwards = [other for other in arcs if other["from"] == arc["from"] and other["to"] == arc["to"]]
            if len(matches) == 1 and len(forwards) == 1:
                j, reverse = matches[0]
                used.add(j)
        result.append({"id": f"c{len(result)}", "from": arc["from"], "to": arc["to"], "forward": arc,
                       "reverse": reverse, "start_label": arc["label"], "end_label": reverse["label"] if reverse else "",
                       "exceptional": arc["exceptional"] or bool(reverse and reverse["exceptional"])})
    return result


def backend(dot, output, name, fixed=False):
    command = ["neato"] + (["-n2"] if fixed else []) + ["-Tjson"]
    (output / (name + ".dot")).write_text(dot, encoding="utf-8")
    try:
        process = subprocess.run(command, input=dot, text=True, capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise LayoutRefusal(f"neato unavailable or timed out: {error}") from error
    (output / (name + ".stderr.txt")).write_text(process.stderr, encoding="utf-8")
    (output / (name + ".json")).write_text(process.stdout, encoding="utf-8")
    if process.returncode:
        raise LayoutRefusal(f"neato failed with exit {process.returncode}; inspect {name}.stderr.txt")
    try:
        return json.loads(process.stdout)
    except ValueError as error:
        raise LayoutRefusal("neato did not return JSON geometry") from error


def dot_document(ids, connections, height, rooms=None):
    lines = ['digraph G {', 'graph [splines=polyline, overlap=false, start=0, notranslate=true];',
             f'node [shape=box, fixedsize=true, width={WIDTH / 72}, height={height / 72}, label=""];']
    for key, number in ids.items():
        position = f' [pos="{rooms[key]["x"]},{-rooms[key]["y"]}!"]' if rooms else ""
        lines.append(f"n{number}{position};")
    for line in connections:
        ports = f',tailport={line["start_port"]},headport={line["end_port"]}' if rooms else ""
        lines.append(f'n{ids[line["from"]]} -> n{ids[line["to"]]} [id="{line["id"]}",dir=none{ports}];')
    return "\n".join(lines + ["}"])


def constraints(data):
    rooms = {room["id"]: room for room in data["rooms"]}
    directions = {direction["id"]: direction for direction in data.get("directions", DEFAULT_DIRECTIONS)}
    result = []
    for index, edge in enumerate(data.get("exits", [])):
        direction = directions[edge["direction"]]
        if edge.get("layout") != "listed" and direction["class"] == "planar" and rooms[edge["from"]]["region"] == rooms[edge["to"]]["region"]:
            result.append((index, edge["from"], edge["to"], direction["dx"], direction["dy"]))
    return result


def place(data, seed, arcs, height):
    """Collapse equal axes, then use stable DAG orders for exact compass geometry."""
    required = constraints(data)
    graph = nx.Graph()
    graph.add_nodes_from(room["id"] for room in data["rooms"])
    graph.add_edges_from((arc["from"], arc["to"]) for arc in arcs)
    graph.add_edges_from((a, b) for _, a, b, _, _ in required)
    positions, components = {}, []
    for region in sorted(data["regions"], key=lambda value: (value.get("order", 0), value["id"])):
        members = [room["id"] for room in data["rooms"] if room["region"] == region["id"]]
        for component in sorted(nx.connected_components(graph.subgraph(members)), key=lambda group: min(group)):
            members = sorted(component)
            relevant = [edge for edge in required if edge[1] in component and edge[2] in component]
            axes = []
            for axis in (0, 1):
                union = nx.utils.UnionFind(members)
                for _, a, b, dx, dy in relevant:
                    if (dx, dy)[axis] == 0:
                        union.union(a, b)
                groups = {}
                for room in members:
                    groups.setdefault(union[room], []).append(room)
                canonical = {room: min(group) for group in groups.values() for room in group}
                dag = nx.DiGraph()
                dag.add_nodes_from(sorted(set(canonical.values())))
                for index, a, b, dx, dy in relevant:
                    delta = (dx, dy)[axis]
                    if delta:
                        source, target = (a, b) if delta > 0 else (b, a)
                        dag.add_edge(canonical[source], canonical[target], source_exit=index)
                if not nx.is_directed_acyclic_graph(dag):
                    witness = [(a, b, dag[a][b]["source_exit"]) for a, b in nx.find_cycle(dag)]
                    raise LayoutRefusal(f"contradictory {'x' if axis == 0 else 'y'} constraints; (class, class, exit index) witness: {witness}")
                preference = {min(group): sum(seed[room][axis] for room in group) / len(group) for group in groups.values()}
                order = list(nx.lexicographical_topological_sort(dag, key=lambda group: (preference[group], group)))
                rank = {group: index for index, group in enumerate(order)}
                axes.append({room: rank[canonical[room]] for room in members})
            local = {room: (axes[0][room], axes[1][room]) for room in members}
            if len(set(local.values())) != len(local):
                raise LayoutRefusal(f"compass equalities force a room collision in component {members}")
            components.append(local)
    shelf_width = max(6, math.ceil(math.sqrt(len(data["rooms"]))) * 2)
    x = y = row_height = 0
    for local in components:
        width = 1 + max(value[0] for value in local.values())
        depth = 1 + max(value[1] for value in local.values())
        if x and x + width > shelf_width:
            x, y, row_height = 0, y + row_height + 1, 0
        for room, (cx, cy) in local.items():
            positions[room] = {"x": (x + cx) * (WIDTH + GUTTER), "y": (y + cy) * (height + GUTTER), "w": WIDTH, "h": height}
        x, row_height = x + width + 1, max(row_height, depth)
    return positions


def direction_violations(data, rooms):
    result = []
    for index, a, b, dx, dy in constraints(data):
        x, y = rooms[b]["x"] - rooms[a]["x"], rooms[b]["y"] - rooms[a]["y"]
        if not ((dx == 0 and abs(x) < EPS and y * dy > 0) or (dy == 0 and abs(y) < EPS and x * dx > 0)):
            result.append(index)
    return result


def choose_ports(line, rooms):
    a, b = rooms[line["from"]], rooms[line["to"]]
    dx, dy = b["x"] - a["x"], b["y"] - a["y"]
    if line["from"] == line["to"]:
        return "e", "n"
    if abs(dx) >= abs(dy):
        return ("e", "w") if dx >= 0 else ("w", "e")
    return ("s", "n") if dy >= 0 else ("n", "s")


def bezier_points(points):
    """Flatten Graphviz cubic paths; polyline segments normally have collinear controls."""
    if len(points) < 4 or (len(points) - 1) % 3:
        raise LayoutRefusal("unrecognized Graphviz cubic-path representation")
    result = [points[0]]
    for start in range(0, len(points) - 1, 3):
        a, b, c, d = points[start:start + 4]
        collinear = all(abs((d[0] - a[0]) * (p[1] - a[1]) - (d[1] - a[1]) * (p[0] - a[0])) < EPS for p in (b, c))
        if collinear and math.dist(a, d) > EPS:
            result.append(d)
        else:
            for step in range(1, 17):
                t, u = step / 16, 1 - step / 16
                result.append([u**3*a[k] + 3*u*u*t*b[k] + 3*u*t*t*c[k] + t**3*d[k] for k in (0, 1)])
    return [[round(x, 4), round(-y, 4)] for x, y in result]


def apply_adjustments(rooms, adjustments):
    if set(adjustments) - {"rooms", "routes"}:
        raise LayoutRefusal("adjustments support only rooms and routes")
    for key, position in adjustments.get("rooms", {}).items():
        if key not in rooms or set(position) != {"x", "y"} or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 100000 for v in position.values()):
            raise LayoutRefusal(f"invalid room adjustment: {key}")
        rooms[key].update(position)


def build(data, raw, output, adjustments=None, placement="legacy"):
    validation = validate_map(data, raw)
    if validation["errors"]:
        raise LayoutRefusal("; ".join(validation["errors"]))
    if any("position" in room for room in data["rooms"]):
        raise LayoutRefusal("automatic input must have no room positions; remove reference coordinates explicitly")
    arcs = expanded_arcs(data)
    if len(data["rooms"]) > MAX_ROOMS or len(arcs) > MAX_ARCS:
        raise LayoutRefusal(f"prototype limit: {MAX_ROOMS} rooms and {MAX_ARCS} expanded arcs")
    connections = make_connections(arcs)
    ids = {room["id"]: index for index, room in enumerate(data["rooms"], 1)}
    names = {room["id"]: textwrap.wrap(f'{room["id"]} {room["name"]}', width=24) + ([", ".join(room["flags"])] if room.get("flags") else []) for room in data["rooms"]}
    height = max(80, 20 + 18 * max(len(lines) for lines in names.values()))
    seed_result = backend(dot_document(ids, connections, height), output, "seed")
    by_name = {obj["name"]: obj for obj in seed_result.get("objects", [])}
    seed = {key: [float(v) * (1 if axis == 0 else -1) for axis, v in enumerate(by_name[f"n{number}"]["pos"].split(","))] for key, number in ids.items()}
    placement_record = None
    if placement == "legacy":
        rooms = place(data, seed, arcs, height)
    elif placement == "compact":
        try:
            rooms, placement_record = compact_place(data, constraints(data), connections, WIDTH, height, GUTTER)
        except ValueError as error:
            raise LayoutRefusal(str(error)) from error
    else:
        raise LayoutRefusal(f"unknown placement strategy: {placement}")
    if adjustments is not None:
        apply_adjustments(rooms, adjustments)
    if direction_violations(data, rooms):
        raise LayoutRefusal("room adjustments violate declared compass constraints")
    for line in connections:
        line["start_port"], line["end_port"] = choose_ports(line, rooms)
    route_result = backend(dot_document(ids, connections, height, rooms), output, "routes", fixed=True)
    final_nodes = {obj["name"]: obj for obj in route_result.get("objects", [])}
    for key, number in ids.items():
        x, y = (float(value) for value in final_nodes[f"n{number}"]["pos"].split(","))
        if math.dist((x, -y), (rooms[key]["x"], rooms[key]["y"])) > .01:
            raise LayoutRefusal("fixed-position backend changed repaired room coordinates")
    edges = {edge.get("id"): edge for edge in route_result.get("edges", [])}
    for line in connections:
        paths = [draw for draw in edges.get(line["id"], {}).get("_draw_", []) if draw["op"] in ("b", "B")]
        if len(paths) != 1:
            raise LayoutRefusal(f"missing or multiple backend routes for {line['id']}")
        points = bezier_points(paths[0]["points"])
        points[0], points[-1] = dock(rooms[line["from"]], line["start_port"]), dock(rooms[line["to"]], line["end_port"])
        line["points"] = points
    allocate_ports(rooms, connections)
    backend_points = {line["id"]: line["points"] for line in connections}
    fan_out(rooms, connections)
    refinement = refine_docking(rooms, connections, backend_points)
    simplification = simplify_routes(rooms, connections)
    if adjustments is not None:
        routes = adjustments.get("routes", {})
        if set(routes) - {line["id"] for line in connections}:
            raise LayoutRefusal("unknown connection in route adjustments")
        for line in connections:
            if line["id"] in routes:
                points = routes[line["id"]]
                if not isinstance(points, list) or any(not isinstance(p, list) or len(p) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or abs(v) > 100000 for v in p) for p in points):
                    raise LayoutRefusal("route adjustments must be finite intermediate [x,y] points")
                line["points"] = [line["points"][0], *points, line["points"][-1]]
    metrics = measure(rooms, connections)
    metrics["direction_violations"] = direction_violations(data, rooms)
    abstract = nx.Graph()
    abstract.add_nodes_from(ids)
    abstract.add_edges_from((arc["from"], arc["to"]) for arc in arcs)
    metrics["abstract_graph_planar"] = nx.check_planarity(abstract)[0]
    layout = {"format": "game-map-layout-v1", "source_sha256": digest(raw), "mode": "assisted" if adjustments is not None else "automatic",
              "backend": "Graphviz neato seed + fixed-position polyline routing", "docking": "twelve native non-corner docks + bounded crossing-aware endpoint fan-out", "docking_refinement": refinement, "route_simplification": simplification, "rooms": rooms, "room_text": names, "editor_ids": ids, "connections": connections}
    if placement_record is not None:
        layout["placement"] = placement_record
    path = output / "map.trizbort"
    export_trizbort(data, layout, path)
    metrics["topology"] = audit_trizbort(path, data, layout)
    write_json(output / "layout.json", layout)
    export_svg(data, layout, output / "map.svg")
    (output / "WORKSHEET.md").write_text(generate_markdown(data, validation), encoding="utf-8")
    critical = ("room_overlaps", "route_room_intersections", "missing_routes", "direction_violations", "label_room_overlaps", "label_label_overlaps")
    status = "needs-review" if any(metrics[key] for key in critical) or not metrics["topology"]["pass"] else "candidate"
    return {"status": status, "mode": layout["mode"], "source_sha256": digest(raw), "counts": {"rooms": len(ids), "exit_slots": len(data.get("exits", [])), "expanded_arcs": len(arcs), "connections": len(connections)},
            "metrics": metrics, "native_trizbort_acceptance": False,
            "limits": ["Candidate only, not an optimal or automatically accepted drawing.", "Non-room outcomes and full conditions remain in WORKSHEET.md and source.json.", "Cubic self-loops are approximated by 16 line segments per cubic piece.", "Crossings, contacts, and shared segments require visual judgment; crossings are not junctions."]}


def run(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="New evidence/output directory; never overwrite a previous run")
    parser.add_argument("--adjustments", type=Path, help="Separate assisted room-coordinate/route-point sidecar")
    parser.add_argument("--placement", choices=("legacy", "compact"), default="legacy", help="Placement strategy; compact is an opt-in bounded experiment")
    args = parser.parse_args(argv)
    if args.output.exists():
        print("REFUSED: output directory already exists")
        return 2
    args.output.mkdir(parents=True)
    try:
        data, raw = load_json(args.input)
        (args.output / "source.json").write_bytes(raw)
        adjustments = None
        adjustment_sha = None
        if args.adjustments:
            adjustment_raw = args.adjustments.read_bytes()
            adjustments = json.loads(adjustment_raw)
            adjustment_sha = digest(adjustment_raw)
            (args.output / "adjustments.json").write_bytes(adjustment_raw)
        result = build(data, raw, args.output, adjustments, placement=args.placement)
        result["adjustments_sha256"] = adjustment_sha
        result["backend_version"] = subprocess.run(["neato", "-V"], capture_output=True, text=True, timeout=5).stderr.strip()
        result["networkx_version"] = nx.__version__
    except (LayoutRefusal, OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        result = {"status": "refused", "reason": str(error), "native_trizbort_acceptance": False}
    write_json(args.output / "report.json", result)
    print(json.dumps({"status": result["status"], "report": str(args.output / "report.json")}, ensure_ascii=False))
    return {"candidate": 0, "needs-review": 1, "refused": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(run())

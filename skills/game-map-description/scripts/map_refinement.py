"""One bounded, monotonic endpoint-reassignment pass; no global layout solver."""
from collections import defaultdict
from copy import deepcopy
from itertools import combinations, product

from map_docking import fan_out
from map_geometry import (PORT_SIDES, boxes_overlap, connection_relations,
                          hits_box, label_box, measure, room_box)

MAX_TRIALS = 256
PROTECTED = ("route_room_intersections", "missing_routes", "label_room_overlaps",
             "label_label_overlaps", "route_contacts", "shared_route_segments",
             "endpoint_room_intersections")
RELATIONS = {"crossing": "route_crossings", "touch": "route_contacts",
             "overlap": "shared_route_segments"}


def endpoint_labels(lines):
    for line in lines:
        if len(line.get("points", [])) < 2:
            continue
        for end, point in (("start", line["points"][0]), ("end", line["points"][-1])):
            label = line.get(end + "_label")
            if label:
                yield line["id"] + ":" + end, label_box(point, line[end + "_port"], label)


def affected_findings(rooms, changed, others):
    """Exact measured findings involving changed lines, without unrelated pair work."""
    metrics = measure(rooms, changed)
    findings = {key: {tuple(sorted(row)) if key in ("label_label_overlaps", "route_contacts", "shared_route_segments", "route_crossings") else tuple(row)
                      for row in metrics[key]} for key in (*PROTECTED[:-1], "route_crossings") if key != "missing_routes"}
    findings["missing_routes"] = set(metrics["missing_routes"])
    findings["endpoint_room_intersections"] = {
        (line["id"], key) for line in changed for key in (line["from"], line["to"])
        if any(hits_box(a, b, room_box(rooms[key])) for a, b in zip(line["points"], line["points"][1:]))}
    findings["proper_intersections"] = 0
    for left, right in combinations(changed, 2):
        findings["proper_intersections"] += connection_relations(left, right)["crossing"]
    for left, right in product(changed, others):
        relations = connection_relations(left, right)
        findings["proper_intersections"] += relations["crossing"]
        for relation in relations:
            findings[RELATIONS[relation]].add(tuple(sorted((left["id"], right["id"]))))
    for (name, box), (other, other_box) in product(list(endpoint_labels(changed)), list(endpoint_labels(others))):
        if boxes_overlap(box, other_box):
            findings["label_label_overlaps"].add(tuple(sorted((name, other))))
    return findings


def score(findings):
    return len(findings["route_crossings"]), findings["proper_intersections"]


def acceptable(before, after):
    """No new protected finding, then strictly improve pair count or its tie-breaker."""
    return all(after[key] <= before[key] for key in PROTECTED) and score(after) < score(before)


def refine_docking(rooms, connections, backend_points):
    """Try exceptional-port moves/swaps once in stable order, with a global trial cap."""
    initial = affected_findings(rooms, connections, [])
    crossing_pairs = initial["route_crossings"].copy()
    total = list(score(initial))
    report = {"trial_limit": MAX_TRIALS, "trials": 0, "accepted": [],
              "before": list(total), "after": list(total), "budget_exhausted": False}
    entries = defaultdict(list)
    by_id = {line["id"]: line for line in connections}
    for line in connections:
        if line["exceptional"] and "docking_note" not in line:
            entries[line["from"]].append((line["id"], "start"))
            entries[line["to"]].append((line["id"], "end"))

    def try_change(changes):
        nonlocal crossing_pairs
        if not any(any(key in pair for pair in crossing_pairs) for key, _end, _port in changes):
            return
        if all(by_id[key][end + "_port"] == port for key, end, port in changes):
            return
        if report["trials"] >= MAX_TRIALS:
            report["budget_exhausted"] = True
            return
        report["trials"] += 1
        ids = {key for key, _end, _port in changes}
        current = [by_id[key] for key in sorted(ids)]
        others = [line for line in connections if line["id"] not in ids]
        trial = {line["id"]: deepcopy(line) for line in current}
        for key, end, port in changes:
            trial[key][end + "_port"] = port
        for key, line in trial.items():
            # Always rebuild from the backend, never from previous endpoint detours.
            line["points"] = backend_points[key]
        candidates = list(trial.values())
        fan_out(rooms, candidates)
        if any("docking_note" in line for line in candidates):
            return
        before, after = affected_findings(rooms, current, others), affected_findings(rooms, candidates, others)
        if not acceptable(before, after):
            return
        for key in ids:
            by_id[key].update(trial[key])
        crossing_pairs = (crossing_pairs - before["route_crossings"]) | after["route_crossings"]
        for index in (0, 1):
            total[index] += score(after)[index] - score(before)[index]
        report["after"] = list(total)
        report["accepted"].append({"changes": [list(change) for change in changes],
                                   "before": list(score(before)), "after": list(score(after))})

    for room in sorted(entries):
        endpoints = sorted(entries[room])
        for key, end in endpoints:
            # Moves to unused ports can fix an inversion without disturbing a neighbor.
            occupied = {line[endpoint + "_port"] for line in connections
                        for endpoint, owner in (("start", line["from"]), ("end", line["to"])) if owner == room}
            current = by_id[key][end + "_port"]
            for port in sorted(set(PORT_SIDES) - occupied,
                               key=lambda port: (PORT_SIDES[port] != PORT_SIDES[current], port)):
                try_change([(key, end, port)])
                if report["budget_exhausted"]:
                    return report
        for (left, a), (right, b) in combinations(endpoints, 2):
            try_change([(left, a, by_id[right][b + "_port"]), (right, b, by_id[left][a + "_port"])])
            if report["budget_exhausted"]:
                return report
    return report

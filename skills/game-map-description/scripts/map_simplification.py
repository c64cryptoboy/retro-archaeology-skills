"""One guarded middle-span shortcut per route; no placement or routing search."""
from __future__ import annotations

import math

from map_geometry import EPS, close, cross, hits_box, room_box, segment_relation, subtract
from map_refinement import PROTECTED, affected_findings, endpoint_labels

MAX_TRIALS = 256


def route_stats(points):
    """Euclidean length and noncollinear bends, ignoring zero-length segments."""
    vectors = [subtract(b, a) for a, b in zip(points, points[1:]) if not close(a, b)]
    length = sum(math.hypot(*vector) for vector in vectors)
    bends = sum(abs(cross(a, b)) > EPS * math.hypot(*a) * math.hypot(*b)
                or a[0] * b[0] + a[1] * b[1] < 0 for a, b in zip(vectors, vectors[1:]))
    return {"length": length, "bends": bends}


def label_contact(a, b, box):
    """Include boundary contacts with the preview's white label background."""
    left, top, right, bottom = box
    corners = [(left - 2, top - 1), (right + 2, top - 1),
               (right + 2, bottom + 1), (left - 2, bottom + 1)]
    expanded = (left - 2, top - 1, right + 2, bottom + 1)
    return hits_box(a, b, expanded) or any(
        segment_relation(a, b, c, d) for c, d in zip(corners, corners[1:] + corners[:1]))


def simplify_routes(rooms, connections):
    """Try one four-vertex shortcut per non-loop route, with a global trial cap.

    Both complete endpoint-adjacent segments stay exact.  No new protected
    finding or crossing pair is allowed; intersections and bends cannot rise.
    The new chord also stays clear of preview label backgrounds and room borders.
    """
    before_total = [route_stats(line.get("points", [])) for line in connections]
    total = {key: sum(item[key] for item in before_total) for key in ("length", "bends")}
    report = {"trial_limit": MAX_TRIALS, "trials": 0, "accepted": [],
              "before": dict(total), "after": dict(total), "budget_exhausted": False}
    labels = list(endpoint_labels(connections))  # Endpoints and labels never move.
    boxes = [room_box(room) for room in rooms.values()]
    for line in sorted(connections, key=lambda value: value["id"]):
        points = line.get("points", [])
        if line["from"] == line["to"] or len(points) <= 4:
            continue
        if report["trials"] >= MAX_TRIALS:
            report["budget_exhausted"] = True
            break
        report["trials"] += 1
        candidate = [points[0], points[1], points[-2], points[-1]]
        before, after = route_stats(points), route_stats(candidate)
        if after["length"] >= before["length"] - EPS or after["bends"] > before["bends"]:
            continue
        a, b = candidate[1:3]
        if close(a, b):
            continue
        # Reject self-overlap/crossing with either retained endpoint segment.
        if any(segment_relation(a, b, c, d) in ("crossing", "overlap")
               for c, d in ((candidate[0], a), (b, candidate[-1]))):
            continue
        # Two drawing units keep the new chord off a room's stroked boundary.
        if any(hits_box(a, b, (left - 2, top - 2, right + 2, bottom + 2))
               for left, top, right, bottom in boxes):
            continue
        if any(label_contact(a, b, box) for _name, box in labels):
            continue
        others = [other for other in connections if other["id"] != line["id"]]
        trial = {**line, "points": candidate}
        old_findings = affected_findings(rooms, [line], others)
        new_findings = affected_findings(rooms, [trial], others)
        if (not all(new_findings[key] <= old_findings[key] for key in PROTECTED)
                or not new_findings["route_crossings"] <= old_findings["route_crossings"]
                or new_findings["proper_intersections"] > old_findings["proper_intersections"]):
            continue
        line["points"] = candidate
        for key in total:
            total[key] += after[key] - before[key]
        report["accepted"].append({"connection": line["id"], "before": before, "after": after})
    # Recompute once to avoid accumulating reporting round-off across changes.
    final = [route_stats(line.get("points", [])) for line in connections]
    report["after"] = {key: sum(item[key] for item in final) for key in total}
    return report

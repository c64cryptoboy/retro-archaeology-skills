"""Small geometry measurements for map-layout candidates, not a layout solver."""
from __future__ import annotations

from collections import Counter
from itertools import combinations
import math

EPS = 1e-6

# Rectangular Trizbort docks: quarter-side positions, not angular ray intersections.
PORT_OFFSETS = {
    "n": (0, -1), "nne": (.5, -1), "ne": (1, -1), "ene": (1, -.5),
    "e": (1, 0), "ese": (1, .5), "se": (1, 1), "sse": (.5, 1),
    "s": (0, 1), "ssw": (-.5, 1), "sw": (-1, 1), "wsw": (-1, .5),
    "w": (-1, 0), "wnw": (-1, -.5), "nw": (-1, -1), "nnw": (-.5, -1),
}
# Use the twelve non-corner docks so every fan-out begins normal to one side.
PORT_SIDES = {port: side for side, ports in {
    "n": ("n", "nnw", "nne"), "e": ("e", "ene", "ese"),
    "s": ("s", "ssw", "sse"), "w": ("w", "wnw", "wsw"),
}.items() for port in ports}


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def subtract(a, b):
    return (a[0] - b[0], a[1] - b[1])


def close(a, b):
    return math.dist(a, b) < EPS


def segment_relation(a, b, c, d):
    """Return crossing, touch, overlap, or None for two closed segments."""
    u, v, w = subtract(b, a), subtract(d, c), subtract(c, a)
    determinant = cross(u, v)
    if abs(determinant) > EPS:
        t, s = cross(w, v) / determinant, cross(w, u) / determinant
        if -EPS <= t <= 1 + EPS and -EPS <= s <= 1 + EPS:
            return "crossing" if EPS < t < 1 - EPS and EPS < s < 1 - EPS else "touch"
        return None
    if abs(cross(w, u)) > EPS or math.dist(a, b) < EPS or math.dist(c, d) < EPS:
        return None
    axis = 0 if abs(u[0]) >= abs(u[1]) else 1
    lower = max(min(a[axis], b[axis]), min(c[axis], d[axis]))
    upper = min(max(a[axis], b[axis]), max(c[axis], d[axis]))
    return "overlap" if upper - lower > EPS else "touch" if upper >= lower - EPS else None


def hits_box(a, b, box):
    """Whether a segment enters the strict interior of a rectangle."""
    lower, upper = 0.0, 1.0
    for axis, (minimum, maximum) in enumerate(((box[0], box[2]), (box[1], box[3]))):
        delta = b[axis] - a[axis]
        if abs(delta) < EPS:
            if not minimum + EPS < a[axis] < maximum - EPS:
                return False
        else:
            left, right = sorted(((minimum + EPS - a[axis]) / delta, (maximum - EPS - a[axis]) / delta))
            lower, upper = max(lower, left), min(upper, right)
            if lower > upper:
                return False
    return lower <= upper


def boxes_overlap(a, b):
    return min(a[2], b[2]) - max(a[0], b[0]) > EPS and min(a[3], b[3]) - max(a[1], b[1]) > EPS


def room_box(room):
    x, y, w, h = (room[key] for key in ("x", "y", "w", "h"))
    return (x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def dock(room, port):
    x, y, w, h = (room[key] for key in ("x", "y", "w", "h"))
    dx, dy = PORT_OFFSETS[port]
    return [x + dx * w / 2, y + dy * h / 2]


def label_box(point, port, label):
    """Monospace SVG label bounds; native font metrics are not certified."""
    width, height = len(label) * 7.8, 13
    x, y = point
    port = PORT_SIDES.get(port, port)
    if port == "n":
        x, y = x - width / 2, y - 22
    elif port == "s":
        x, y = x - width / 2, y + 9
    elif port == "w":
        x, y = x - width - 9, y - height / 2
    else:
        x, y = x + 9, y - height / 2
    return [x, y, x + width, y + height]


def connection_relations(left, right):
    """Count segment relations, with the same shared-dock exception as measure."""
    found = Counter()
    lp, rp = left.get("points", []), right.get("points", [])
    for a, b in zip(lp, lp[1:]):
        for c, d in zip(rp, rp[1:]):
            relation = segment_relation(a, b, c, d)
            if relation == "touch":
                shared = set((left["from"], left["to"])) & set((right["from"], right["to"]))
                if shared and any(close(p, q) for p in (a, b) for q in (c, d)
                                  if (close(p, lp[0]) or close(p, lp[-1]))
                                  and (close(q, rp[0]) or close(q, rp[-1]))):
                    continue
            if relation:
                found[relation] += 1
    return found


def measure(rooms, connections):
    boxes = {key: room_box(value) for key, value in rooms.items()}
    overlaps = [list(pair) for pair in combinations(rooms, 2) if boxes_overlap(boxes[pair[0]], boxes[pair[1]])]
    room_hits, missing, labels = [], [], []
    for line in connections:
        points = line.get("points", [])
        if len(points) < 2:
            missing.append(line["id"])
            continue
        for key, box in boxes.items():
            if key not in (line["from"], line["to"]) and any(hits_box(a, b, box) for a, b in zip(points, points[1:])):
                room_hits.append([line["id"], key])
        for end, point, port in (("start", points[0], line["start_port"]), ("end", points[-1], line["end_port"])):
            label = line.get(end + "_label")
            if label:
                labels.append((line["id"] + ":" + end, label_box(point, port, label)))
    relations = {"crossing": [], "touch": [], "overlap": []}
    for left, right in combinations(connections, 2):
        for relation in connection_relations(left, right):
            relations[relation].append([left["id"], right["id"]])
    label_rooms = [[name, room] for name, box in labels for room, other in boxes.items() if boxes_overlap(box, other)]
    label_labels = [[a[0], b[0]] for a, b in combinations(labels, 2) if boxes_overlap(a[1], b[1])]
    return {
        "room_overlaps": overlaps, "route_room_intersections": room_hits,
        "route_crossings": relations["crossing"], "route_contacts": relations["touch"],
        "shared_route_segments": relations["overlap"], "missing_routes": missing,
        "label_room_overlaps": label_rooms, "label_label_overlaps": label_labels,
        "label_measurement_scope": "SVG monospace endpoint labels only; native text and route/label clearance require visual inspection",
    }

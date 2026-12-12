"""Bounded native dock allocation and local endpoint fan-out; no room placement."""
from __future__ import annotations

from collections import defaultdict
import math

from map_geometry import (EPS, PORT_OFFSETS, PORT_SIDES, boxes_overlap, close,
                          dock, label_box, room_box)

FAN_MARGIN = 32


def allocate_ports(rooms, connections):
    """Reserve ordinary endpoints first, then separate crowded exceptional endpoints."""
    ends = defaultdict(list)
    for line in connections:
        for end, room in (("start", line["from"]), ("end", line["to"])):
            ends[room].append((line, end))
    boxes = [room_box(room) for room in rooms.values()]
    assigned_labels = []
    for key in sorted(ends):
        room = rooms[key]
        occupied = defaultdict(int)
        # Stable order, independent of hash iteration; ordinary corridors retain priority.
        entries = sorted(ends[key], key=lambda item: (item[0]["exceptional"], not bool(item[0][item[1] + "_label"]), item[0]["id"], item[1]))
        for entry_index, (line, end) in enumerate(entries):
            original = line[end + "_port"]
            label = line[end + "_label"]
            other = rooms[line["to"] if end == "start" else line["from"]]
            dx, dy = other["x"] - room["x"], other["y"] - room["y"]
            distance = math.hypot(dx, dy)
            desired = (dx / distance, dy / distance) if distance else PORT_OFFSETS[original]

            def score(port):
                box = label_box(dock(room, port), port, label) if label else None
                collisions = sum(boxes_overlap(box, other_box) for other_box in boxes + assigned_labels) if box else 0
                side = PORT_SIDES[port]
                nx, ny = PORT_OFFSETS[side]
                # Keep the preferred side when possible; angle breaks ties between its slots.
                alignment = nx * desired[0] + ny * desired[1]
                point = dock(room, port)
                px, py = point[0] - room["x"], point[1] - room["y"]
                angle = (px * desired[0] + py * desired[1]) / math.hypot(px, py)
                return (occupied[port], collisions, side != original, -alignment, -angle, port)

            port = min(PORT_SIDES, key=score)
            line[end + "_backend_port"] = original
            # Separate local perimeter lanes; stay below half the default 96-unit gap.
            line[end + "_fan_margin"] = 24 + 2 * (entry_index % len(PORT_SIDES))
            line[end + "_port"] = port
            occupied[port] += 1
            if label:
                assigned_labels.append(label_box(dock(room, port), port, label))


def halo(room, margin=FAN_MARGIN):
    left, top, right, bottom = room_box(room)
    return (left - margin, top - margin, right + margin, bottom + margin)


def outer_dock(room, port, margin=FAN_MARGIN):
    point = dock(room, port)
    dx, dy = PORT_OFFSETS[PORT_SIDES[port]]
    return [point[0] + dx * margin, point[1] + dy * margin]


def cut_prefix(points, box):
    """Trim to the first exit from an endpoint's rectangular halo."""
    for index, (a, b) in enumerate(zip(points, points[1:])):
        if box[0] - EPS <= b[0] <= box[2] + EPS and box[1] - EPS <= b[1] <= box[3] + EPS:
            continue
        candidates = []
        for axis in (0, 1):
            delta = b[axis] - a[axis]
            if abs(delta) > EPS:
                boundary = box[axis + 2] if delta > 0 else box[axis]
                candidates.append((boundary - a[axis]) / delta)
        t = min(value for value in candidates if value >= -EPS)
        point = [a[k] + t * (b[k] - a[k]) for k in (0, 1)]
        return [point, *points[index + 1:]]
    return None  # Too little room for this local rewrite; retain the backend route.


def perimeter_path(start, end, box):
    """Shortest clockwise/counterclockwise walk between points on a rectangle."""
    left, top, right, bottom = box
    width, height = right - left, bottom - top
    length = 2 * (width + height)

    def coordinate(point):
        x, y = point
        if abs(y - top) < EPS:
            return x - left
        if abs(x - right) < EPS:
            return width + y - top
        if abs(y - bottom) < EPS:
            return width + height + right - x
        if abs(x - left) < EPS:
            return 2 * width + height + bottom - y
        raise ValueError("fan-out join is not on the room halo")

    corners = [(0, [left, top]), (width, [right, top]),
               (width + height, [right, bottom]), (2 * width + height, [left, bottom])]

    def clockwise(a, b):
        lo, hi = coordinate(a), coordinate(b)
        if hi < lo:
            hi += length
        between = sorted((position + offset, point) for position, point in corners for offset in (0, length)
                         if lo + EPS < position + offset < hi - EPS)
        return [a, *[point for _, point in between], b], hi - lo

    forward, fd = clockwise(start, end)
    backward, bd = clockwise(end, start)
    return forward if fd <= bd else list(reversed(backward))


def fan_out(rooms, connections):
    """Replace only changed endpoint neighborhoods; preserve the backend backbone."""
    for line in connections:
        changed = [end for end in ("start", "end") if line[end + "_port"] != line[end + "_backend_port"]]
        if not changed:
            continue
        if line["from"] == line["to"]:
            room = rooms[line["from"]]
            start, end = line["start_port"], line["end_port"]
            margin = max(line["start_fan_margin"], line["end_fan_margin"])
            points = [dock(room, start), *perimeter_path(outer_dock(room, start, margin), outer_dock(room, end, margin), halo(room, margin)), dock(room, end)]
        else:
            points = line["points"]
            for end in changed:
                reverse = end == "end"
                working = list(reversed(points)) if reverse else points
                room = rooms[line["to"] if reverse else line["from"]]
                port = line[end + "_port"]
                margin = line[end + "_fan_margin"]
                suffix = cut_prefix(working, halo(room, margin))
                if suffix is None:
                    # Decline the whole connection rewrite, not the map.  Existing
                    # label/collision checks still expose any retained crowding.
                    for endpoint in ("start", "end"):
                        line[endpoint + "_port"] = line[endpoint + "_backend_port"]
                    line["docking_note"] = "fan-out declined: route stays inside endpoint halo"
                    points = line["points"]
                    break
                working = [dock(room, port), *perimeter_path(outer_dock(room, port, margin), suffix[0], halo(room, margin)), *suffix[1:]]
                points = list(reversed(working)) if reverse else working
        line["points"] = [point for i, point in enumerate(points) if i == 0 or not close(point, points[i - 1])]

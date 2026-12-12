#!/usr/bin/env python3
"""Validate a normalized game map and generate a manual-entry worksheet."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from typing import Any

FORMAT = "game-map-description-v1"
REPORT_FORMAT = "game-map-description-report-v1"
KINDS = {"ordinary", "action", "conditional", "forced", "random", "data-only"}
STATES = {"initial", "dynamic"}
LAYOUT_MODES = {"auto", "planar", "listed"}
ID_PATTERN = re.compile(r"^[^\s]+$")

DEFAULT_DIRECTIONS = [
    {"id": "north", "label": "NORTH", "class": "planar", "dx": 0, "dy": -1, "opposite": "south"},
    {"id": "east", "label": "EAST", "class": "planar", "dx": 1, "dy": 0, "opposite": "west"},
    {"id": "south", "label": "SOUTH", "class": "planar", "dx": 0, "dy": 1, "opposite": "north"},
    {"id": "west", "label": "WEST", "class": "planar", "dx": -1, "dy": 0, "opposite": "east"},
    {"id": "up", "label": "UP", "class": "nonplanar", "opposite": "down"},
    {"id": "down", "label": "DOWN", "class": "nonplanar", "opposite": "up"},
    {"id": "in", "label": "IN", "class": "nonplanar", "opposite": "out"},
    {"id": "out", "label": "OUT", "class": "nonplanar", "opposite": "in"},
]


class MapValidationError(ValueError):
    """Raised when a normalized map fails validation."""

    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


def natural_key(value: str) -> list[tuple[int, Any]]:
    parts = re.split(r"(\d+)", value.casefold())
    return [(1, int(part)) if part.isdigit() else (0, part) for part in parts if part]


def scalar_id(value: Any, context: str, errors: list[str]) -> str | None:
    if not isinstance(value, str) or not value or not ID_PATTERN.fullmatch(value):
        errors.append(f"{context} must be a nonempty whitespace-free string")
        return None
    return value


def string_list(value: Any, context: str, errors: list[str]) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
        errors.append(f"{context} must be an array of strings")
        return []
    return value


def load_json(path: Path) -> tuple[dict[str, Any], bytes]:
    raw = path.read_bytes()
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise MapValidationError([f"invalid UTF-8 JSON: {error}"]) from error
    if not isinstance(value, dict):
        raise MapValidationError(["top-level JSON value must be an object"])
    return value, raw


def validate_map(data: dict[str, Any], input_bytes: bytes = b"") -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    if data.get("format") != FORMAT:
        errors.append(f"format must equal {FORMAT!r}")
    if not isinstance(data.get("title"), str) or not data.get("title", "").strip():
        errors.append("title must be a nonempty string")

    source_ids: set[str] = set()
    sources = data.get("sources", [])
    if not isinstance(sources, list):
        errors.append("sources must be an array")
        sources = []
    for index, source in enumerate(sources):
        context = f"sources[{index}]"
        if not isinstance(source, dict):
            errors.append(f"{context} must be an object")
            continue
        source_id = scalar_id(source.get("id"), f"{context}.id", errors)
        if source_id:
            if source_id in source_ids:
                errors.append(f"duplicate source id {source_id!r}")
            source_ids.add(source_id)
        if not isinstance(source.get("label"), str) or not source.get("label", "").strip():
            errors.append(f"{context}.label must be a nonempty string")
        sha256 = source.get("sha256")
        if sha256 is not None and (not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha256)):
            errors.append(f"{context}.sha256 must be 64 hexadecimal characters")

    raw_directions = data.get("directions", DEFAULT_DIRECTIONS)
    if not isinstance(raw_directions, list) or not raw_directions:
        errors.append("directions must be a nonempty array when supplied")
        raw_directions = []
    directions: dict[str, dict[str, Any]] = {}
    direction_order: list[str] = []
    for index, direction in enumerate(raw_directions):
        context = f"directions[{index}]"
        if not isinstance(direction, dict):
            errors.append(f"{context} must be an object")
            continue
        direction_id = scalar_id(direction.get("id"), f"{context}.id", errors)
        if not direction_id:
            continue
        if direction_id in directions:
            errors.append(f"duplicate direction id {direction_id!r}")
            continue
        label = direction.get("label")
        if not isinstance(label, str) or not label.strip():
            errors.append(f"{context}.label must be a nonempty string")
        direction_class = direction.get("class")
        if direction_class not in {"planar", "nonplanar"}:
            errors.append(f"{context}.class must be 'planar' or 'nonplanar'")
        if direction_class == "planar":
            dx, dy = direction.get("dx"), direction.get("dy")
            if isinstance(dx, bool) or isinstance(dy, bool) or not isinstance(dx, int) or not isinstance(dy, int):
                errors.append(f"{context} planar dx/dy must be integers")
            elif (dx == 0) == (dy == 0):
                errors.append(f"{context} planar direction must use exactly one nonzero axis")
        opposite = direction.get("opposite")
        if opposite is not None and not isinstance(opposite, str):
            errors.append(f"{context}.opposite must be a direction id")
        directions[direction_id] = direction
        direction_order.append(direction_id)
    for direction_id, direction in directions.items():
        opposite = direction.get("opposite")
        if opposite is not None and opposite not in directions:
            errors.append(f"direction {direction_id!r} has unknown opposite {opposite!r}")
        elif opposite is not None and directions[opposite].get("opposite") != direction_id:
            errors.append(f"direction {direction_id!r} and opposite {opposite!r} are not mutually paired")

    region_ids: set[str] = set()
    regions_by_id: dict[str, dict[str, Any]] = {}
    regions = data.get("regions")
    if not isinstance(regions, list) or not regions:
        errors.append("regions must be a nonempty array")
        regions = []
    for index, region in enumerate(regions):
        context = f"regions[{index}]"
        if not isinstance(region, dict):
            errors.append(f"{context} must be an object")
            continue
        region_id = scalar_id(region.get("id"), f"{context}.id", errors)
        if region_id:
            if region_id in region_ids:
                errors.append(f"duplicate region id {region_id!r}")
            region_ids.add(region_id)
            regions_by_id[region_id] = region
        if not isinstance(region.get("name"), str) or not region.get("name", "").strip():
            errors.append(f"{context}.name must be a nonempty string")
        order = region.get("order", index)
        if isinstance(order, bool) or not isinstance(order, int):
            errors.append(f"{context}.order must be an integer")
        string_list(region.get("notes"), f"{context}.notes", errors)

    room_ids: set[str] = set()
    rooms_by_id: dict[str, dict[str, Any]] = {}
    rooms = data.get("rooms")
    if not isinstance(rooms, list) or not rooms:
        errors.append("rooms must be a nonempty array")
        rooms = []
    occupied: dict[tuple[str, int, int], str] = {}
    for index, room in enumerate(rooms):
        context = f"rooms[{index}]"
        if not isinstance(room, dict):
            errors.append(f"{context} must be an object")
            continue
        room_id = scalar_id(room.get("id"), f"{context}.id", errors)
        if room_id:
            if room_id in room_ids:
                errors.append(f"duplicate room id {room_id!r}")
            room_ids.add(room_id)
            rooms_by_id[room_id] = room
        if not isinstance(room.get("name"), str) or not room.get("name", "").strip():
            errors.append(f"{context}.name must be a nonempty string")
        region_id = room.get("region")
        if not isinstance(region_id, str) or region_id not in region_ids:
            errors.append(f"{context}.region references unknown region {region_id!r}")
        position = room.get("position")
        if position is not None:
            if not isinstance(position, dict):
                errors.append(f"{context}.position must be an object")
            else:
                x, y = position.get("x"), position.get("y")
                if isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, int) or not isinstance(y, int):
                    errors.append(f"{context}.position x/y must be integers")
                elif isinstance(region_id, str) and room_id:
                    key = (region_id, x, y)
                    if key in occupied:
                        errors.append(f"rooms {occupied[key]!r} and {room_id!r} share region coordinate ({x}, {y})")
                    occupied[key] = room_id
        string_list(room.get("flags"), f"{context}.flags", errors)
        string_list(room.get("notes"), f"{context}.notes", errors)
        evidence = string_list(room.get("evidence"), f"{context}.evidence", errors)
        for source_id in evidence:
            if source_id not in source_ids:
                errors.append(f"{context}.evidence references unknown source {source_id!r}")

    for index, region in enumerate(regions):
        if not isinstance(region, dict) or not isinstance(region.get("id"), str):
            continue
        entry_order = region.get("entry_order")
        if entry_order is None:
            continue
        order_ids = string_list(entry_order, f"regions[{index}].entry_order", errors)
        expected = {room_id for room_id, room in rooms_by_id.items() if room.get("region") == region["id"]}
        if len(order_ids) != len(set(order_ids)):
            errors.append(f"regions[{index}].entry_order contains duplicates")
        if set(order_ids) != expected:
            errors.append(f"regions[{index}].entry_order must contain each room in the region exactly once")

    exits = data.get("exits", [])
    if not isinstance(exits, list):
        errors.append("exits must be an array")
        exits = []
    exit_slots: set[tuple[str, str]] = set()
    normalized_exits: list[dict[str, Any]] = []
    planar_count = 0
    listed_count = 0
    for index, exit_value in enumerate(exits):
        context = f"exits[{index}]"
        if not isinstance(exit_value, dict):
            errors.append(f"{context} must be an object")
            continue
        source = scalar_id(exit_value.get("from"), f"{context}.from", errors)
        target = scalar_id(exit_value.get("to"), f"{context}.to", errors)
        direction_id = scalar_id(exit_value.get("direction"), f"{context}.direction", errors)
        if source and source not in room_ids:
            errors.append(f"{context}.from references unknown room {source!r}")
        if target and target not in room_ids:
            errors.append(f"{context}.to references unknown room {target!r}")
        if direction_id and direction_id not in directions:
            errors.append(f"{context}.direction references unknown direction {direction_id!r}")
        if source and direction_id:
            slot = (source, direction_id)
            if slot in exit_slots:
                errors.append(f"duplicate exit slot {source!r}/{direction_id!r}; model alternatives as outcomes or transitions")
            exit_slots.add(slot)
        kind = exit_value.get("kind", "ordinary")
        state = exit_value.get("state", "initial")
        layout = exit_value.get("layout", "auto")
        if kind not in KINDS:
            errors.append(f"{context}.kind must be one of {sorted(KINDS)}")
        if state not in STATES:
            errors.append(f"{context}.state must be one of {sorted(STATES)}")
        if layout not in LAYOUT_MODES:
            errors.append(f"{context}.layout must be one of {sorted(LAYOUT_MODES)}")
        if state == "dynamic" and (not isinstance(exit_value.get("trigger"), str) or not exit_value.get("trigger", "").strip()):
            errors.append(f"{context}.trigger is required for a dynamic exit")
        if kind == "action" and (not isinstance(exit_value.get("trigger"), str) or not exit_value.get("trigger", "").strip()):
            errors.append(f"{context}.trigger is required for an action exit")
        if kind == "conditional" and (not isinstance(exit_value.get("condition"), str) or not exit_value.get("condition", "").strip()):
            errors.append(f"{context}.condition is required for a conditional exit")
        outcomes = exit_value.get("outcomes", [])
        if outcomes is not None and not isinstance(outcomes, list):
            errors.append(f"{context}.outcomes must be an array of room ids")
            outcomes = []
        for outcome in outcomes or []:
            if not isinstance(outcome, str) or outcome not in room_ids:
                errors.append(f"{context}.outcomes references unknown room {outcome!r}")
        if kind == "random" and not outcomes:
            errors.append(f"{context}.outcomes is required for a random exit")
        evidence = string_list(exit_value.get("evidence"), f"{context}.evidence", errors)
        for source_id in evidence:
            if source_id not in source_ids:
                errors.append(f"{context}.evidence references unknown source {source_id!r}")
        if layout == "listed" and (not isinstance(exit_value.get("layout_reason"), str) or not exit_value.get("layout_reason", "").strip()):
            errors.append(f"{context}.layout_reason is required when layout is 'listed'")

        resolved_layout = "listed"
        if source in rooms_by_id and target in rooms_by_id and direction_id in directions:
            source_room, target_room = rooms_by_id[source], rooms_by_id[target]
            direction = directions[direction_id]
            source_position = source_room.get("position")
            target_position = target_room.get("position")
            can_planar = (
                direction.get("class") == "planar"
                and source_room.get("region") == target_room.get("region")
                and isinstance(source_position, dict)
                and isinstance(target_position, dict)
                and all(
                    isinstance(value, int) and not isinstance(value, bool)
                    for value in (
                        source_position.get("x"), source_position.get("y"),
                        target_position.get("x"), target_position.get("y"),
                    )
                )
            )
            if layout == "planar" and not can_planar:
                errors.append(f"{context} requests planar layout without planar direction and same-region coordinates")
            if can_planar and layout in ("auto", "planar"):
                resolved_layout = "planar"
                delta_x = target_position["x"] - source_position["x"]
                delta_y = target_position["y"] - source_position["y"]
                dx, dy = direction.get("dx"), direction.get("dy")
                aligned = False
                if isinstance(dx, int) and isinstance(dy, int):
                    aligned = (
                        (dx == 0 and delta_x == 0 and delta_y * dy > 0)
                        or (dy == 0 and delta_y == 0 and delta_x * dx > 0)
                    )
                if not aligned:
                    errors.append(
                        f"{context} geometry contradicts {direction_id}: "
                        f"{source}@({source_position['x']},{source_position['y']}) -> "
                        f"{target}@({target_position['x']},{target_position['y']}); "
                        "fix coordinates or use layout='listed' with a reason"
                    )
        if resolved_layout == "planar":
            planar_count += 1
        else:
            listed_count += 1
        normalized = dict(exit_value)
        normalized["_resolved_layout"] = resolved_layout
        normalized_exits.append(normalized)

    transitions = data.get("transitions", [])
    if not isinstance(transitions, list):
        errors.append("transitions must be an array")
        transitions = []
    transition_ids: set[str] = set()
    for index, transition in enumerate(transitions):
        context = f"transitions[{index}]"
        if not isinstance(transition, dict):
            errors.append(f"{context} must be an object")
            continue
        transition_id = scalar_id(transition.get("id"), f"{context}.id", errors)
        if transition_id:
            if transition_id in transition_ids:
                errors.append(f"duplicate transition id {transition_id!r}")
            transition_ids.add(transition_id)
        source = transition.get("from")
        if not isinstance(source, str) or source not in room_ids:
            errors.append(f"{context}.from references unknown room {source!r}")
        if not isinstance(transition.get("kind"), str) or not transition.get("kind", "").strip():
            errors.append(f"{context}.kind must be a nonempty string")
        if not isinstance(transition.get("trigger"), str) or not transition.get("trigger", "").strip():
            errors.append(f"{context}.trigger must be a nonempty string")
        outcomes = transition.get("outcomes", [])
        if not isinstance(outcomes, list) or not outcomes:
            errors.append(f"{context}.outcomes must be a nonempty array")
            outcomes = []
        for outcome_index, outcome in enumerate(outcomes):
            if not isinstance(outcome, dict):
                errors.append(f"{context}.outcomes[{outcome_index}] must be an object")
                continue
            target = outcome.get("to")
            if target is not None and (not isinstance(target, str) or target not in room_ids):
                errors.append(f"{context}.outcomes[{outcome_index}].to references unknown room {target!r}")
            if not isinstance(outcome.get("description"), str) or not outcome.get("description", "").strip():
                errors.append(f"{context}.outcomes[{outcome_index}].description must be nonempty")
        evidence = string_list(transition.get("evidence"), f"{context}.evidence", errors)
        for source_id in evidence:
            if source_id not in source_ids:
                errors.append(f"{context}.evidence references unknown source {source_id!r}")

    for region_id, region in regions_by_id.items():
        positioned = [room for room in rooms if isinstance(room, dict) and room.get("region") == region_id and isinstance(room.get("position"), dict)]
        if positioned:
            xs = [room["position"]["x"] for room in positioned if isinstance(room["position"].get("x"), int)]
            ys = [room["position"]["y"] for room in positioned if isinstance(room["position"].get("y"), int)]
            if xs and ys and (max(xs) - min(xs) + 1) * (max(ys) - min(ys) + 1) > 400:
                warnings.append(f"region {region_id!r} placement spans more than 400 cells; output will use coordinates instead of a grid")

    report = {
        "format": REPORT_FORMAT,
        "status": "PASS" if not errors else "FAIL",
        "inputSha256": hashlib.sha256(input_bytes).hexdigest() if input_bytes else None,
        "counts": {
            "sources": len(sources),
            "directions": len(directions),
            "regions": len(regions),
            "rooms": len(rooms),
            "exits": len(exits),
            "transitions": len(transitions),
            "planarValidatedExits": planar_count,
            "explicitlyListedExits": listed_count,
        },
        "errors": errors,
        "warnings": warnings,
        "_directions": directions,
        "_direction_order": direction_order,
        "_rooms_by_id": rooms_by_id,
        "_regions_by_id": regions_by_id,
        "_exits": normalized_exits,
    }
    return report


def public_report(report: dict[str, Any], output_bytes: bytes | None = None) -> dict[str, Any]:
    result = {key: value for key, value in report.items() if not key.startswith("_")}
    if output_bytes is not None:
        result["outputSha256"] = hashlib.sha256(output_bytes).hexdigest()
    return result


def clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.replace("|", "\\|").split())


def room_label(room: dict[str, Any]) -> str:
    return f"[{clean_text(room['id'])}] {clean_text(room['name'])}"


def ordered_regions(data: dict[str, Any]) -> list[dict[str, Any]]:
    return sorted(data["regions"], key=lambda region: (region.get("order", 0), natural_key(region["id"])))


def ordered_rooms(region: dict[str, Any], rooms_by_id: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    if region.get("entry_order") is not None:
        return [rooms_by_id[room_id] for room_id in region["entry_order"]]
    rooms = [room for room in rooms_by_id.values() if room["region"] == region["id"]]
    return sorted(
        rooms,
        key=lambda room: (
            0 if isinstance(room.get("position"), dict) else 1,
            room.get("position", {}).get("y", 0),
            room.get("position", {}).get("x", 0),
            natural_key(room["id"]),
        ),
    )


def placement_lines(region: dict[str, Any], rooms: list[dict[str, Any]]) -> list[str]:
    positioned = [room for room in rooms if isinstance(room.get("position"), dict)]
    if not positioned:
        return ["No planar placement coordinates are asserted for this region."]
    xs = [room["position"]["x"] for room in positioned]
    ys = [room["position"]["y"] for room in positioned]
    min_x, max_x, min_y, max_y = min(xs), max(xs), min(ys), max(ys)
    area = (max_x - min_x + 1) * (max_y - min_y + 1)
    lines = [
        "Coordinates increase eastward (x) and southward (y). The grid shows placement only; create exits from the directed room entries below.",
        "",
    ]
    if area > 400:
        for room in positioned:
            lines.append(f"- ({room['position']['x']}, {room['position']['y']}): {room_label(room)}")
        return lines
    by_position = {(room["position"]["x"], room["position"]["y"]): room for room in positioned}
    x_values = list(range(min_x, max_x + 1))
    lines.append("| y \\ x | " + " | ".join(str(x) for x in x_values) + " |")
    lines.append("|---|" + "|".join("---" for _ in x_values) + "|")
    for y in range(min_y, max_y + 1):
        cells = [room_label(by_position[(x, y)]) if (x, y) in by_position else "" for x in x_values]
        lines.append(f"| {y} | " + " | ".join(cells) + " |")
    return lines


def exit_detail(
    exit_value: dict[str, Any],
    rooms_by_id: dict[str, dict[str, Any]],
    directions: dict[str, dict[str, Any]],
    exits: list[dict[str, Any]],
    *,
    include_source: bool = False,
) -> str:
    direction = directions[exit_value["direction"]]
    target = rooms_by_id[exit_value["to"]]
    details = []
    kind = exit_value.get("kind", "ordinary")
    state = exit_value.get("state", "initial")
    if state == "dynamic":
        details.append("DYNAMIC")
    if kind != "ordinary":
        details.append(kind.replace("-", " ").upper())
    if exit_value.get("trigger"):
        details.append(f"Trigger: {clean_text(exit_value['trigger'])}")
    if exit_value.get("condition"):
        details.append(f"Condition: {clean_text(exit_value['condition'])}")
    outcomes = exit_value.get("outcomes", []) or []
    if outcomes:
        labels = [room_label(rooms_by_id[outcome]) for outcome in outcomes]
        details.append("Actual outcomes: " + ", ".join(labels))
    if exit_value.get("note"):
        details.append(clean_text(exit_value["note"]))

    expected = direction.get("opposite")
    returns = [candidate for candidate in exits if candidate.get("from") == exit_value["to"] and candidate.get("to") == exit_value["from"]]
    if expected and any(candidate.get("direction") == expected for candidate in returns):
        pass
    elif returns:
        labels = [clean_text(directions[candidate["direction"]]["label"]) for candidate in returns]
        suffix = f", not {clean_text(directions[expected]['label'])}" if expected in directions else ""
        details.append(f"Return uses {', '.join(labels)}{suffix}")
    else:
        details.append("ONE-WAY DIRECT EDGE")
    if exit_value.get("evidence"):
        details.append("Evidence: " + ", ".join(f"`{clean_text(item)}`" for item in exit_value["evidence"]))
    tail = " " + "; ".join(details) + "." if details else ""
    prefix = f"From {room_label(rooms_by_id[exit_value['from']])}: " if include_source else ""
    return f"- {prefix}**{clean_text(direction['label'])} → {room_label(target)}.**{tail}"


def generate_markdown(data: dict[str, Any], report: dict[str, Any]) -> str:
    if report["errors"]:
        raise MapValidationError(report["errors"])
    rooms_by_id = report["_rooms_by_id"]
    directions = report["_directions"].copy()
    exits = report["_exits"]
    label_counts = Counter(clean_text(direction["label"]) for direction in directions.values())
    transitions_by_room: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    # Assign layout markers before grouping, including events with no room destination.
    for ordinal, transition in enumerate(data.get("transitions", []), 1):
        marker = f"T{ordinal}"
        label_counts[marker] += 1
        transitions_by_room.setdefault(transition["from"], []).append((marker, transition))

    # Qualify ambiguous labels only in the worksheet, never in the source or export.
    for key, direction in directions.items():
        if label_counts[clean_text(direction["label"])] > 1:
            directions[key] = {**direction, "label": f"{direction['label']} (`{key}`)"}
    order_index = {direction_id: index for index, direction_id in enumerate(report["_direction_order"])}

    lines = [
        f"# {clean_text(data['title'])} — manual map-entry worksheet",
        "",
        "Generated from one normalized directed graph. Do not infer an exit from proximity alone; the room entries are authoritative.",
        "",
        "## Reading this worksheet",
        "",
        "- Placement tables show coordinates only, not implied connections.",
        "- Every exit is directed. Reciprocal, one-way, and mismatched returns are calculated from the graph.",
        "- Nonplanar, cross-region, and explicitly exceptional links are listed rather than disguised as ordinary geometry.",
        "- `DYNAMIC`, `ACTION`, `CONDITIONAL`, `FORCED`, `RANDOM`, and `DATA ONLY` qualify special behavior.",
        "",
    ]
    scope = clean_text(data.get("scope"))
    if scope:
        lines += [f"**Scope:** {scope}", ""]
    if data.get("sources"):
        lines += ["## Sources", ""]
        for source in data["sources"]:
            detail = f"; SHA-256 `{source['sha256'].lower()}`" if source.get("sha256") else ""
            note = f" — {clean_text(source['note'])}" if source.get("note") else ""
            lines.append(f"- `{clean_text(source['id'])}`: {clean_text(source['label'])}{detail}{note}")
        lines.append("")

    for region in ordered_regions(data):
        rooms = ordered_rooms(region, rooms_by_id)
        lines += [f"## {clean_text(region['name'])}", ""]
        if region.get("description"):
            lines += [clean_text(region["description"]), ""]
        for note in region.get("notes", []):
            lines.append(f"- {clean_text(note)}")
        if region.get("notes"):
            lines.append("")
        lines += ["### Suggested placement", "", *placement_lines(region, rooms), ""]
        listed = [exit_value for exit_value in exits if exit_value.get("from") in {room["id"] for room in rooms} and exit_value["_resolved_layout"] == "listed"]
        if listed:
            lines += ["### Explicitly listed links", ""]
            for exit_value in sorted(listed, key=lambda value: (natural_key(value["from"]), order_index.get(value["direction"], 999))):
                reason = clean_text(exit_value.get("layout_reason"))
                reason_text = f" Layout reason: {reason}." if reason else ""
                lines.append(exit_detail(exit_value, rooms_by_id, directions, exits, include_source=True) + reason_text)
            lines.append("")
        lines += ["### Room-entry order and exits", ""]
        for room in rooms:
            flags = room.get("flags", [])
            flag_text = " — " + ", ".join(clean_text(flag) for flag in flags) if flags else ""
            lines += [f"#### {room_label(room)}{flag_text}", ""]
            if room.get("description"):
                lines += [clean_text(room["description"]), ""]
            for note in room.get("notes", []):
                lines.append(f"- **Room note:** {clean_text(note)}")
            if room.get("notes"):
                lines.append("")
            room_exits = [exit_value for exit_value in exits if exit_value.get("from") == room["id"]]
            room_exits.sort(key=lambda value: order_index.get(value["direction"], 999))
            if room_exits:
                lines.extend(exit_detail(exit_value, rooms_by_id, directions, exits) for exit_value in room_exits)
            else:
                lines.append("- **No directional exits.**")
            if room.get("evidence"):
                lines.append("- **Room evidence:** " + ", ".join(f"`{clean_text(item)}`" for item in room["evidence"]))
            for marker, transition in transitions_by_room.get(room["id"], []):
                outcomes = []
                for outcome in transition["outcomes"]:
                    destination = f" → {room_label(rooms_by_id[outcome['to']])}" if outcome.get("to") else ""
                    condition = f" ({clean_text(outcome['condition'])})" if outcome.get("condition") else ""
                    outcomes.append(f"{clean_text(outcome['description'])}{destination}{condition}")
                evidence = " Evidence: " + ", ".join(f"`{clean_text(item)}`" for item in transition.get("evidence", [])) + "." if transition.get("evidence") else ""
                lines.append(
                    f"- `{marker}` **Transition `{clean_text(transition['id'])}` ({clean_text(transition['kind']).upper()}):** "
                    f"Trigger: {clean_text(transition['trigger'])}. Outcomes: {'; '.join(outcomes)}.{evidence}"
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as handle:
        temporary = Path(handle.name)
        handle.write(data)
    try:
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def write_report(path: Path | None, report: dict[str, Any], output_bytes: bytes | None = None) -> None:
    if path is None:
        return
    payload = (json.dumps(public_report(report, output_bytes), indent=2, sort_keys=True) + "\n").encode()
    atomic_write(path, payload)


def run(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "build", "check"):
        subparser = subparsers.add_parser(command)
        subparser.add_argument("input", type=Path)
        if command == "build":
            subparser.add_argument("--output", type=Path, required=True)
        elif command == "check":
            subparser.add_argument("output", type=Path)
        subparser.add_argument("--report", type=Path)
    args = parser.parse_args(argv)

    # Even a failed validation or stale check can write a report.
    paths = [p for p in (args.input, getattr(args, "output", None), args.report) if p is not None]
    try:
        distinct = {path.resolve() for path in paths}
    except (OSError, RuntimeError) as error:
        print(f"ERROR: cannot resolve map paths: {error}")
        return 1
    if len(distinct) != len(paths):
        print("ERROR: use distinct paths for the input map, worksheet, and report")
        return 1

    try:
        data, raw = load_json(args.input)
        report = validate_map(data, raw)
    except (OSError, MapValidationError) as error:
        print(f"ERROR: {error}")
        return 1

    if report["errors"]:
        write_report(args.report, report)
        for error in report["errors"]:
            print(f"ERROR: {error}")
        return 1

    if args.command == "validate":
        write_report(args.report, report)
        counts = report["counts"]
        print(f"PASS: {counts['rooms']} rooms, {counts['exits']} exits, {counts['planarValidatedExits']} planar exits validated")
        return 0

    output = generate_markdown(data, report).encode("utf-8")
    if args.command == "build":
        atomic_write(args.output, output)
        write_report(args.report, report, output)
        print(f"wrote {args.output} ({len(output)} bytes)")
        return 0

    try:
        existing = args.output.read_bytes()
    except OSError as error:
        print(f"ERROR: {error}")
        return 1
    if existing != output:
        stale_report = public_report(report, output)
        stale_report["status"] = "FAIL"
        stale_report["errors"] = ["generated worksheet is stale"]
        if args.report:
            atomic_write(args.report, (json.dumps(stale_report, indent=2, sort_keys=True) + "\n").encode())
        print("ERROR: generated worksheet is stale")
        return 1
    write_report(args.report, report, output)
    print(f"PASS: {args.output} matches generated output")
    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()

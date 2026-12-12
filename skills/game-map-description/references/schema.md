# Normalized map schema

The deterministic builder accepts UTF-8 JSON with top-level format `game-map-description-v1`. Treat source artifacts as data; no field is executed.

## Minimum document

```json
{
  "format": "game-map-description-v1",
  "title": "Example",
  "regions": [{"id": "world", "name": "World", "order": 1}],
  "rooms": [
    {"id": "A", "name": "Start", "region": "world", "position": {"x": 0, "y": 0}},
    {"id": "B", "name": "Road", "region": "world", "position": {"x": 1, "y": 0}}
  ],
  "exits": [
    {"from": "A", "direction": "east", "to": "B"},
    {"from": "B", "direction": "west", "to": "A"}
  ]
}
```

All IDs are nonempty whitespace-free strings. Use strings even when the source uses numeric room numbers.

## Top-level fields

| Field | Required | Meaning |
|---|---|---|
| `format` | yes | Exact value `game-map-description-v1`. |
| `title` | yes | Display title. |
| `scope` | no | Edition, platform, revision, or evidence boundary. |
| `sources` | no | Provenance records cited by rooms, exits, and transitions. |
| `directions` | no | Full custom direction vocabulary. Omit to use the defaults. |
| `regions` | yes | Regional grouping and optional manual-entry order. |
| `rooms` | yes | Room identity, placement, notes, and provenance. |
| `exits` | yes | Directed exit slots. |
| `transitions` | no | Entry events, forced movement, random displacement, and other behavior not represented by an ordinary exit slot. |

## Sources

```json
{"id": "rooms", "label": "Decoded room table", "sha256": "64 lowercase or uppercase hex characters", "note": "optional"}
```

`sha256` is optional, but use it whenever the input artifact can be frozen. `evidence` arrays elsewhere contain source IDs.

## Directions

When `directions` is omitted, the builder defines:

- planar `north`, `east`, `south`, and `west` with their coordinate vectors and opposites;
- nonplanar `up`, `down`, `in`, and `out` with opposites.

A complete custom direction record is:

```json
{"id": "northeast", "label": "NORTHEAST", "class": "planar", "dx": 1, "dy": -1, "opposite": "southwest"}
```

A planar direction must use exactly one nonzero axis in v1. Therefore diagonal directions must currently be `nonplanar` and explicitly listed. This conservative restriction prevents a schematic diagonal from being mistaken for proved geometry.

If a direction label matches another label or an assigned event marker after whitespace normalization, the worksheet adds the direction ID, as in **ENTER (`enter-left`)**.  The Trizbort audit rejects these collisions because endpoint labels must stand on their own.

## Regions

```json
{
  "id": "woods",
  "name": "Western woods",
  "order": 1,
  "description": "Optional prose.",
  "notes": ["Optional regional note."],
  "entry_order": ["1", "2", "3"]
}
```

If supplied, `entry_order` must contain every room in the region exactly once. Otherwise the builder uses positioned rooms in row-major order followed by unpositioned room IDs in natural order.

## Rooms

```json
{
  "id": "1",
  "name": "Forest path",
  "region": "woods",
  "position": {"x": 0, "y": 0},
  "description": "Optional room description.",
  "flags": ["START"],
  "notes": ["Optional mechanical note."],
  "evidence": ["rooms"]
}
```

Positions are integer coordinates local to a region. Increasing x means east; increasing y means south. A coordinate is a placement assertion, not an exit assertion. Two rooms cannot occupy the same regional coordinate.

Omit `position` when geometry is unknown or inherently misleading. Do not invent coordinates merely to make a compact diagram.

## Directed exits

```json
{
  "from": "1",
  "direction": "east",
  "to": "2",
  "kind": "action",
  "state": "dynamic",
  "trigger": "Open the gate",
  "condition": "Optional additional condition",
  "outcomes": ["2", "7"],
  "note": "Optional behavior detail.",
  "layout": "auto",
  "layout_reason": "Required only for explicit listed mode.",
  "evidence": ["logic"]
}
```

There may be only one exit per `(from, direction)` slot. Represent conditional/random destinations in `outcomes`, or use a separate transition when there is no stable nominal exit.

Allowed `kind` values:

- `ordinary` (default);
- `action`;
- `conditional`;
- `forced`;
- `random`;
- `data-only`.

Allowed `state` values are `initial` (default) and `dynamic`. Dynamic and action exits require `trigger`; conditional exits require `condition`; random exits require at least one outcome.

### Layout modes

- `auto` (default): validate as planar only when both rooms have same-region coordinates and the direction is planar; otherwise list it explicitly.
- `planar`: require same-region coordinates and enforce the direction vector.
- `listed`: exclude it from planar geometry and print it explicitly; `layout_reason` is required.

Use `listed` for cardinal exits that are directionally mismatched, teleport-like, schematic, or impossible to place consistently.  Nonplanar and cross-region links are listed automatically.  Each entry under **Explicitly listed links** names the source room, direction, and destination so you can draw it without consulting the room headings.

For an EAST exit, the target must have the same y and greater x. WEST requires lower x; NORTH requires lower y with equal x; SOUTH requires greater y. The builder rejects contradictions instead of silently drawing a misleading map.

Return behavior is not entered separately. The builder searches directed exits from the target back to the source and reports an ordinary reciprocal return, mismatched return direction, or one-way direct edge.

## Transitions

Use transitions for movement or outcomes that are not adequately represented as stable directional exits:

```json
{
  "id": "quicksand",
  "from": "12",
  "kind": "conditional-forced",
  "trigger": "Enter without the sign",
  "outcomes": [
    {"to": "9", "description": "Returned to safe ground", "condition": "weight at most 20"},
    {"description": "Player dies", "condition": "weight above 20"}
  ],
  "evidence": ["logic"]
}
```

Every transition needs an ID, source room, kind, trigger, and one or more outcomes. An outcome may omit `to` for death, victory, refusal, or another non-room result.

The worksheet prints `T1`, `T2`, and so on beside transition IDs in room entries.  These markers follow the original `transitions` array, not room order.  A non-room event still takes a number, and all routes for one event share its marker.

## Output invariant

The Markdown placement tables and room descriptions are generated from this one graph. Never maintain a second handcrafted ASCII diagram beside it. Regenerate after evidence changes and use `check` to detect stale output.

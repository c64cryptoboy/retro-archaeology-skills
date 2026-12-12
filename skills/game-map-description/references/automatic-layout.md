# Bounded automatic layout candidates

This optional helper reduces repetitive placement and export work while keeping the semantic graph authoritative.  It is a prototype for reasoning-led use, not a standalone map editor or a promise of readable layouts for every adventure.

## Dependencies and first use

The worksheet builder remains standard-library-only.  The optional layout helper additionally needs existing **Graphviz `neato` with JSON output** and **NetworkX**.  Do not install or change dependencies silently.  Runtime versions are recorded in each report; reproducibility across different Graphviz versions is not claimed.

From the skill directory:

```bash
python3 scripts/map_layout.py MAP.json --output NEW-OUTPUT-DIRECTORY
python3 scripts/map_layout.py MAP.json --placement compact --output NEW-COMPACT-DIRECTORY
python3 -m unittest discover -s scripts/tests -v
```

The input uses [the existing schema](schema.md), with **no room positions**.  Refusing supplied positions prevents a reference drawing from being passed off as an independent automatic result.  For a known regression, deliberately derive a position-free input and retain the derivation.  `layout: "planar"` still requires positions under the original validator; use `auto` for automatic placement intentions, not an invalid position-free `planar` record.

The helper never changes the input, overwrites a prior output directory, launches an emulator, invokes native Trizbort, or executes the game's code.  The current bounds are 200 rooms, 800 expanded room-to-room arcs, and 30 seconds per backend invocation.  These are resource bounds, not a claim that all graphs within them are practical.

## Experimental compact placement

Default `--placement legacy` is unchanged.  Optional `--placement compact` tries to reduce empty space and organize linked local structures before the same downstream routing and export.  Generate both into separate directories and inspect them; **smaller does not mean easier to read**.  In the first transfer evaluation, two unfamiliar medium maps improved, but the known Gothmog map became substantially smaller and more tangled.  See [the full compact-placement result](layout-compact-evaluation.md).

The compact option groups rooms by same-region hard compass connections.  It reuses rows and columns through longest-path axis ranks, adds at most 256 acyclic separating inequalities across the map for actual room collisions, and falls back to distinct ordinal ranks if that budget is exhausted.  Contradictory directions or equality-forced coincidences remain refusals.  It then compares two fixed packing candidates: a compact shelf arrangement and one connectivity-aware greedy arrangement.  The latter starts with the largest block, attaches strongly linked blocks, and considers at most 64 nonoverlapping translations per added block, without rotation.

Packing gives ordinary planar inter-block links weight 4, ordinary nonplanar links weight 2, random/forced/data-only outcomes weight 0.5 divided among their outcomes, and event outcomes weight 0.25 divided among outcomes.  It prefers the requested side for ordinary cross-block compass links, then weighted Manhattan length plus a perimeter term, area, and aspect.  Cross-region directions remain soft preferences, not additional hard constraints.  Neither candidate is selected using final routed crossings, contact counts, or bend counts.  This is a finite heuristic, not an optimal planar layout solver or automatic quality selector.

Compact placement does not require new dependencies or alter source semantics.  It is a second candidate generator for human editing, not a replacement for reference-guided design, native-editor inspection, or evidence of reduced human editing time.

## Algorithm and reasoning boundary

1. Validate the normalized graph without modifying its exits, conditions, outcomes, or provenance.
2. Expand actual room outcomes and pair only unambiguous, genuinely reciprocal exit records.  Random and forced outcomes are not paired into ordinary bidirectional corridors.
3. Obtain a deterministic `neato` seed with `start=0`.
4. Within each region, treat non-listed cardinal exits as compass constraints.  Legacy placement collapses equal-axis groups, orders the resulting strict-axis DAGs using the seed as a preference, and packs components.  The opt-in compact strategy uses the bounded rank-reuse and packing procedure above instead.  Contradictory constraints or forced room coincidences are refusals with evidence, not invitations to invent a teleport.
5. Ask the same backend to route polylines through fixed room positions.  It may still produce crossings or routes through rooms; those are measured, not concealed.
6. Reserve ordinary corridor endpoints first, then spread crowded connections across twelve native non-corner docks.  Quarter-side docks use Trizbort's rectangular geometry, not equally spaced angular rays.  Add short endpoint bends on separate local lanes, leaving room centers and the backend's middle route intact.  If a route is too short for that local rewrite, retain its original docks and route, record `docking_note`, and let the normal metrics expose any remaining crowding.
7. Make one deterministic pass over exceptional endpoints, trying moves to unused docks and swaps within each room, capped at 256 trials for the entire map.  Keep ordinary endpoints and fan margins fixed, and rebuild trials from the preserved backend routes.  Accept only fewer crossing pairs, or fewer proper segment intersections on a pair-count tie, with no new measured collision, contact, or shared-segment finding.  This local refinement can leave crossings and local minima; it is not a convergence search.
8. Try one middle-span shortcut per non-loop route, in connection-ID order, capped at 256 candidates total.  Retain the first two and last two vertices exactly, preserving both complete endpoint-adjacent segments.  Accept only a shorter route with no extra bend, new protected finding or crossing pair, or increased proper intersections.  Reject chords that touch preview label backgrounds, enter room borders, or overlap retained endpoint segments.  There is no alternate-route search or simplification of self-loops.
9. Export Trizbort XML and an SVG preview from one geometry sidecar.  Reparse the XML to compare endpoint labels, one-way flow, actual outcome arcs, room IDs, and region references against the source graph.  Each room’s `region` must resolve to a declared name and match its source assignment (`Region1`, `Region2`, and so on, in source region array order).

The result is schematic.  Distances, scale, minimum area, and minimum crossings are not guaranteed.  Region membership informs packing and compass constraints; the prototype does not draw region enclosures or solve a global orthogonal-routing optimization problem.

**The LLM still owns semantics.**  It must determine whether an odd link is a true compass constraint, an explicitly listed exception, a conditional move, or a random/forced outcome.  Never revise those classifications just to improve a picture.  Gates, non-room outcomes such as death, and detailed conditions remain in the companion worksheet, source JSON, and Trizbort descriptions.

## Outputs and status

- `source.json`: exact input bytes.
- `layout.json`: derived centers, room sizes, routes, endpoint labels, numeric editor-ID mapping, source hash, and automatic/assisted provenance.  Compact output additionally includes `placement`, identifying `compact-v1`, block membership, separation and translation bounds, actual trials, fallback use, candidate scores, and the chosen packing.  `docking_refinement` records the trial limit, actual trials, accepted assignments, budget exhaustion, and before/after scores as `[crossing pairs, proper segment intersections]`.  These scores describe automatic docking before middle-span shortcuts and explicit assisted route overrides.  `route_simplification` records its separate trial cap, actual attempts, accepted routes, budget exhaustion, and before/after Euclidean length and noncollinear bend totals.  Its totals are also before explicit assisted overrides; use final geometry metrics for the final drawing.
- `map.trizbort`: editable map; arbitrary source IDs are preserved through the explicit numeric mapping.
- `map.svg`: **non-native** inspection preview, not evidence of Trizbort rendering.
- `WORKSHEET.md`: canonical semantic companion, generated from the unchanged source.
- `report.json`: topology comparison, geometry findings, versions, hashes, and limitations.
- `seed.dot`, `seed.json`, `routes.dot`, `routes.json`, and stderr files: retained backend evidence.

Exit 0 / `candidate` means the measured critical checks found no listed defect.  It does **not** mean visual or native acceptance.  Exit 1 / `needs-review` means a candidate exists but has measured room overlaps, route/room collisions, missing routes, label overlaps, direction violations, or topology differences.  Exit 2 / `refused` means the helper could not produce a supported candidate.  A refusal report is evidence, not an empty success.

Crossings, contacts, and shared route segments are reported separately even for a `candidate`; they require visual judgment.  Crossings are not implicit room junctions.  Abstract graph planarity is also reported, but a planar abstract graph can still have a poor drawing, and a nonplanar graph cannot acquire a crossing-free drawing merely by moving boxes.

Every outbound direction is labeled explicitly.  Custom direction vocabularies retain their supplied labels rather than being abbreviated by an accidentally matching built-in ID.  A one-way line has an arrow; an unambiguous paired return has its own destination-end label.  Dashed lines indicate exceptional behavior, but do not by themselves explain the gate.  Event markers `T1`, `T2`, and so on refer to transitions in source order and the worksheet.  A direction ID such as `@fall` can coexist with a transition ID of `fall`, but the audit refuses duplicate direction labels or labels that match an assigned event marker.  A case-insensitive `DARK` room flag produces a gray fill and the native darkness marker; gameplay implications must come from the recovered semantics.

## Inspect before accepting

Check the whole preview, then crowded sections at readable scale:

- all rooms and outcomes are present;
- ordinary compass directions are visually consistent;
- mismatched returns and UP/DOWN are explicit;
- labels, arrows, and routes are traceable;
- dark, transient, and unreachable status is not misleading;
- gate/event details can be found in the companion text.

Open the XML in the intended Trizbort version and inspect or export there before claiming native acceptance.  The format includes matching region element names and `Name` attributes; omitting the latter caused an earlier export's rooms to disappear in the native application.  The SVG cannot certify native font metrics, wrapping, label placement, or routing behavior.  Native endpoint text follows the adjacent segment, while the preview uses side-aware label boxes; native one-way markers also differ from the preview's endpoint arrowheads.  Dock coordinates and explicit vertices were source-checked against Trizbort 1.7.3, but still require native visual acceptance.

Direction-violation counts cover only declared same-region planar constraints; they do not certify the geometry of exceptional, cross-region, or event outcomes.  Geometry checks count room-pair overlaps, route/unrelated-room intersections, connection-pair crossings, contacts, and shared segments.  Label checks cover monospace SVG endpoint boxes, not native text metrics, all room text, or route/label clearance.  Curved self-loops are flattened with 16 segments per cubic piece.  The shortcut pass additionally guards its new chord against preview label backgrounds, but it does not repair or certify the rest of the drawing's route/label clearance.  Both existing endpoint segments are preserved because native label placement depends on them.  These scopes must accompany any quantitative result.

## Bounded assisted refinement

Preserve the automatic output first.  A separate adjustment file may contain only room centers and intermediate route points:

```json
{
  "rooms": {"A": {"x": 0, "y": 0}},
  "routes": {"c0": [[180, 80], [180, 160]]}
}
```

```bash
python3 scripts/map_layout.py MAP.json --adjustments ADJUSTMENTS.json --output NEW-ASSISTED-DIRECTORY
```

Room coordinates use the sidecar's drawing units, not the schema's integer regional coordinates.  Connection IDs come from the original automatic sidecar.  Route overrides contain intermediate points only; docks remain attached to their rooms.  Room changes that violate declared compass constraints are refused.  Source and adjustment hashes, the adjustment bytes, and `mode: "assisted"` distinguish the result from automatic output.  Geometry metrics still run after adjustment.

Limit a demonstration to one deliberate refinement unless further work is explicitly justified.  If the algorithm needs semantic exceptions, return to source analysis and record them as evidence-backed graph changes; that is not a geometry-only adjustment.

## Fair evaluation

Known examples are regression evidence only.  Freeze code, settings, and dependency versions before reading independent fixtures.  Preserve first-pass failures and refusals.  Report automatic results separately from any assisted revision; never present a tuned rerun as a first unseen success.

The bundled Gothmog map is an explicitly authorized **known topology regression** with reference coordinates removed.  See the adjacent asset provenance.  The eight independent synthetic fixtures are now packaged after the frozen evaluation as ordinary regression inputs, not permanently held-out tests.  Read [the unchanged first-pass evaluation](layout-evaluation.md): four measured candidates, two deficient drawings, and two correct contradiction refusals; the original known Gothmog automatic drawing was also needs-review.  The later [focused docking rerun](layout-docking-evaluation.md), [crossing-aware endpoint refinement](layout-crossing-evaluation.md), and [guarded route shortening](layout-shortcut-evaluation.md) record improvements on those now-disclosed inputs, not new blind-test success.  The subsequent [compact-placement comparison](layout-compact-evaluation.md) adds two independently prepared medium transfer cases evaluated after code freeze; those fixtures are now ordinary disclosed regressions.  These limits are part of the capability, not evidence to discard.

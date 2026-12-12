# Focused docking improvement

Separating crowded endpoints makes exit labels readable without moving rooms or changing the semantic graph.  This bounded follow-up improves docking, not overall layout quality or crossing minimization.

## Method

The original frozen [first-pass evaluation](layout-evaluation.md) remains unchanged.  Its eight synthetic inputs are now disclosed regression cases; the Gothmog topology was already known.  These results are **not another held-out test**.

One implementation round added native rectangular quarter-side docks, a deterministic allocator using twelve non-corner positions, and short endpoint fan-out bends.  One corrective round separated local lanes and made a short route decline only its local rewrite rather than refuse the map.  No room compaction, new backend, dependency installation, topology edit, or further tuning followed.

Ordinary corridors retain endpoint priority.  Explicit direction labels remain authoritative when an exceptional exit uses a geometrically different side.  Local lanes extend 24 through 46 drawing units from a room.  Excessive degree or long labels can still crowd; metrics and inspection remain required.

## Final results

| Input | Label-pair overlaps, original to final | Route crossings, original to final | Final classification |
|---|---:|---:|---|
| Synthetic 01 | 0 to 0 | 0 to 0 | candidate |
| Synthetic 02 | 0 to 0 | 0 to 0 | candidate |
| Synthetic 03 | 3 to 0 | 4 to 10 | candidate |
| Synthetic 04 | 0 to 0 | 0 to 0 | candidate |
| Synthetic 05 | 0 to 0 | 0 to 0 | candidate |
| Synthetic 06 | 4 to 0 | 3 to 3 | candidate |
| Synthetic 07 | not drawn | not drawn | unchanged contradiction refusal |
| Synthetic 08 | not drawn | not drawn | unchanged forced-collision refusal |
| Known Gothmog topology | 25 to 0 | 51 to 56 | candidate |

Across all seven drawn outputs:

- Source copies, room positions, room sizes, labels, and semantic connection records are unchanged.
- Exported topology comparisons pass, including all 202 expected room-to-room arcs in the known input.  That count includes explicit event outcomes, not only directional exits.
- No measured room overlaps, route/unrelated-room intersections, missing routes, label/room overlaps, or declared compass violations occur.
- Final shared-route-segment counts are zero.  Synthetic 03 retains one route contact; the other six outputs have none.
- All four originally unproblematic synthetic drawings retain their zero-defect measured results.

**The trade-off is real:** synthetic 03 gains six crossing pairs, and the known map gains five.  Removing shared anchors and overlapping labels does not optimize the full drawing.  The known map remains sparse and crossing-heavy; neither `candidate` nor zero label-pair overlaps means polished, native-accepted, or universally readable.

## Validation and limits

All **28 tests** pass: the 19 existing tests are unchanged, and nine docking cases are additive.  Negative controls still expose crowded labels and topology/region corruption.  A read-only review found a short-route failure in the local helper; a regression now verifies that it retains the original route and reports remaining crowding instead of aborting.  The final code and both rerun outputs were retained separately.

The previously crowded previews were inspected before and after, including the known map's random-transport room.  Labels are separated, but short local bends and crossing clusters still need judgment.  Previews were rendered with existing librsvg, not native Trizbort.

Native rectangular dock coordinates and explicit-point behavior were source-checked against Trizbort 1.7.3, commit `9857a617b9316bd8d2efcd80faffcd5b864ba7bb`.  See [rectangular ports](https://github.com/JasonLautzenheiser/trizbort/blob/9857a617b9316bd8d2efcd80faffcd5b864ba7bb/Domain/Misc/Rect.cs#L78-L164) and [connection text/segments](https://github.com/JasonLautzenheiser/trizbort/blob/9857a617b9316bd8d2efcd80faffcd5b864ba7bb/Domain/Elements/Connection.cs#L608-L727).  Native endpoint text follows adjacent segments, and native one-way indicators differ from SVG arrowheads.  **Native visual acceptance remains unverified.**

Label measurements still cover only the preview's monospace endpoint boxes, not native font metrics or route/label clearance.  Crossing counts are connection-pair counts.  These scoped results support an LLM-assisted candidate generator, not an unsupervised adventure-map designer.

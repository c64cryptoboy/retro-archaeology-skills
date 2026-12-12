# Compact placement: useful option, mixed readability

Reusing independent rows and columns and placing local structures near their entrances can reduce the human rearrangement needed for an editable draft.  The first transfer evidence supports offering this as a second candidate, **not replacing the default or claiming handcrafted quality**.

## Scope and fairness

The implementation adds opt-in `--placement compact`; `legacy` remains the default.  It preserves the semantic graph and hard same-region compass constraints, reuses the existing routing/export checks, and uses no new dependencies or title-specific IDs or coordinates.  See [the algorithm and usage](automatic-layout.md#experimental-compact-placement).

The familiar Gothmog map informed the design discussion.  Its automatic input has no positions; it is explicitly a known regression, not independent evidence.  The eight earlier synthetics are also disclosed regressions.  A separate worker prepared two original medium-sized, position-free maps without reading the product implementation or Gothmog material.  The parent froze the product before opening those inputs or their expectation notes.  One paired legacy/compact first pass followed, with no product tuning after disclosure.  The [two transfer inputs](../assets/layout/compact-transfer/README.md) are now disclosed regression fixtures.

## First-pass results

Footprint is the enclosing rectangle of room boxes, not the complete routed canvas.  Route length is the sum of drawn polyline lengths.  Numbers below compare legacy to compact.

| Input | Room-footprint reduction | Route-length reduction | Crossing pairs | Route contacts | Bends |
|---|---:|---:|---:|---:|---:|
| New case A, 26 rooms / 68 directed arcs | 4.5% | 41.5% | 16 to 4 | 1 to 0 | 209 to 35 |
| New case B, 29 rooms / 72 directed arcs | 40.9% | 24.9% | 7 to 5 | 0 to 0 | 111 to 77 |
| Known Gothmog, 78 rooms / 202 actual arcs | 75.6% | 57.4% | 47 to 60 | 0 to 13 | 386 to 825 |
| Synthetic 03 | 46.2% | 51.9% | 7 to 4 | 1 to 4 | 90 to 166 |
| Synthetic 04 | 54.3% | 0% | 0 to 0 | 0 to 0 | 0 to 0 |
| Synthetic 06 | 88.0% | 38.8% | 3 to 3 | 0 to 0 | 24 to 171 |

Synthetic 01, 02, and 05 are unchanged on these measures.  Synthetic 07 and 08 retain their intended contradiction and forced-coincidence refusals.  Gothmog also gains **two shared route segments**, versus zero before; all other drawn cases retain zero.  Case A's eight wrong-side cross-region cardinal exit records become zero, and case B's four nonaligned cross-region records become zero.  These cross-region observations are supplementary, not hard-constraint guarantees.

All 18 drawn variants retain exact input bytes, room IDs/text, semantic connection records, and passing XML topology audits.  All have zero measured room overlaps, route/room intersections, missing routes, endpoint-label/room overlaps, endpoint-label pair overlaps, and declared direction violations.  Both strategies preserve the same source semantics; placements and routes intentionally differ.  The retained earlier legacy layouts, metrics, and statuses reproduce exactly for the nine known inputs.

Those passing checks do not cancel the contact, shared-route, bend, or crossing regressions.  `candidate` means the listed critical checks passed, **not that the map is attractive or accepted**.

## Visual judgment and lessons

Before/after overviews were inspected for both unfamiliar cases, synthetic 03 and 06, and Gothmog, with additional Gothmog woods and dungeon crops.  The medium cases have more coherent groups and shorter inter-group connectors.  Gothmog uses much less empty space, but some groups and exceptional routes become tangled; it remains materially below the handcrafted reference.  Synthetic 06 becomes an excessively narrow stack with many bends.  Compactness is not a sufficient readability objective.

The reusable lessons are:

- Do not allocate a different coordinate to every unrelated axis class; reuse rows and columns where constraints allow it.
- Form local compass structures before packing the whole map, and use actual connections when positioning them.
- Weight routine travel more strongly than exceptional transport without changing either's meaning.
- Judge routed crossings, contacts, detours, and regional coherence after placement, not footprint alone.
- Offer alternatives for human editing when evidence shows trade-offs; do not silently select the smaller map.

A remaining limitation is structural: this heuristic's packing score does not include routed crossings or bend costs, and hard-component boundaries need not match the regions a human would keep together.  Documenting that limitation is not authorization for another optimization round.

## Tests, runtime, and evidence limits

All **53 tests** pass: 43 prior tests are unchanged, and ten compact-placement tests are additive.  A focused independent review found no actionable findings and independently ran the ten new tests before transfer disclosure.

Observed single-run command times were 0.43 to 0.28 seconds for case A, 0.46 to 0.37 seconds for case B, and 4.69 to 4.79 seconds for Gothmog.  Synthetic 03 increased from 0.44 to 0.74 seconds, and synthetic 06 from 0.20 to 0.70 seconds.  These are not controlled performance benchmarks.  Recorded environment: Graphviz 2.43.0 and NetworkX 3.6.1.

An independent footprint audit corrected a private reporting helper's top-left interpretation to the actual center-coordinate rectangle convention.  With the uniform room sizes used here, both methods give identical extents.  All 18 reported footprints and the original summary remain unchanged; a mixed-size control distinguishes the corrected formula.  No layout rerun, altered gate, or result substitution was involved.

Previews are SVG/librsvg, not native Trizbort.  Native typography and arrow placement remain unverified, the geometry label checks do not certify every route/text clearance, and no human editing-time study was performed.  Two unseen synthetic successes support limited transfer, not general success across adventure games.

**Decision:** retain compact placement as an experimental opt-in, preserve the legacy default and all first-pass evidence, deliver both versions, and stop this increment.

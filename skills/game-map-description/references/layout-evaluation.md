# First frozen layout evaluation

The prototype can automate straightforward adventure-map drafts while preserving directed movement, but these results do not support unattended production of readable complex maps.  Its useful boundary is an auditable first draft followed by visual review, not a replacement for semantic analysis or human judgment.

## Evidence boundary

Eight original synthetic inputs were independently authored from the schema and validator without reading the implementation, its tests, or known example maps.  The implementation author froze the code before opening the fixture directory.  Each input received exactly one automatic invocation with the same settings; there were no seed searches, retries, fixture edits, or post-disclosure product changes.  A separate known Gothmog regression was also run.  Full local commands, stdout, stderr, backend data, artifacts, and input identities were preserved.

The synthetic inputs, mathematical expectations, input hashes, and portable first-pass measurements are now [bundled regressions](../assets/layout/synthetic/README.md).  Once disclosed, they are no longer held-out for subsequent improvements.  Neither this package nor the historical score asserts broad performance across real games.  A separate read-only review confirmed the scoped results and saved-artifact identities without rerunning the backend.  Hashes establish artifact integrity; the pre-disclosure access boundary is recorded process provenance, not something a hash can prove.  The runner records observations rather than asserting agreement with every oracle field, so successful runner completion alone is not an acceptance verdict.

Frozen environment: Python 3.12.3, Graphviz neato 2.43.0, NetworkX 3.6.1, deterministic `start=0`, 30 seconds per backend invocation, and an outer 90-second process safety limit.  Existing librsvg 2.58.0 rendered the SVG previews for visual inspection; it is not a layout dependency or a native Trizbort renderer.  The 19 development tests passed before freeze.  A bounded independent pre-freeze code review found a custom-direction-label defect; it was repaired with a rejection control before these inputs were opened.

Frozen implementation SHA-256 values:

| File | SHA-256 |
| --- | --- |
| `scripts/map_layout.py` | `7d2c24440efd93fda15a69a0dbda4c70dcde130437df9bfa3eafb3b6e6bd5aad` |
| `scripts/map_geometry.py` | `438661a8ccb5aab34cfe610f6f2caf3a53df28d0e22b01ab7fe7e310905bac64` |
| `scripts/trizbort_export.py` | `5067735211c43da97a6ed544c8d887e3f5932d87dce8c4dd091ccf9eafd4aa75` |
| `scripts/map_description.py` | `a4720dfde13009e29edc1e56cd193c145200462893e2ed4e18b29d675cb086af` |

## First-pass results

All eight input copies were byte-identical to their sources.  Every produced map retained all expected expanded direction/event arcs in reparsed XML, with no missing or extra rooms or arcs.  Full conditions and non-room outcomes remain in the exact source and companion worksheet; the drawing alone is not a complete gameplay specification.

| Input | Main challenge | Result | Compass constraints checked | Crossing pairs | Endpoint-label overlap pairs |
| --- | --- | --- | ---: | ---: | ---: |
| 01 | Reciprocal grid | candidate | 14 | 0 | 0 |
| 02 | One-way and mismatched returns | candidate | 6 | 0 | 0 |
| 03 | Vertical, random, event, and cross-region links | needs-review | 4 | 4 | 3 |
| 04 | Disconnected regions and isolated room | candidate | 7 | 0 | 0 |
| 05 | Long, nearly identical, and Unicode labels | candidate | 9 | 0 | 0 |
| 06 | Abstract nonplanar K3,3 graph | needs-review | 0 | 3 | 4 |
| 07 | EAST strict-order cycle | refused accurately | not placed | not applicable | not applicable |
| 08 | Forced coincidence of distinct rooms | refused accurately | not placed | not applicable | not applicable |

For all six produced synthetic maps: zero room overlaps, route/unrelated-room intersections, missing routes, endpoint-label/room overlaps, and declared compass violations.  An independent coordinate check realized all 40 eligible compass records across those outputs, agreeing with the manifest counts.  Input 06 has no compass constraints, so its zero violations is vacuous, not a compass-layout achievement.  Input 03 also has one route contact.  No produced synthetic map has a measured shared route segment.

This is **four measured candidates, two deficient drawings, and two correct refusals**, not eight successful maps.  The two contradictory cases require at least one explicit semantic-layout exception to become geometrically feasible; the prototype deliberately refuses rather than inventing that exception.  Input 06 is correctly classified as abstractly nonplanar.  Its unavoidable crossing requirement does not excuse its overlapping labels.

## Visual observations

All six synthetic previews were inspected.  The grid and asymmetric examples are traceable; one-way arrows and the mismatched EAST/IN return remain distinct.  The long labels are fully wrapped rather than truncated, including the final A/B character that distinguishes the two shared-prefix names.  The disconnected map retains its isolated room, but uses generous whitespace and does not display region names or enclosures; membership remains in the semantic companion and XML region references.

The two needs-review previews visibly confirm crowded endpoint labels.  Input 03 superimposes different labels near the same dock, making movement harder to read despite correct stored semantics.  The nonplanar example has similar crowding.  These are genuine presentation defects, not just conservative numerical warnings.

## Known Gothmog regression, separately

The coordinate-free known map has 78 rooms, 193 exit slots, and 202 expanded room-to-room arcs.  That total comprises the previously audited 198 movement outcomes plus four separately represented event outcomes; it is not a changed room graph or a blind test.

The automatic result preserves all 202 arcs and satisfies all 177 declared compass constraints.  It has zero room overlaps and route/unrelated-room intersections, but **51 crossing pairs and 25 endpoint-label overlap pairs**, and is honestly classified `needs-review`.  The 10,724 by 5,570 SVG canvas is sparse, with long connectors and a crowded random-exit fan.  Whole-map and readable-detail inspection confirms that it is not a replacement for the separately prepared reference-guided map.

## What this establishes, and what remains open

- Automatic geometry is useful for simple drafts, and semantic errors need not be hidden to obtain a picture.
- Complex exceptional links need better dock/label placement and visual refinement.  Compaction also remains weak on the larger known graph.
- The assisted-adjustment interface is implemented and covered by development tests, but **this evaluation contains no post-disclosure assisted refinement**.  It does not prove how reliably an LLM can repair arbitrary difficult outputs.  No extra tuning campaign was started to turn these failures into a success story.
- Candidate status is not visual or native acceptance.  Native Trizbort opening, font metrics, and rendered appearance remain unverified.
- Counts use the scopes documented in [the layout guide](automatic-layout.md): connection-pair crossings, SVG monospace endpoint boxes, and declared same-region planar constraints.  They do not measure all text collisions, route/label clearance, optimality, or gameplay reachability.

Keep the first-pass evidence when improving the tool.  Any future tuned rerun should report its revision and be labeled regression or assisted evidence, not a new held-out success.

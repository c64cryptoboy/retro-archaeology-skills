# Guarded route shortening

A small post-routing pass removes avoidable detours without moving rooms or changing movement semantics.  It visibly straightens two swamp event routes, but does not solve the large map's sparse overall layout.

## Scope and method

This follows [crossing-aware docking](layout-crossing-evaluation.md).  All eight synthetic inputs and the known Gothmog topology are disclosed regressions, not new blind tests.  Earlier results remain unchanged.

After docking refinement and before optional assisted overrides, the tool tries one four-vertex shortcut per eligible non-loop connection, in stable ID order.  It retains the first two and last two vertices exactly, preserving both complete endpoint segments.  A map has at most **256 trials**, with no alternate-route search or self-loop simplification.

An accepted candidate must reduce Euclidean route length without increasing bends.  It cannot introduce new protected findings or crossing pairs, increase proper segment intersections, touch preview label backgrounds, enter room borders, or overlap its retained endpoint segments.  Rooms, docks, labels, semantic records, and backend choices remain fixed.  The pass is deliberately conservative rather than a global path planner.

## Results

Lengths below are sums in layout-coordinate units, not pixels at a particular export scale.  Bends count noncollinear turns rather than retained collinear vertices.

| Input | Accepted routes / trials | Total length, before to after | Bends, before to after |
|---|---:|---:|---:|
| Synthetic 01, 02, 04, and 05 | 0 / 0 each | unchanged | 0 to 0 each |
| Synthetic 03 | 2 / 8 | 6466.32 to 6374.18 | 93 to 90 |
| Synthetic 06 | 3 / 7 | 6068.14 to 5798.24 | 30 to 24 |
| Synthetic 07 and 08 | unchanged intended refusals | not drawn | not drawn |
| Known Gothmog | 2 / 19 | 97641.34 to 97458.57 | 402 to 386 |

Gothmog's two accepted routes are the conditional event returns **49 to 46** and **50 to 47**.  Each becomes a straight 96-unit path, down from approximately 187.24 and 187.54 units, removing seven and nine bends respectively.  This is a substantial local simplification, but only about **0.19%** of the full drawing's route length.

Crossing-pair and proper-intersection counts remain unchanged: synthetic 03 retains 7/7, synthetic 06 retains 3/3, and Gothmog retains 47/48.  The other drawn cases retain zero.  All previous room, route, label, contact, shared-segment, missing-route, and compass checks remain non-regressing.  Room geometry, complete endpoint segments, semantic connections, labels, and source bytes match the preceding inputs and outputs.  Topology checks pass, including all **202 explicit room-to-room arcs** in the known input, which includes event outcomes as well as directional exits.

Preview route/label-background contact pairs were compared as an additional no-new-pairs gate.  They remain unchanged, **not zero**: for example, the known map has 205, including expected contact with labels on their own routes.  This is not a clean-label-clearance claim or a native typography check.

## Validation and cost

All **43 tests** pass: 35 existing tests are unchanged, and eight additive cases cover the shortcut pass.  An independent read-only reviewer reran the eight additive tests and found no actionable correctness or invariant issue.  No corrective product pass was needed.

The known-map command took approximately **4.52 seconds**, versus **4.28 seconds** in the preceding retained run.  Synthetic 03 took 0.43 seconds versus 0.34 seconds; synthetic 06 took 0.20 seconds versus 0.17 seconds.  These are single-run observations, not a controlled benchmark or a general performance guarantee.  No case exhausted the shortcut trial cap.

## Reusable lessons

- Separate semantic truth, geometric representation, preview appearance, and native-editor acceptance.  A pass in one layer does not establish the others.
- Refine in stages with explicit invariants: placement, endpoint spacing, crossing reduction, and then route shortening.  Later passes must preserve earlier gains rather than optimize one aggregate score at their expense.
- Protect complete endpoint segments, not just attachment points, when the target editor derives label positions from adjacent geometry.
- Require measurable improvement and visual inspection together.  Report local gains separately from whole-map quality and runtime cost.
- Keep disclosed examples as regression cases.  Reusable implementation is not proof of effectiveness on unseen games; a later generalization claim needs separate unfamiliar inputs.

These lessons are embodied in shared helpers, tests, provenance, and this workflow.  They do not require title-specific room IDs or special cases in the public implementation.

## Visual result and limits

Before/after previews were inspected for both changed synthetic cases and the known map's swamp region, followed by a whole-map overview.  The two swamp event arrows are visibly straighter, and the selected synthetic links lose unnecessary kinks.  Labels remain fixed.  Other crowded connectors, crossings, long routes, and large empty areas remain.

The images come from SVG and librsvg, **not native Trizbort**.  Native opening, text placement, arrows, and visual acceptance remain unverified.  Preserving the endpoint segments protects the known label-placement dependency but does not prove native behavior.  This increment is a bounded local improvement, not an optimal planar layout, a polished complete map, or a reason to replace the human/reference-guided layout.

No dependency installation, native execution, publication, new layout backend, room compaction, or semantic rewrite occurred.  Further work requires a separately chosen scope rather than an automatic tuning loop.

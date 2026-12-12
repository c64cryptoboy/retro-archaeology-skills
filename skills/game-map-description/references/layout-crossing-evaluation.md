# Crossing-aware endpoint refinement

A bounded endpoint reassignment pass removes some routing crossings without giving back the earlier label separation or moving any rooms.  It improves the candidate generator, not global layout quality or native Trizbort acceptance.

## Method and scope

This follows the [focused docking improvement](layout-docking-evaluation.md).  The eight synthetic cases and known Gothmog topology are already disclosed regressions, not new held-out tests.  The [original frozen evaluation](layout-evaluation.md) and both earlier docking runs remain unchanged.

One implementation round added a deterministic local pass over exceptional connection endpoints.  It tries moves to unused docks and swaps within a room, with **at most 256 trials for the whole map**.  Ordinary endpoints, room geometry, semantic records, labels, fan margins, and backend middle routes stay fixed.  Trials rebuild from the preserved backend route rather than accumulating prior detours.

A trial is accepted only if it lowers crossing-pair count, or lowers proper segment intersections on a pair-count tie.  It must introduce no new measured room/route or label collision, route contact, or shared segment.  Those are finding-set checks, not merely a total-count allowance.  This is one finite pass, not a convergence search, a new backend, or a global compactor.

## Results against the preceding docking version

| Input | Crossing pairs, before to after | Proper segment intersections, before to after | Trials | Accepted assignments |
|---|---:|---:|---:|---:|
| Synthetic 01, 02, 04, and 05 | 0 to 0 each | 0 to 0 each | 0 each | 0 each |
| Synthetic 03 | 10 to 7 | 12 to 7 | 150 | 4 |
| Synthetic 06 | 3 to 3 | 3 to 3 | 66 | 0 |
| Synthetic 07 and 08 | not drawn | not drawn | not applicable | unchanged intended refusals |
| Known Gothmog topology | 56 to 47 | 66 to 48 | 256 | 11 |

Gothmog reached the declared trial limit; there was no extended search or second tuning round.  Synthetic 03 still has more crossing pairs than the original pre-docking drawing's four, while Gothmog now has fewer than that drawing's 51.  The earlier label improvements remain intact.

All seven drawn cases preserve exact source bytes, room geometry, labels, and semantic connection records.  Exported topology checks pass, including all **202 explicit room-to-room arcs** in the known input.  That count includes event outcomes as well as directional exits.

All seven retain zero measured room overlaps, route/unrelated-room intersections, missing routes, label/room overlaps, label-pair overlaps, shared route segments, and declared compass violations.  Synthetic 03 retains its one existing route contact; the other six retain zero.  The original contradiction and forced-collision refusals remain refusals.

## Cost, validation, and judgment

All **35 tests** pass: 28 existing tests remain unchanged, and seven refinement cases are additive.  A focused independent read-only review found no actionable correctness or invariant issue.  It independently reran the seven new tests and checked a reproduction reducing the score from `[1, 1]` to `[0, 0]` without new protected findings.

The known-map command took approximately **4.28 seconds**, versus **1.09 seconds** in the retained preceding run.  Synthetic 03 took 0.34 seconds versus 0.14 seconds; synthetic 06 took 0.17 seconds versus 0.13 seconds.  These are observed single-run elapsed times, not a controlled benchmark or a general performance guarantee.  The finite trial budget bounds this additional search work.

Before/after previews were inspected for synthetic 03 and the known map's random-transport, pit, and swamp connections, with additional close-ups around rooms 40, 41, and 44 and a whole-map overview.  The swamp's event routes no longer weave across their parallel ordinary corridors, and some local fan-out crossings are removed.  Other routes remain tightly spaced, bends can take long detours around boxes, and the large automatic map is still sparse and crossing-heavy.  Lower counts do not establish a polished or uniformly more readable drawing.

The previews use SVG and existing librsvg, **not native Trizbort**.  Native text, arrows, and typography remain unverified; route/label clearance is not part of the measured label-box checks.  The explicit movement labels remain authoritative even when an exceptional exit uses another side of its room.  No installation, semantic change, native execution, or publication was part of this increment.

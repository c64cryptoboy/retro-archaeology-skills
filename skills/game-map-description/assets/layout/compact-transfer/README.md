# Disclosed compact-placement transfer fixtures

These two original synthetic maps permit repeatable checks on medium-sized regional placement without relying on a published game.  They are **ordinary regression inputs now**, not permanently held-out tests.

A separate worker prepared the position-free inputs using only the schema, canonical validator, and a small existing example.  It did not inspect the layout implementation, run a layout backend, or read the Gothmog reference.  The implementing parent first opened them after the compact-placement code freeze.  Their first paired legacy/compact evaluation is recorded in [the compact-placement report](../../../references/layout-compact-evaluation.md).  Future tuning on these inputs is not new blind evidence.

- `case-a.json`: 26 rooms, four local regions, and 68 explicit directed arcs.
- `case-b.json`: 29 rooms, three local regions, and 72 explicit directed arcs, including unequal-length sides that require nonuniform compass spans.
- Both include ordinary inter-region links, reciprocal stairs, a one-way nonplanar passage, and a one-way cardinal edge.  No positions, routes, private coordinate hints, random outcomes, or transitions are supplied.
- `SHA256SUMS`: byte identities of the inputs and license.
- `LICENSE.txt`: original synthetic material dedicated under CC0-1.0.

Separate private feasibility witnesses and raw preparation/evaluation evidence remain outside this package; they are not solver inputs or dependencies.  Public input bytes match the evaluated originals exactly.  No title-specific source or artifacts are included here.

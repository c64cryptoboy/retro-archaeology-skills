# Disclosed synthetic layout regressions

These eight small original maps make both successes and failures reproducible without game files or a private harness.  They were independently prepared from the schema and validator, without access to the layout implementation, its tests, or known example maps.  Every input has opaque room IDs, shuffled records, no coordinates, and AUTO exit placement requests.

The implementation was frozen before its author opened these inputs.  The first run is recorded in `first-pass-results.json` and [the evaluation report](../../../references/layout-evaluation.md).  **They are now disclosed regression fixtures, not held-out inputs for future work.**  Preserve the failures when improving the implementation; a tuned rerun is a new result.

- `inputs/01.json` through `inputs/08.json`: exact evaluated bytes.
- `manifest.json`: independent mathematical expectations, definitions, and proof notes.  This is an evaluation oracle, never a layout input.
- `SHA256SUMS`: input inventory, using paths relative to this directory.
- `first-pass-results.json`: portable results, including refusal reasons and known Gothmog results reported separately.

From the skill directory, with the existing dependencies described in [the layout guide](../../../references/automatic-layout.md):

```bash
python3 scripts/map_layout.py assets/layout/synthetic/inputs/01.json --output NEW-OUTPUT-01
```

Choose a new output directory for every run.  Exit 0 means candidate, exit 1 means a produced map needs review, and exit 2 means refused.  A harness must retain all three, rather than stop after the first nonzero result or treat every nonzero result as an implementation crash.

The two contradictory maps cannot satisfy every compass constraint without coincident rooms or a strict-order cycle.  A faithful refusal is expected behavior, not a completed drawing.  The abstract K3,3 graph cannot be drawn with every edge crossing-free.  Label overlap and routing quality remain separate questions from graph nonplanarity.

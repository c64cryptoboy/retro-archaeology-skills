# Layout examples and provenance

`gothmogs-lair-known.json` is a known, previously analyzed topology regression for the original C64 edition of **Gothmog's Lair**, not unseen evidence.  The graph retains 78 occupied rooms, 193 exit slots, and four additional room-to-room event outcomes.  Expanding random destinations yields 202 directed room-to-room arcs in total.  Unreachable and transient rooms are explained in its scope instead of being invented as ordinary destinations.

The map data was explicitly approved for inclusion with this skill.  It derives from the game's D1 room table and BASIC transition handlers; source artifact hashes are retained in `sources`.  It contains no game executable, source listing, disk image, or personal map drawing.  The original game's licensing has not been established, so this data inclusion does not imply that the game or its other assets are openly licensed.

All 78 positions from a prior reference-guided drawing were removed before automatic-layout testing.  Exit records, transitions, room flags, and source-backed layout exceptions were unchanged.  That preprocessing makes the file useful for automatic regression, but does not turn a known graph into a held-out evaluation.

Run from the skill directory:

```bash
python3 scripts/map_layout.py assets/layout/gothmogs-lair-known.json --output NEW-GOTHMOG-OUTPUT
```

See [the layout guide](../../references/automatic-layout.md) for dependencies, candidate/refusal meanings, separate assisted adjustments, and native-editor limitations.

The [eight synthetic inputs](synthetic/README.md) were held out until the implementation freeze and are now disclosed regressions.  Their exact input hashes, mathematical expectations, and first-pass results include failures and refusals.  Read [the evaluation report](../../references/layout-evaluation.md) before treating automatic output as ready to use.

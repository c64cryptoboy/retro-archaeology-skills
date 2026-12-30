# Performance MIDI to reading score

Use `midi_score.py` when you have timed note gates **and evidence for a written grid**.  Keep the input SMF as the performance master.  The outputs are editable LilyPond source (`score.ly`), uncompressed MusicXML 4.0 (`score.musicxml`), and a gate ledger; the optional engraver produces a PDF and a deliberately simplified MIDI of what was printed.  Do not substitute that MIDI for the input.

## Run the authored example

From this folder, with Python 3 and `mido==1.3.3`:

```sh
python midi_score.py fixture/performance.mid fixture/plan.json out
lilypond -dno-point-and-click -o out/score out/score.ly
python check_render.py out/score.midi fixture/expected.csv 64
python check_musicxml.py out/score.musicxml fixture/expected.csv 32 32
python test_musicxml.py -v
python check_fixture.py
```

`check_fixture.py` uses a system LilyPond or the isolated PyPI `lilypond==2.24.3` binary wheel.  For example, create a temporary venv and install `mido==1.3.3 lilypond==2.24.3` there.  No engraver or external importer is needed to emit `.ly` or `.musicxml`, or to run `test_musicxml.py`.  The included two-bar `fixture/` was authored for this test, including its hand-written gate oracle.  `fixture/make_example.py` recreates its SMF.  Its off-grid held note survives a barline as one attack, its two adjacent middle Cs remain two attacks, and the second staff starts and finishes with rests.  The negative shortens only the first C and replaces the missing duration with silence.  Both scores compile; only the correct one matches the expected releases.

To call the same exporter from Python, start in the **skill directory**, one level above this folder:

```python
from notation.midi_score import engrave

engrave("notation/fixture/performance.mid", "notation/fixture/plan.json", "score-out")
```

This writes `gates.csv`, `score.ly`, and `score.musicxml` to `score-out`.  Use a fresh output directory.

## Credit the selected subtune

Look up the exact collection path and **one-based song number** before printing credits.  In HVSC STIL, a numbered section’s `TITLE` and `ARTIST` may identify a covered recording; they do not establish the C64 arranger or transcriber.  Keep the SID header’s file-level author separate from STIL’s subtune `NAME` and `AUTHOR`.  If the selected song has no specific credit, use the file title and song number.  Do not borrow the next song’s title, or silently label a catalog identification as verified authorship.

## Supply an evidence-backed plan

- `anchors`: ordered `[absolute SMF tick, written 32nd-note index]` pairs, from `[0,0]` through the loop end, including final silence.  Two knots suffice for a uniform tempo/grid.  Use additional knots at documented clock changes or deviations you intend to normalize.  Between knots, snap **both endpoints** to the nearest integer unit, allowing only `tolerance_ticks` of performance error.  Collapsed or overlapping notes are refused.  This is not a tempo, key, or meter detector.
- `quarter_bpm` is the editorial quarter-note tempo, either a decimal string or an exact rational string.  `bars_32nds` partitions the full written duration into explicit measure lengths; no source time or key signature is inferred.  `title`, `subtitle`, optional `legend`, and optional `page_turn_after` (one-based bars) control presentation.  Printed spelling uses sharps.  Match the score tempo to a recurring pulse, not automatically to an SMF's transport quarter.
- Optional `time_signature: [4, 4]` supplies a nominal meter for MusicXML, for example with `bars_32nds: [8, 32, 24]` for a pickup, full bar, and short ending.  Positive integer beats and denominators 1, 2, 4, 8, 16, or 32 are supported; no bar may exceed that capacity.  Short bars are marked `implicit="yes"` without padding or dropping time, and retain the ledger's one-based bar numbers.  Without this field, each distinct bar length gets an exact capacity label, preferring quarter, eighth, sixteenth, then thirty-second units: 32 becomes 4/4, and 24 becomes 3/4.  This does not infer compound grouping, such as 6/8.  LilyPond retains its existing hidden time signatures and exact `measureLength` settings.
- `voices` lists note-bearing SMF track names in top-to-bottom staff order, exactly once each.  Supply `track`, `label`, `short`, and optionally `clef` (`treble`, `treble_8`, or `bass`).  A single noise lane may use `drum: "sn"` with GM key 38 as an explicit unpitched proxy.  Reattacks stay distinct; a single held gate split across notation values or bars is tied.  Gaps, including leading and trailing silence, become rests.
- `mark_wheel_span` optionally marks a gate with `*` if its maximum minus minimum wheel value reaches the supplied raw 14-bit unit threshold.  Derive this from the input bend range, and supply your own legend.  Start, extrema, and in-gate write count are recorded in `gates.csv`.  The exact contour, stationary detuning, expression, patches, and synthesis belong to the input MIDI, not the printed note.  Repeated marks are not new notes.
- Before choosing a straight grid, test the shortest group against the written score or tracker row boundaries.  Three evenly spaced attacks inside a beat can still total one correct beat after a bad snap: nearest straight sixteenths turn those thirds into a short, long, short pattern.  Compare the interior attacks and releases, not just the note count and barline.  Keep the performance MIDI unchanged and mark any unresolved tuplet for the editor.
- Scope: synchronous, PPQ-timed MIDI, with explicitly paired note gates, one channel per note track, distinct names, and no polyphony within a track.  Use separate tracks for simultaneous voices.  This is gate-duration notation, not pedal/acoustic sustain transcription, chords, tuplets, automatic voice separation, or unrestricted DAW import.  Tempo changes and controllers are not automatically interpreted as source notation.

## Edit the MusicXML in Sibelius

Open or import `out/score.musicxml` as MusicXML in Sibelius, then save an editable native score.  The file is standard `score-partwise`, not compressed MXL or MIDI disguised as notation.  It contains one named part per staff in plan order, abbreviations, the selected clefs, explicit note/rest durations, both playback and notation ties, meter, and quarter-note metronome/playback tempo.  Rational tempos are written as decimals with up to 24 significant digits for compatibility with libxml2's MusicXML schema validator.  Page-turn requests become new-page hints; importers control final layout.

Both outputs use the **same snapped gates and rhythmic segments**.  Leading, interior, full-measure, and trailing rests remain explicit, including partial measures.  Held gates tie across values and barlines; adjacent same-key attacks do not tie.  Sharp spelling and sounding MIDI pitches are retained: `treble_8` uses an octave-down G clef without a second playback transposition.  The editorial snare proxy is unpitched with an x notehead, one-line percussion staff, and GM key 38 (MusicXML's one-based `midi-unpitched` value 39).  The optional bend `*` and legend remain editorial text, not a new attack or a reconstructed bend contour.

`check_musicxml.py` independently reads the emitted XML, checks durations against note types, measure capacities, rest coverage, part references, and matching visual/playback ties, then reconstructs gates against the hand-authored CSV.  The CSV must account for every staff across the whole score, not in every measure.  Each snare note must have exactly one `<instrument>` element.  Its ID must match exactly one `score-instrument` and one `midi-instrument` in its own part.  The checker does not import the exporter's tables or trust `gates.csv`.  `test_musicxml.py` adds pickup, short-ending, changing-meter, octave-clef, rational-tempo, escaped-text, full-rest-bar, and percussion variants of the original example.  Negative controls shorten a release while filling the gap with a rest, join reattacks, break ties, or corrupt duration, meter coverage, tempo, pitch, and part/proxy identity.  These tests need only `mido` and the Python standard library, not ChiptuneSAK or a notation application.  They are bounded structural/semantic roundtrips, not a general MusicXML importer or proof of a particular Sibelius version's layout.  The original, pickup/octave, and percussion-proxy variants also passed the official MusicXML 4.0 schema in an optional development check.  A separate `musicxml2ly`/LilyPond 2.24.3 check of the imported notation score preserved all six gates and final silence for the original and pickup/octave variants, and rejected a schema-valid shortened release.  That check rendered the imported simultaneous notation score as MIDI, not the importer's separate articulated MIDI score.  The pickup import produced bar-check warnings without changing gates.  These optional tools are not export or test dependencies.  Native Sibelius import has not been exercised here.

MusicXML's pitch octave field permits 0 through 9.  Pitched MIDI keys 12 through 127 are supported; lower keys are refused explicitly rather than silently transposed or written as invalid XML.  The snare remains an unpitched proxy.  The same transcription limits apply to both reading scores: no audio inference, automatic tuplets/chords, controller rendering, SID synthesis, or promise of original timbre.  Keep the performance MIDI and source evidence as the master.

### Cautionary accidentals in a performer’s score

**X-heads are the exception: never put an accidental in front of an X-head.**  This includes naturals, sharps, flats, double and microtonal signs, and parenthesized reminders.  The rule follows the visible notehead, even when an importer represents a noise or percussion event as a pitched note.  An X-head does not establish or cancel a written accidental for the next ordinary note.  Read that note against the key signature and preceding pitched notes in the bar.  Preserve each X-head’s staff position, timing, articulation, and underlying performance data.  Inspect the final engraving: an importer can draw a sign even when the source has no explicit `<accidental>`.  Remove only the sign attached to the X-head, not a neighboring pitched note’s accidental or the staff’s key signature.

For ordinary pitched notes, enable automatic cautionary accidentals and show them **in parentheses**.  In Sibelius, use these engraving settings:

- Show automatic cautionaries in **all octaves**, not just the octave of the preceding accidental.
- Limit automatic cautionaries to **the first note of the next bar**.  Do not extend the reminder window through the whole next bar.
- Restate the accidental on a note **tied across a system break**, on the continuation in the new system.  Show this restated accidental **in parentheses**; it is not a new attack.

These are display rules.  Do not parenthesize an accidental required to specify a new pitch, alter the sounding pitch, or break a tie.  Check the final print or PDF after layout, since a system break can move.

### When a Sibelius clef change leaves notes off the staff

**First-import reminder:** When handing off a score that uses a bass octave clef or an octave line on the bass staff, explicitly remind the editor to check the register in Sibelius **immediately after import, before moving any notes or replacing the clef**.  Give a specific bar, beat, expected printed staff position, and sounding pitch from the source.  For example, a sounding A1 under a bass clef with an 8 below should sit in the first space (the ordinary bass-clef A2 position), not below the staff at the ordinary A1 position.  Check what is drawn and what sounds separately: a printed 8 alone does not prove that the heads moved.  For a local shift, also check the last affected note and the first unshifted note, if present.

A Sibelius 26.9 PDF showed noteheads retaining the opening treble clef’s octave displacement even after switches to ordinary or differently numbered clefs.  Some octave numerals printed, and one was missing: the numeral alone is not a reliable check.  This is an observed import/display symptom, not proof of an internal cause or of wrong playback.  A whole-staff octave clef that imports correctly does not need replacing.

- For a part that changes register, use ordinary treble or bass clefs and add an explicit octave line just where the ledger lines warrant it.  Preserve the concert pitches in `<pitch>`; do not also transpose the notes or instrument.  For example, in ordinary bass clef, sounding F2 without a line and sounding F1 under an 8vb line should print at the same position, just below the bottom line, but play an octave apart.
- For MusicXML, `octave-shift type="down"` draws the notes lower for an 8va line above; `type="up"` draws them higher for an 8vb line below.  Use size 8 or 15, pair each start and stop by number, distinguish simultaneously active lines, and set the part-local `<staff>` on **both** directions (1 for a one-staff part).  Without explicit staff assignment, an independent importer misplaced lines across parts even with distinct numbers.  Place the stop at the end of the last intended note, not at its attack.
- Verify two things separately: inspect the first note, last note, and next note against the staff in a **native Sibelius print or PDF**, and compare exported playback pitches, attacks, and releases with the pitch-preserving reference.  Matching MIDI does not prove correct staff placement; a PDF cannot prove playback.  The ordinary-clef version passed independent engraving and MIDI checks.  In a four-bar Sibelius 26.9 test, plain notation, octave clefs, and explicit octave lines sounded at the same pitch within each group.  Its native PDF omitted the requested bass-clef 15 below and placed that F1 exactly as in plain bass clef.  The explicit 8vb line did print, with the same sounding F1 written an octave higher, just below the staff.  This verifies the one-octave line workaround for that passage, not every clef or two-octave line in a full score.

## Locate a written note without engraving again

The [bar locator](bar-locator.md) looks up one printed bar in the existing gate ledger.  It keeps original performance MIDI ticks and identifies notes carried in from the preceding bar instead of listing them as new attacks.  It uses the actual bar lengths, including pickups and short bars.

## Optional independent importer

With [ChiptuneSAK](https://github.com/c64cryptoboy/ChiptuneSAK) importable in your environment, append `--check-chirp` to `midi_score.py` or `check_fixture.py`.  It invokes `MIDI().to_chirp(..., keyswitch=False, polyphony=True)` without quantization, and compares every track's pitch, start tick, and end tick to the primary reader.  The adapter uses normal Python discovery and has no machine-specific path.  ChiptuneSAK is MIT-licensed, copyright David Youd and contributors; no ChiptuneSAK code is bundled.  Its MIDI → Chirp → MChirp → LilyPond example is useful for ordinary metered scores.  This exporter uses the explicit clock, silent tail, noise proxy, and bend policy instead of accepting guessed metadata or flattening the performance.

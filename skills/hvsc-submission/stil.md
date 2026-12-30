# STIL entries and corrections

Start with the [current-release check](SKILL.md#1-check-the-latest-hvsc-before-proposing-any-change).  Read [STIL.faq](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/STIL.faq) §§4, 5, and 7.  Check the **whole current entry**, including global comments, other covers in the same song, and any uncertainty markers.  Do not replace unrelated information.

## Establish the claim

- Identify the exact SID, **one-based** song, and, for a medley, the cover interval.  Check the song count and default in the header.  The default need not be song 1.  A listening link such as `https://deepsid.chordian.net/?file=/GAMES/A-F/Example.sid&subtune=2` is useful for review, not proof of collection currency or authorship.  Check that the link actually selects the intended song.
- Map each song through its first loop or end.  Mark transitions, pickups, returns, and gaps on the SID playback clock.  A change of texture or key can be another strain of the same work.  Check what actually returns, including a short closing phrase, before counting pieces.
- Keep source, edition, page or bars, SID times, transposition, omissions, and disagreements in the review notes.  A match can identify the work without identifying its composer, arranger, or the recording used.  Check disputed authorship separately.  Mark **only** doubtful or missing information with `<?>` after it or in its place.  Hold vague guesses rather than submitting them.

If a public credit, interview, or score link breaks or loses the relevant passage, check the [Wayback Machine](https://web.archive.org/) across capture dates.  Open the replays and cite the timestamped one that actually shows the credit or passage, even if an older capture is better.  Record the original URL and capture date.  If only errors, login prompts, or empty pages survive, report the gap rather than citing them as evidence.  Historical captures do not replace the current collection check.

## Search a collection by game musician

**Use a confirmed borrowing to choose where to listen next, not to decide what the next tune is.**  This method also works with other game music archives, such as Atari 8-bit collections.  Substitute that archive's track numbering, metadata, and playback tools.  Only the submission rules below are specific to STIL.

1. **Build the candidate list from the music files, not the annotations.**  Join the release, exact path or file hash, and song number to the credits.  A file missing entirely from the annotation index is often the most interesting case.  Keep missing song blocks, local names, comments, uncertain titles, and previously submitted changes separate.  In a medley, pair each title with its own artist.
2. **Follow the game musician, not the composer of the original work.**  Start with other songs in the same file, then other files by that musician, even those with no cover credits.  Check aliases, collaborations, directories, and header credits against sources.  Never group all unknowns, join on a surname alone, or assign a particular song to one member of a team without evidence.
3. **Keep the short cues.**  A jingle can preserve a distinctive cadence.  For long pieces, a prefix scan is triage, not coverage of the ending.  Verify the selected song, clock, and playback progress.  Listen past the listed length if a pickup, repeat, or tempo change straddles it.  Report missing captures and lines too short or repetitive to search separately from genuine negative results.
4. **Compare against both earlier finds and independent musical sources.**  Index the actual passage, not every note in a file tagged with a composer's name.  If two games share an arrangement, check whether the borrowed part is present in both, including any distinctive changes.  Identical backing or a shared player is not enough.  A second occurrence is not a second independent witness to authorship.
5. **Measure yield in songs, files, and distinct works.**  A reprise is not another song.  Keep alternate versions, corrections, and listening puzzles apart from new credits.  If broadening the search mostly returns generic patterns, change the evidence or stop.  Add complete scores for missing repertoire or interior passages; check for duplicate editions by music as well as filename.  Reserve source-book research for a specific unresolved arrangement.

## Identify a cover by ear and by notes

**Find candidates without rhythm; verify them with rhythm.**  Keep the played notes and times separate from any simplified search string.

1. Isolate one melodic line at a time.  Follow it across voice changes.  Count new attacks, including repeated notes, not every frequency write, vibrato step, or sustained frame.  Start with a distinctive phrase of about a dozen notes, not a fixed minimum.  Try the pickup, the first downbeat, a later strain, and the bass separately as needed.
2. Subtract each pitch from the next in semitones, preserving direction, octaves, and zeros.  For example, `C4 E4 E4 D4 B3` gives MIDI `60 64 64 62 59` and intervals `+4 0 -2 -3`.  Those intervals survive transposition.  An up/same/down search loses interval size.  If ornamentation obscures a match, try a documented variant, not a succession of edits to force a fit.
3. Test a known passage with the same input conventions.  Record the query, corpus, and result.  An unavailable index, a failed control, and a working search with no hit are different findings.
   - **Openings:** [RISM Online](https://rism.online/) offers interval matching of catalogued openings (incipits).  [Musical Sources](https://musicalsources.org/Catalogue) ranks similar openings from RISM, **not** an independent collection.
   - **Inside scores:** In [Musicanote](https://musicanote.com/melody-search/), try **Paste melody** with `C4(1)-E4(1)-E4(1)-D4(1)-B3(1)` and **Melody only**.  Those equal durations are search inputs, not evidence.  Alternatively, scan available score-derived MIDI parts for the interval sequence.
   - **Numeric input:** [Peachnote](https://www.peachnote.com/) takes the starting MIDI pitch followed by signed steps, e.g. `60 4 0 -2 -3`.  Check for actual score results, not just a frequency chart.
4. Compare a candidate with a cited score or recording.  Check rhythm, phrase boundaries, a later distinctive passage, and another part if present.  Look beyond the first movement.  Even a perfect short match or a site's top result can be a different work, a later adaptation, or a common figure.  A missed opening cannot exclude a passage inside a piece.
5. For simplified arrangements, compare period teaching editions as well as the original.  An unusual cut, octave change, or jump to a coda shared by both parts is stronger evidence than matching titles in a contents list.  Distinguish the work, arrangement, and particular edition.  Several editions may share the same cut.

**Keep some shorter, rhythmically distinctive hits.**  The longest result may be a scale, alternating octaves, or a repeated three-note cell.  Check what happens at the next chord, the end of the run, or a return of the theme.  A concerto's orchestral restatement can explain an ending that the opening solo cannot.  If a melody seems to jump between parts, compare the individual parts as well as the combined line.  Keep track of the actual voices, octave shifts, and exceptions.  Do not pick a convenient note from any voice at each step until the match looks perfect.

**Check the pitch reading before correcting the music.**  At the start of a note, a sound chip may still hold the old pitch or briefly play noise.  Compare the settled tone before the next attack.  Two samples of one attack are alternatives, not two independent voices.  If many notes fall between semitones, estimate one tuning offset from stable tones across the playback, without looking at the proposed score.  Keep the original readings, check that the adjustment works in other passages, and never retune individual notes to fit.

**Test what the search didn't use.**  If the melody suggests a key shift, start time, and tempo, hold those fixed and test the other parts.  Ignore octave doubles and delayed echoes of the melody.  As a check, shift just the reference accompaniment by a semitone.  The melody should still match, but support from the other parts should drop.  Even two agreeing lines may be one scale harmonized in thirds.  Listen for what happens when the pattern breaks.  For a repeating bass, check the variations above it, not just the chord sequence.  Try moving the backing by whole bars while leaving the melody fixed.  If it still fits at most positions, it adds little evidence.

### Calibrate for musical coincidences

**The more places you look, the more chances a phrase has to match by accident.**  A larger catalogue, more starting positions or voices, and looser tolerances all increase those chances.  Ask for a longer distinctive passage or stronger corroboration as the search widens.  A long scale or trill can tell you less than a short, unusual leap with a matching rhythm and bass line.

For a batch search, estimate the background level before choosing which hits to investigate:

1. Keep known covers as positive controls.  Also try reversing the pitches of each query while keeping its note onset times.  Search both directions with the same settings.
2. At several phrase lengths or score cutoffs, count **distinct target subtunes with at least one hit** in each direction.  Use the same eligible passages at every length.  When expanding a catalogue, compare a representative subset with the full index.  Duplicate editions are not independent confirmation.
3. If reversed queries hit nearly as often as real ones, don't rely on that cutoff.  Extend the phrase, tighten the rhythm check, or verify a second part or a continuation outside the search phrase.  Check that known covers still surface.

Reversal is a diagnostic, not a false-positive rate.  Musical patterns can work in both directions, and a genuine retrograde can match backwards.  Use the comparison to prioritize listening and score checks, never to award a credit.

### Listening review

Cue the SID and the independent reference at corresponding phrases.  Label a score-derived render, any tempo or key adjustment, and any omitted parts.  Preserve the audible disagreements.  A transcription of the SID itself can help someone recognize an unresolved tune, but cannot confirm its identity.

For a buried quotation, give a short listening direction, e.g. “At 0:42, follow the lower voice under the sliding lead.”  Use elapsed time in the actual song, not an excerpt offset or a button's lead-in.  A useful listening cue can go in a factual `COMMENT`; it does not by itself mark a new cover.  For an inversion, distinguish reversing the direction of pitch changes from reversing the order of notes.  Check which line changed and which parts were omitted or doubled.

## Write only what changes

For a SID already in HVSC, put the entries in the plain-text email body to the current STIL administrator.  For a SID in a new pack, use the same entry format under `STIL` in the [pack manifest](sid.md#zip-and-manifest).  Do not send the entire database, a listening page, or a ZIP for an ordinary text correction.

1. Put an empty line before and after each file entry.  Start with the exact case-sensitive path relative to the collection root, including the leading `/` and `.sid`, **without** `C64Music`.  Sort by directory, then filename, case-insensitively.
2. A single-song file has **no** `(#1)` line.  For a multi-song file put `(#n)` on its own line for each relevant song, in ascending order, even if submitting only one.  No blank lines between songs of one file.  A file-global `COMMENT` precedes the first song number.
3. In each block, include only relevant fields in this order.  Use spaces, not tabs, and one space after the colon.  Preserve the padding shown below.  Do not put these labels into the SID binary's credits.

```text
   NAME: Name given to this C64 tune by its author
 AUTHOR: C64 composer of this particular subtune
  TITLE: Original title of the work being covered
 ARTIST: Original composer of that work
COMMENT: Factual information intended to appear in STIL.
         Continue a long comment after nine spaces.
```

- `NAME`, `AUTHOR`, `TITLE`, `ARTIST`, and `COMMENT` have 3, 1, 2, 1, and 0 leading spaces respectively.  Count the entire line, including indentation, label, and timestamp.  Limit lines to 90 characters, and `ARTIST` to **less than 90**.  Only wrap `COMMENT`, using nine spaces on every continuation.  Shorter lines help avoid mail-client wrapping; this is not another STIL limit.
- Use the original language and spelling of the work.  Credit the original composer, not a later popular performer.  If covering a cover, identify the original and, when verified, mention the intermediate version in `COMMENT`.  For classical works, prefer precise work, catalogue or opus number, and movement.  The FAQ discourages `[from Album]` for classical music, even if older entries use it.
- Only use timestamps for multiple covers **within one song**.  Put the SIDPlay time on the first field of each cover.  `(0:18)` runs until the next cover or the end/loop; `(0:18-0:35)` ends explicitly.  Give each return after another cover its own timestamped block.  If an identified cover gives way to an unidentified passage, end the known range explicitly.  Leave gaps as gaps, without placeholder titles.  Keep the identifying timestamped field when correcting another field in that cover.
- For an existing entry, send only the changed fields plus enough context to locate them uniquely.  Omitted fields stay intact.  Put a personal note or source explanation immediately next to the entry with `# ` on **each** line, not in `COMMENT`.  Reserve `# ALL` with `# TO` and `# DELETE` for explicitly intended broad edits or deletions under FAQ §§7.4 and 7.5.

## Example: two targeted corrections

Fictional paths and facts.  The first file has one song and already has the right artist.  The second has several songs, and song 3 has two covers.  Its existing timestamped title is repeated solely to identify the artist to correct.

**Subject:** `[HVSC] STIL corrections: two cover identifications`

```text
Hi,

Here are two corrections to existing STIL entries.

/GAMES/A-F/Example.sid
  TITLE: Suite in D minor, Op. 12, No. 2: Menuet
# Both parts match the second strain in the published score, page 9.

/GAMES/M-R/River_Example.sid
(#3)
  TITLE: Evening Ferry (1:05)
 ARTIST: Alex Example

Thanks!
```

Before handoff, compare the pasted body line by line with the current entries.  Count files, targeted songs, and changed fields separately.  Confirm every correction points to exactly one target, each new block is genuinely absent, unchanged credits remain intact, and no research placeholders or unintended directives survived.  Return to the [handoff checklist](SKILL.md#3-hand-off-the-exact-draft).

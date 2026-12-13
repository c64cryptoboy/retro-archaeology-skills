# STIL entries and corrections

Start with the [current-release check](SKILL.md#1-check-the-latest-hvsc-before-proposing-any-change).  Read [STIL.faq](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/STIL.faq) §§4, 5, and 7.  Check the **whole current entry**, including global comments, other covers in the same song, and any uncertainty markers.  Do not replace unrelated information.

## Establish the claim

- Identify the exact SID, **one-based** song, and, for a medley, the cover interval.  Check the song count and default in the header.  The default need not be song 1.  A listening link such as `https://deepsid.chordian.net/?file=/GAMES/A-F/Example.sid&subtune=2` is useful for review, not proof of collection currency or authorship.  Check that the link actually selects the intended song.
- Map each song through its first loop or end.  Mark transitions, pickups, returns, and gaps on the SID playback clock.  A change of texture or key can be another strain of the same work.  Check what actually returns, including a short closing phrase, before counting pieces.
- Keep source, edition, page or bars, SID times, transposition, omissions, and disagreements in the review notes.  A match can identify the work without identifying its composer, arranger, or the recording used.  Check disputed authorship separately.  Mark **only** doubtful or missing information with `<?>` after it or in its place.  Hold vague guesses rather than submitting them.

## Identify a cover by ear and by notes

**Find candidates without rhythm; verify them with rhythm.**  Keep the played notes and times separate from any simplified search string.

1. Isolate one melodic line at a time.  Follow it across voice changes.  Count new attacks, including repeated notes, not every frequency write, vibrato step, or sustained frame.  Start with a distinctive phrase of about a dozen notes.  Try the pickup, the first downbeat, a later strain, and the bass separately as needed.
2. Subtract each pitch from the next in semitones, preserving direction, octaves, and zeros.  For example, `C4 E4 E4 D4 B3` gives MIDI `60 64 64 62 59` and intervals `+4 0 -2 -3`.  Those intervals survive transposition.  An up/same/down search loses interval size.  If ornamentation obscures a match, try a documented variant, not a succession of edits to force a fit.
3. Test a known passage with the same input conventions.  Record the query, corpus, and result.  An unavailable index, a failed control, and a working search with no hit are different findings.
   - **Openings:** [RISM Online](https://rism.online/) offers interval matching of catalogued openings (incipits).  [Musical Sources](https://musicalsources.org/Catalogue) ranks similar openings from RISM, **not** an independent collection.
   - **Inside scores:** In [Musicanote](https://musicanote.com/melody-search/), try **Paste melody** with `C4(1)-E4(1)-E4(1)-D4(1)-B3(1)` and **Melody only**.  Those equal durations are search inputs, not evidence.  Alternatively, scan available score-derived MIDI parts for the interval sequence.
   - **Numeric input:** [Peachnote](https://www.peachnote.com/) takes the starting MIDI pitch followed by signed steps, e.g. `60 4 0 -2 -3`.  Check for actual score results, not just a frequency chart.
4. Compare a candidate with a cited score or recording.  Check rhythm, phrase boundaries, a later distinctive passage, and another part if present.  Look beyond the first movement.  Even a perfect short match or a site's top result can be a different work, a later adaptation, or a common figure.  A missed opening cannot exclude a passage inside a piece.
5. For simplified arrangements, compare period teaching editions as well as the original.  An unusual cut, octave change, or jump to a coda shared by both parts is stronger evidence than matching titles in a contents list.  Distinguish the work, arrangement, and particular edition.  Several editions may share the same cut.

For listening review, cue the SID and the independent reference at corresponding phrases.  Label a score-derived render, any tempo or key adjustment, and any omitted parts.  A transcription of the SID itself can help someone recognize an unresolved tune, but cannot confirm its identity.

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

# STIL entries and corrections

Start with the [current-release check](SKILL.md#1-check-the-latest-hvsc-before-proposing-any-change).  Read [STIL.faq](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/STIL.faq) §§4, 5, and 7.  Check the **whole current entry**, including global comments, other covers in the same song, and any uncertainty markers.  Do not replace unrelated information.

## Establish the claim

- Identify the exact SID, **one-based** song, and, for a medley, the cover interval.  Check the song count and default in the header.  The default need not be song 1.  A listening link such as `https://deepsid.chordian.net/?file=/GAMES/A-F/Example.sid&subtune=2` is useful for review, not proof of collection currency or authorship.  Check that the link actually selects the intended song.
- For a musical identification, compare the performed melody against a cited score or recording.  Transposition-independent pitch intervals help find candidates.  Verify rhythm, a later distinctive phrase, and another part when present.  Search more than the opening or the first movement.  A short common run, a video title, or a composer's usual style is not enough.  Distinguish a score-derived reference render from the original recording.
- Keep source, edition, page or bars, SID times, transposition, omissions, and disagreements in the review notes.  A match can identify the work without identifying its composer, arranger, or the recording used.  Check disputed authorship separately.  Mark **only** doubtful or missing information with `<?>` after it or in its place.  Hold vague guesses rather than submitting them.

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
- Only use timestamps for multiple covers **within one song**.  Put the SIDPlay time on the first field of each cover.  `(0:18)` runs until the next cover or the end/loop; `(0:18-0:35)` ends explicitly.  Leave gaps as gaps.  Do not fill them with unknown titles.  Keep the identifying timestamped field when correcting another field in that cover.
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

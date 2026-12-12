# SID additions, replacements, and corrections

Start with the [current-release check](SKILL.md#1-check-the-latest-hvsc-before-proposing-any-change).  Use [HVSC.txt](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/HVSC.txt) chapters 2 and 3 for collection policy, [HVSC.faq](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/HVSC.faq) §§4, 5, 10, and 18 through 20 for eligibility and ripping advice, and the [SID file format](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/SID_file_format.txt) for binary requirements.  A valid container alone is not evidence of a faithful rip or of eligibility.

## Decide whether to rip

- Identify the program, edition, release status, media source, and scene where the music plays.  Prefer the original release.  Cracks can lose loading music, change timing, or replace credits.  Keep source media read-only and record provenance and hashes.  For unreleased music, resolve composer permission before proposing release.  Public availability alone does not establish redistribution rights.
- Check whether the music already exists as a subtune or under another release.  Loading themes, missing music, additional songs, and fixes to existing rips are useful.  If adding songs to an existing rip, show the old-to-new song map and preserve existing selections where possible.  Explain any ordering change and its impact on STIL.
- Review current exclusions in §3-2-1.  Do not send bulk duplicates, single repeated samples, or Compute! Gazette **SIDPlayer** music.  Do not mistake a self-playing BASIC program for an external-player `.mus` file.  For ambiguous sources, recent scene releases already being collected, or uncertain eligibility, ask the crew first rather than promising inclusion.

## Choose the launch contract

Determine what actually drives the SID.  A BASIC `SYS` launcher does not establish a BASIC player, and machine code does not always expose a periodic play routine.  The checks below are a review workflow, not a substitute for the binary specification.

| Observed player | Packaging decision |
|---|---|
| Machine code with callable init and play | Prefer a C64-compatible PSID v2NG when it fits.  Pass song minus one in A to init.  Verify the actual play entry, banking, return behavior, and cadence.  A PSID speed bit selects VBI or CIA 1 timer A, not an arbitrary tempo. |
| Machine code that installs its own interrupts or needs the real C64 startup environment | Establish the actual contract.  A normal PSID can use play address zero for an installed handler.  If the real C64 environment is required, use RSID with the BASIC flag clear and a valid native init.  Do not call a handler ending in `RTI` as an `RTS` subroutine. |
| Compiled BASIC or another runtime supplies rows to a short native routine | [Trace the sequencer](#compiled-basic-and-other-hosted-players).  A note writer may have no concept of time.  If a small native replacement can supply the same inputs on schedule, a callable PSID can preserve the original writer without the runtime.  Disclose the replacement. |
| The BASIC interpreter sequences the notes, including `READ`, `POKE`, and delay loops | Use a BASIC-capable RSID target.  Set RSID flag bit 1, set init to zero, and start the linked tokenized program as BASIC, not with `JSR` or `SYS` to its first line.  The host puts song minus one at `$030C` (`PEEK(780)`).  Verify every declared selection.  Check current `_BASIC.sid` naming examples. |

For RSID, header **load, play, and speed are zero**.  Store the effective load address once, little-endian at the data offset, at least `$07E8` (normally `$0801` for stock BASIC).  With BASIC clear, verify the effective init lies in loaded RAM outside ROM and I/O.  Bit 1 on **PSID** means PlaySID-specific, not BASIC.  Changing only the magic bytes does not convert a player.

For a mixed program, preserve any required setup, data, and scheduling on both sides of `SYS`.  Check BASIC line links, `DATA` order, variables, timing loops, and restart after removing unrelated material.  A change in interpreter workload can change the tempo.  Do not turn a performance log into a purported original player.

See the [extraction workflow](../c64-music-extraction/SKILL.md#make-an-executable-sid-file) for a callable example and [Turnstile](../c64-music-extraction/examples/turnstile/README.md) for a two-song BASIC RSID.  The companion `sidfile.py` writer covers a narrow single-song PSID profile, **not** RSID or arbitrary multi-song rips.

### Compiled BASIC and other hosted players

The BASIC flag asks the host to **run a BASIC program**, not to interpret compiler bytecode.  A tokenized line that only starts a runtime does not tell you where the music lives.  Keep the original runtime if essential behavior depends on it; do not assume that decompiling to interpreted BASIC and shortening the delays restores the tempo.

1. Trace one normal performance from setup through a repeat and the actual end, if finite.  Record the machine model, clock, input, and any skipped loading or interaction.  Observe **both** calls to the note writer and timed SID writes.  A row that holds all voices may write nothing.  A scrolling display, input poll, or outer loop can affect timing and stop partway through a repeated pattern.
2. Recover the caller's instrument setup, row stride, voice order, hold and release codes, wrap, and mute behavior.  Compare the bytes supplied to the native routine with the score data.  Preserve the routine and original frequency words where possible.  Check the clock against the notes and running program, not the publisher's address.
3. Test a constant interval against the **whole** run.  For an irregular but frame-scale schedule, let `c[i]` be observed call cycles and `F` the cycles per video frame.  Round **absolute** deadlines `round((c[i] - c[0]) / F)`, then subtract adjacent deadlines for VBI countdowns.  Include the end event.  Four successive gaps of 10.4 frames produce deadlines 0, 10, 21, 31, and 42, not 0, 10, 20, 30, and 40.  Keep row and timing indices separate if the music wraps but the timing does not.  Check startup phase separately.  If distinct calls collapse onto one tick or the error is musically significant, use a measured finer timer or preserve the native scheduler instead.

   **When compiled BASIC sets the tempo by doing work**, a fixed CIA 1 Timer A interval can reproduce the PAL/NTSC speed difference better than one call per video frame.  The same latch counts CPU cycles on both machines, not screen refreshes.  Use the cycles per timer tick in place of `F` above.  Set the PSID CIA speed bit, program the latch at init, and verify the actual interval.  Compare both clocks with the running game, including intermediate cues and the ending.  Screen waits can still cause drift.  If the original already uses a raster or timer interrupt, preserve its timing instead.

4. Pack just the referenced ranges.  For a fixed-address player, copy code and tables from the compact image at **every init**, including self-modified operands.  The row stream can stay packed if the player sees the same inputs.  Account for staging buffers and all destinations when declaring free driver pages; `startPage` and `pageLength` do **not** perform the moves.  [Two Hops](../c64-music-extraction/examples/two-hops/README.md) demonstrates relocation and a warm restart.
5. Describe the result accurately: original player with reconstructed caller, original runtime, or a different implementation.  A measured schedule represents the captured path, not other inputs or machines.  For a replacement, tell the crew exactly which part changed.  Do not claim that a register log alone is an original executable rip.

## Verify the rip before packing

1. Retain the player, music data, and essential setup only.  Account for copied ranges, tables, sample data, and late reads across the loop.  Exclude unrelated game code, graphics, RAM dumps, and traces.  Do not trim at the last byte touched during the opening.
2. Inspect the final header and actual loaded bytes independently.  Check load prefix, init, play, song count, default, timer, clock, SID model and addresses, and free driver space.  Normally default to the first music heard in the original, often the loader or title.  Use the source edition's PAL or NTSC timing, not a preferred listening speed.  Set flags only with evidence.
3. Test the **finished file** in a suitable SID player, with the required ROMs for BASIC.  Start each song fresh, reselect it, and compare the opening, later passages, all voices and samples, and end or loop restart with the original.  Check the default separately.  Compare ordered writes and timing where possible.  A header round trip or non-silent render is not enough.  Report untested passages or environments.
4. Separate host initialization writes from the tune's own setup.  Check ordered address/value pairs, then report timing error with a named anchor, including the mute or loop boundary.  Compare default and explicit selection, and reinitialize without reloading memory.  If warm playback differs, compare the timestamped writes before changing the music.  Identical commands need not give identical PCM when oscillator phase or other renderer state persists.  Keep any audio discrepancy visible.
5. HVSC asks for real C64 compliance and hardware testing wherever possible.  State exactly what was tested on hardware and what was emulated.  For suspected sound faults, follow the stricter [bug-report guidance](#bug-reports).  Keep the detailed evidence outside the ZIP.

## File credits

Use HVSC's credit standard in §3-3.  These are **file-level** fields, not STIL cover fields.

- **NAME:** the documented title.  Do not invent one.  Check the program and embedded credits.  For a specifically commissioned, otherwise untitled demo tune, follow the FAQ or crew guidance on demo name and part number.
- **AUTHOR:** the credited C64 musician, preferably `First Last (Handle)` when supported and space permits.  A game programming credit alone does not identify the C64 arranger.  Put a covered work and its original songwriters in STIL, not in place of the C64 credit.  Do not infer authorship from a shared player or a common frequency table.  Do not put the group here or add a ripper credit to any header field.
- **RELEASED:** year and C64 publisher for games, or appropriate group or author.  Use the original release, not the rip date or a crack date.  Preserve uncertainty, for example `198? Example Group` or `1988 <?>`.
- Use `<?>` for an unknown name or author, or after a strongly supported but doubtful attribution.  Verify changes against the original production or composer.  No leading or trailing spaces.  Follow the crew's 32-printable-character limit.  In versions 1 through 4 each field occupies 32 Windows-1252 bytes; terminate shorter strings with zero and zero-fill the remainder.  Check the separate version 5 layout if relevant.  Never silently truncate a credit.

## ZIP and manifest

For **one new tune**, the crew needs just one ZIP containing the tested `.sid` and a plain-text manifest (for example, `ADDITIONS.txt`).  Follow [HVSC.txt §3-2-2](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/HVSC.txt): keep the `ADDITIONS` heading, proposed path, and a short parenthesized description naming the source game or demo.  One sentence is enough.  An optional `STIL` block for that file goes in the same text file; it does **not** replace the addition description.

For multiple files, keep one ZIP and one manifest.  Group additions and replacements under `ADDITIONS` and `FIXES` respectively.  Omit unused sections.  Use the current directory conventions for additions (flag uncertain placement), and give the exact existing path and what changed for each fix.  Keep directory order within each section (requested for more than ten tunes).  Only include STIL for files in this ZIP.

Fictional example:

```text
#########
ADDITIONS
#########

/GAMES/A-F/Example_BASIC.sid
(Title music from the original cassette release of Example.)

#####
FIXES
#####

/GAMES/M-R/River_Example.sid
(Fixes /GAMES/M-R/River_Example.sid.  Restores the missing bass after
 the restart of song #2 by retaining the final pattern.)

####
STIL
####

/GAMES/A-F/Example_BASIC.sid
  TITLE: Evening Ferry
 ARTIST: Alex Example

```

Reopen the ZIP.  Match each binary to one manifest entry and its tested hash.  Check paths, song numbers, [STIL formatting](stil.md), extracted playback, and exact attachment size.  No source disks, ROMs, build products other than the intended SIDs, private notes, or unrelated files.  If an attachment exceeds 1 MB, draft an inquiry **without the attachment** and wait for confirmation.  Use the short cover email for testing, relevant playback details, and any credit uncertainty.

**Duration is optional.**  The contribution instructions do not request a total running time.  HVSC maintains [song lengths separately](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/Songlengths.faq); STIL timestamps identify multiple covers within a song, not its length.  If a time would help the crew, give the song, clock, and measured interval in the email.  Distinguish first musical write to final mute from player startup, a loop point, or a padded audio export.

## Header corrections

If only metadata or entry points need changing, use the current `HVSC.txt` §§3-4-2 and 3-4-3 and compare with a recent `UpdateNN.hvs`.  Send a proposed text correction, not an edited collection.  Put the directive on its own line, a `# ` source note, the exact path, then the value lines.  Group like fixes under one heading.

- One field: `TITLE` changes the header **name**, `AUTHOR` the C64 author, and `RELEASED` the release line.  This `TITLE` directive is not STIL's `  TITLE:`.
- Two or three fields: `CREDITS` followed by the path and three lines in name, author, released order.  Use `*` to retain an unchanged value.  A justified `MOVE` lists source then destination separately.
- `INITPLAY` takes the path and a pair such as `1000,1085` in hexadecimal.  Verify any zero address against the actual startup contract.  Use `CLOCK` or `SIDMODEL` for a single proven setting.  For multiple PSID flags follow `FLAGS` order: MUSPLAYER, PLAYSID, CLOCK, SIDMODEL.  Use `*` for unchanged values.  Do not enable deprecated PlaySID behavior.

```text
CREDITS
# Verified against the original title screen and publisher's manual.
/GAMES/A-F/Example.sid
*
Alex Example
1988 Example Software
```

## Bug reports

Check the [current BUGlist](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/BUGlist.txt) for existing reports, examples, and the maintainer.  Give the full path, `BUG:` description, song, timestamp, reproduction conditions, and exact difference from the original.  If fixed, also say how and use the replacement pack route.

Compare with the original on a real C64 for sound claims.  Emulator filter differences, a different clock, or preferences are not evidence of a bad rip.  HVSC notes narrow exceptions such as demonstrably missing samples or voices.  If hardware evidence is missing, state the limit and separate concrete data loss from unverified sound impressions.  A behavior already present in the original is not a new rip defect.

Return to the [handoff checklist](SKILL.md#3-hand-off-the-exact-draft).

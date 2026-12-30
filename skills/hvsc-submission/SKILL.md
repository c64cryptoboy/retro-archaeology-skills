---
name: hvsc-submission
description: Check the latest High Voltage SID Collection (HVSC) before proposing additions or changes.  Prepare C64 assembly, BASIC, and compiled BASIC SID rip packs, replacement rips, credit and playback fixes, BUGlist reports, and STIL cover or subtune corrections for owner review.  Use for SID cover identification, collection-wide searches by game musician or melody, classical quotations, medley timing, HVSC eligibility, duplicate checks, submission format, contacts, and email drafts.
---

# Prepare an HVSC submission

First establish what the **current collection** lacks.  A tune missing from an old copy, a bad rip, a wrong file credit, and an unidentified cover need different evidence and different submissions.  Prepare the smallest useful change for review.  Never send mail, upload files, or edit a collection in place.

## 1. Check the latest HVSC before proposing any change

Do this even for a single spelling correction, and **before** investing in a new rip for HVSC.

1. Look up the current release on the [official HVSC site](https://www.hvsc.c64.org/) or its [download version feed](https://www.hvsc.c64.org/api/v1/version/7z).  Use the top-level `version`, not `update.requiredVersion` (the prerequisite).  Cross-check the release number and date in [HVSC.txt](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/HVSC.txt).  Check the separate version and date at the top of [STIL.txt](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/STIL.txt) for STIL work.  Do not assume a saved version is still current.
2. Use that release's files.  Compare a local copy's `DOCUMENTS/HVSC.txt`, relevant documents, and target SID against the current distribution.  For a narrow check, use the official search and current individual files under `https://www.hvsc.c64.org/download/C64Music/` instead of downloading a whole collection.  Check content, not just HTTP success.  A release label alone does not verify a locally edited file.
3. Search by title variants, source production, author, and aliases.  Check the [path index in Songlengths.md5](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/Songlengths.md5), current SID headers and subtunes, STIL, and [BUGlist.txt](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/BUGlist.txt).  Check `DOCUMENTS/UpdateNN.hvs` for moves, deletions, and recent fixes when an old path or version is involved.  A missing STIL block does **not** mean a missing SID.
4. For a possible addition, follow [HVSC.faq](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/HVSC.faq) §20: try the site's search, then SID Known where available.  Compare likely matches by the music, including subtunes in differently named files.  When checking a local collection, try a distinctive note passage and a separate player fragment.  Check the original row layout as well as the played voice order.  A different hash, shared player or pitch table, absent filename, or failed recognition alone settles nothing.  Say what was searched and what could not be checked.
5. Record `checked date | official release and source | STIL version if relevant | exact path, song, and current value or closest match | proposed difference`.  Keep hashes of the actual files used.  If already covered, **stop**.  If moved, use the new path and recheck the song.  If the latest release, target, or relevant document cannot be verified, label work **provisional**, state the missing check, and do not claim a gap or present a send-ready draft.

## 2. Choose the route

Read the linked guide for the selected route.  Check current maintainer instructions and a comparable published entry or update.  Follow the current instructions over legacy examples or these notes.

| What would change? | Prepare |
|---|---|
| A cover, individual subtune name or composer, or factual annotation for a SID already in HVSC | [STIL email](stil.md) to the STIL administrator.  No replacement binary. |
| The SID header's name, author, release, init/play addresses, clock, or chip model | [Header correction](sid.md#header-corrections) using the relevant update directive.  Not a STIL cover credit. |
| A demonstrably incomplete or broken rip, without a replacement | [BUGlist report](sid.md#bug-reports) if not already listed.  A quirk also present in the original belongs in STIL instead. |
| A missing tune, extra subtune, or corrected executable rip | [One ZIP](sid.md#zip-and-manifest) for the crew with the SID files and a text manifest.  Put any accompanying STIL there, not in a second email to the STIL administrator. |

For an unidentified passage, use the [cover research method](stil.md#identify-a-cover-by-ear-and-by-notes) before drafting credits.  To find missing credits across a collection, [search by game musician](stil.md#search-a-collection-by-game-musician), then verify each candidate the same way.  For a mixed-language rip, [identify the scheduler](sid.md#compiled-basic-and-other-hosted-players) before choosing BASIC RSID or native playback.  For extraction, use [c64-music-extraction](../c64-music-extraction/SKILL.md) if available.  Return here to check eligibility, credits, packaging, and the draft.  No particular emulator, mail client, or agent harness is required.

## 3. Hand off the exact draft

Optional [fresh-reader pass](../../shared/fresh-reader.md) on the draft: Can an editor identify the tune, the requested change, and what supports it?

- Recheck the live release, relevant entries, and submission route before handoff.  If anything changed since research, compare again, remove resolved items, and update the draft.  Repeat when reviving a saved draft.
- Verify [HVSC.txt](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/HVSC.txt) §§3-1 and 3-2-2, [STIL.faq](https://www.hvsc.c64.org/download/C64Music/DOCUMENTS/STIL.faq) §§5 and 7, or the BUGlist header as appropriate.  At review, the crew mailbox was `hvsc.crew@gmail.com`, also listed for STIL administrator iAN CooG.  The site's `(sid)` means `@`.  Verify rather than assuming the channel, address, or person is unchanged.
- For email, give **To**, **Subject** beginning with `[HVSC]` and a specific topic, **plain-text body**, and **attachments** (or none) separately.  Keep the introduction short.  Preserve literal spaces and blank lines when pasted.  No Markdown fences in the actual mail.  Never attach anything over 1 MB without first obtaining the crew's confirmation.
- Show the owner the exact proposed text, attachment list and sizes, evidence summary, unresolved items, and any checks not run.  Keep research notes, comparison audio, and uncertain leads out of the submission.  Stop at **prepared, not sent**.

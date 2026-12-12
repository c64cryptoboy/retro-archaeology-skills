# Third-party materials and provenance

The repository [MIT license](LICENSE) covers original authored material.  It does not automatically relicense third-party inputs, adapted code, mechanically derived code, or upstream reference material.  Availability online is not a license grant.

## Commodore/Microsoft ROM identities and generated specializations

**No ROM images are included.**  The [ROM manifest](skills/c64-rom-reference/references/rom-manifest.md) records exact revisions, source URLs, sizes, and hashes for separately supplied images.  The optional downloader runs only when explicitly invoked; a technical acquisition path is not a redistribution permission.

The cited archive does not establish a blanket redistribution license for these exact C64/1541 images.  Microsoft's MIT-licensed historical BASIC-M6502 source release is a lineage reference, not proof of licensing for these particular binaries.

The following included C files mechanically specialize hash-pinned ROM control flow:

- `skills/c64-basic-v2-rnd-analysis/analysis/generated_rnd_cycle.c`
- `skills/c64-basic-v2-rnd-analysis/analysis/scratch/generated_fin.c`

They retain the ROM-source provenance and licensing uncertainty; the repository MIT license is **not** a new license grant for them.  Their generators, input identities, and validation methods are retained so the derivation can be inspected.  Removing the ROM images does not by itself clear the generated files for redistribution.

## ChiptuneSAK

`shared/6502/cpu6502.py` derives from ChiptuneSAK's MIT-licensed 6502 emulator.  Its source header retains attribution, and the [full MIT notice](shared/6502/CHIPTUNESAK_LICENSE.txt) accompanies it.  Reduction and RND tools use this shared implementation.

## ROM, I/O, and workspace reference tables

The condensed reference tables retain their [construction sources and qualifications](skills/c64-rom-reference/references/SOURCES.md).

- Michael Steil's `mist64/c64ref` uses BSD-2-Clause; its [license notice](licenses/c64ref-BSD-2-Clause.txt) is included.
- The cited `Esshahn/mem64` revision has no verified declared license.
- The cited Joe Forster/STA 1541 memory-map mirror does not state verified reuse terms.

These sources provide address, register, workspace, and routine facts.  Citation and new organization do not imply that upstream material is MIT-licensed.  Preserve the source-specific qualifications when reusing the tables.

## RapidLok and Vorpal helpers

The included RapidLok and later-Vorpal helpers adapt selected tables and logic from Daryl Krans's [ReMaster-Utility](https://github.com/DarylKrans/ReMaster-Utility), pinned at commit `f30688de7fede5cef20c0a0d163ec13ec6ef7513`.  Exact source locations, behavior differences, and scope are retained in the [RapidLok attribution](skills/c64-disk-preservation-cracking/scripts/rapidlok/ATTRIBUTION.md) and [Vorpal attribution](skills/c64-disk-preservation-cracking/scripts/vorpal/ATTRIBUTION.md).

The pinned About text says “No rights reserved,” while a source copyright notice remains and no tracked LICENSE, COPYING, or NOTICE file was found at that revision.  This is permission evidence, not an inferred standard license or a universal waiver; its scope and coverage of third-party contributions remain uncertain.

Retain the relevant credits: Daryl Krans; Bangui Bob for RapidLok documentation and patching; Luigi Di Fraia for Vorpal GCR encoding documentation; and Pete Rittwage, author of Nibtools.  The detailed attribution documents remain part of the helpers' distribution.

## Apple and Atari disk readers

The [DOS 3.3 and ATR/DOS 2.0 readers](skills/game-mechanics-reversing/references/disk-image-readers.md) are newly authored raw filesystem readers.  Their documentation cites the format references used, including the Apple II DOS FAQ, Atari DOS documentation, and Joseph H. Allen's pinned `atari-tools` source.  The cited `atari-tools/atr.c` bears GPL-1.0-or-later terms; no upstream implementation, token tables, or source excerpts are bundled or executed by these readers.  Format-fact consultation is distinguished from code derivation, and the repository MIT license does not relicense those external references.  Tests construct synthetic images; no commercial disks or extracted programs are included.

## PETSpeed compact BASIC reading

The compact BASIC translator adapts [EgonOlsen71/PetspeedDecompy](https://github.com/EgonOlsen71/PetspeedDecompy/tree/3d4360e8b481c2157fccac0458f3556a2d3ea311) under the Unlicense.  Its [adaptation notice](skills/pcode-disassembly/scripts/petspeed/decompy_compat/NOTICE.md) and [upstream license](skills/pcode-disassembly/scripts/petspeed/decompy_compat/LICENSE.txt) accompany the code.  No example programs, compiled images, or generated listings from the upstream project are bundled.

## Graphics, music, and Forth examples

The new examples use original demonstration artwork, music, players, and synthetic Forth data.  No game media, HVSC collection entries, ROM images, or third-party sound banks accompany them.  The optional music adapter calls a separately supplied ChiptuneSAK; the shared emulator attribution above remains unchanged.

The [example score PDF](skills/c64-music-extraction/notation/fixture/engraved/score.pdf) embeds subsets of C059 Roman and Bold from [URW Base 35](https://github.com/ArtifexSoftware/urw-base35-fonts) and Emmentaler-16 from [LilyPond](https://lilypond.org/).  URW's AGPLv3 font exception permits embedding in PDF documents; Emmentaler's GPL font exception permits embedding unaltered portions without the font alone placing the document under the GPL.  These font programs are not relicensed under the repository MIT license.

## Game map fixtures

The [known Gothmog's Lair topology](skills/game-map-description/assets/layout/README.md) records rooms and transitions derived from the original C64 edition.  The source hashes and scope are in the fixture.  The game's license has not been established.  No game executable, disk, source listing, or personal drawing is included, and the repository license does not cover the underlying game.  The two [compact placement fixtures](skills/game-map-description/assets/layout/compact-transfer/README.md) are original synthetic data dedicated under [CC0-1.0](skills/game-map-description/assets/layout/compact-transfer/LICENSE.txt).

## Analyzed formats and signatures

The p-code tools include bounded compiler/runtime recognition data and format knowledge, not complete compiler distributions.  A matching signature is evidence within its stated contract, not proof of ownership, a license grant for the recognized program, or permission to redistribute a supplied input.

Commercial games, compiler media, private captures, and private corpus evidence are not supplied merely because these tools can analyze them.  Use your own authorized inputs and preserve relevant rights and notices in any derived delivery.

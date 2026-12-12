# Retro Archaeology Skills

Reusable AI-agent skills for reverse engineering 6502 and Commodore 64 software—code, game mechanics, compiled BASIC, disk formats, and ROMs.

Based on the [CRX 2026 presentation](https://www.youtube.com/watch?v=Sk_Qlxa3ITU).

These skills are a work in progress, but give your agent a substantial head start over starting from scratch.

## Getting started

These skills are **harness- and model-agnostic**: readable workflows with supporting tools, not a plugin tied to one AI product.

Download or clone the whole repository, then ask your agent:

> Read README.md and IMPORTING-SKILLS.md, and incorporate these skills into this harness.

The [import handoff](IMPORTING-SKILLS.md) guides the importing AI through skill discovery, setup, and quick checks. Automatic discovery varies by harness; pointing it at that file works without assuming a particular installation convention. Keep the repository intact so references and shared tools remain available.

The separate [VICE/ROM handoff](IMPORTING-VICE-ROMS.md) covers optional emulator and ROM acquisition.

For optional agent-controlled live debugging, see [RetroDebugger MCP setup](skills/retrodebugger-windows-build/references/mcp-getting-started.md).  Prefer a suitable prebuilt release; use the Windows-build skill only when a source build is needed.  Offline analysis and other appropriate debugger workflows do not require RetroDebugger, MCP, or Windows.

## Try a worked example

These examples use original fixtures.  Each page gives the working directory, commands, and expected result.

| Question | What to look for |
|---|---|
| [Can I save one byte in a 6502 routine?](skills/6502-size-reduction/references/first-block.md) | Follow a six-byte PRG from disassembly to two callers.  Only one can discard Y. |
| [Do these relocated routines match?](skills/6502-code-reuse/references/synthetic-example.md) | A load and a store still refer to the same state even though their addresses and instruction lengths changed. |
| [Can the program be decoded but not identified?](skills/pcode-disassembly/references/reconstruction-tools.md#blitz-first-run) | A synthetic BLITZ object has a valid layout but no matching runtime.  Automatic reconstruction should refuse it. |
| [Which bytes does a Forth word read?](skills/6502-forth-reversing/example.md) | Check both paths for all 256 inputs.  Passing over an operand isn't necessarily reading it. |
| [Why isn't this room a dead end?](skills/game-map-description/SKILL.md#try-the-example) | Build a five-room worksheet and follow a forced transition from a room without directional exits. |
| [What does a SID register snapshot miss?](skills/c64-music-extraction/examples/ordered-capture/README.md#turn-these-writes-into-editable-midi) | Follow eight notes from ordered writes to editable Type 1 MIDI, including the silence after the last release. |

## Skills

| Skill | What it does |
|---|---|
| [6502-disassembly](skills/6502-disassembly/SKILL.md) | Identifies code and data, and follows 6502 control flow. |
| [6502-commenting](skills/6502-commenting/SKILL.md) | Explains assembly code's purpose, state, and calling conventions. |
| [6502-code-reuse](skills/6502-code-reuse/SKILL.md) | Finds shared or transformed routines while separating similarity from provenance. |
| [6502-size-reduction](skills/6502-size-reduction/SKILL.md) | Finds smaller implementations and checks their behavioral assumptions. |
| [6502-forth-reversing](skills/6502-forth-reversing/SKILL.md) | Follows threaded Forth words through their dictionary entries, data, and native code. |
| [c64-graphics-extraction](skills/c64-graphics-extraction/SKILL.md) | Recovers VIC-II graphics as reusable bytes and images, and reconstructs animations from measured poses and timing. |
| [c64-music-extraction](skills/c64-music-extraction/SKILL.md) | Recovers SID and TED performances, exports editable MIDI, LilyPond, and MusicXML, and packages C64 players as SID files. |
| [hvsc-submission](skills/hvsc-submission/SKILL.md) | Checks the current High Voltage SID Collection and prepares new rips, fixes, or STIL corrections for review. |
| [game-mechanics-reversing](skills/game-mechanics-reversing/SKILL.md) | Recovers game rules and state transitions from code and observations. |
| [game-map-description](skills/game-map-description/SKILL.md) | Checks room connections and generates worksheets and candidate Trizbort maps. |
| [pcode-disassembly](skills/pcode-disassembly/SKILL.md) | Identifies and decodes supported C64 compiled-BASIC formats. |
| [c64-disk-preservation-cracking](skills/c64-disk-preservation-cracking/SKILL.md) | Preserves disk evidence and analyzes supported formats and copy protection. |
| [c64-rom-reference](skills/c64-rom-reference/SKILL.md) | Provides ROM and hardware references, plus ROM identity checks. |
| [c64-basic-v2-rnd-analysis](skills/c64-basic-v2-rnd-analysis/SKILL.md) | Explores exact C64 BASIC V2 random-number behavior and its limits. |
| [retrodebugger-windows-build](skills/retrodebugger-windows-build/SKILL.md) | Optional Windows source-build workflow, portable build-log analysis, and MCP setup/readiness guidance. |
| [github-issue-writing](skills/github-issue-writing/SKILL.md) | Turns reproduction evidence into an issue, pull request, or comment for review without posting it. |

## Model-provider access

Legitimate reverse engineering and copy-protection analysis can still trigger model-provider safety refusals.  If using OpenAI, review its [Daybreak programs](https://openai.com/daybreak/) and [current API requirements](https://developers.openai.com/api/docs/guides/daybreak).  You may need approved access for your chosen model and a client that correctly supports it; Daybreak Blue approval alone is not sufficient for every model.  Enrollment or an API parameter does not grant unrestricted access or guarantee that requests will be accepted.

These skills remain model- and harness-agnostic and do not require OpenAI or Daybreak.  Keep the legitimate preservation purpose explicit, and use documented provider/client support to investigate refusals rather than concealing intent or circumventing restrictions.

## Requirements and license

Python tools need Python 3.10+. See [TESTING.md](TESTING.md) for additional prerequisites and checks. ROM images are not bundled.

Original material is [MIT-licensed](LICENSE); third-party and ROM-derived material has the qualifications recorded in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Acknowledgments

This collection was prepared using the Pi coding harness and OpenAI models, with human review and curation by David Youd.

## Contributions

This repository is **not accepting pull requests**.

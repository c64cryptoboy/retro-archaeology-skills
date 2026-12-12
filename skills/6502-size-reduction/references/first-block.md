# From a PRG to a one-byte saving

Can you replace `LDY #$42; TYA; RTS` with `LDA #$42; RTS`?  Both return the same accumulator, but only one returns a known Y.  The answer depends on the caller.

This original NMOS 6502 example has one entry, no interior callers, no code read as data, no interrupts or other observers, and a normal return stack.  The caller permits an earlier return.  These are properties of this example, **not** facts inferred by the tools.

## 1. Find the block

Run these snippets in the same POSIX shell from the repository root.  Use a fresh scratch directory, and stop if any command fails.  The reducer refuses existing output files.

```sh
work=$(mktemp -d)
printf 'Evidence: %s\n' "$work"
python3 -B - "$work" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
prg = bytes.fromhex("00 80  A0 42 98 60")
with Path(sys.argv[1], "demo.prg").open("xb") as f:
    f.write(prg)
print("PRG:", sha256(prg).hexdigest())
PY
python3 -B shared/6502/cfg6502.py "$work/demo.prg" --entry 0x8000
```

The [disassembly](../../6502-disassembly/SKILL.md) starts at `$8000`, not at file offset zero.  The two-byte little-endian header is the load address.  The listing should have three instructions:

| PC | Bytes | Effect |
|---|---|---|
| `$8000` | `A0 42` | Set Y to `$42`. |
| `$8002` | `98` | Copy Y to A.  N and Z are both clear. |
| `$8003` | `60` | Return to the caller. |

## 2. Write the caller contract

A useful [routine comment](../../6502-commenting/SKILL.md) is “return `$42` in A **and Y**.”  A caller that does `STY $20` immediately after the call needs that guarantee.  With entry Y equal to zero, the shorter version would store zero instead of `$42`.

For a second caller, suppose **only A** is used and all other modeled outputs are disposable.  For example, it stores A and then replaces Y without reading it.  With ordinary timing, that caller can accept the shorter routine.  On an unknown program, inspect **all** callers before making this claim.

## 3. Compare the contracts

Extract and hash just the reviewed block.  This example uses the entire payload.  Real PRGs may contain data and other routines.

```sh
hash=$(python3 -B - "$work" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
work = Path(sys.argv[1])
prg = (work / "demo.prg").read_bytes()
if prg != bytes.fromhex("00 80 A0 42 98 60"):
    raise SystemExit("not the reviewed example")
with (work / "block.bin").open("xb") as f:
    f.write(prg[2:])
print(sha256(prg[2:]).hexdigest())
PY
)
reduce_demo() {
    label=$1
    shift
    python3 -B skills/6502-size-reduction/tools/reduce6502.py \
        "$work/block.bin" "$work/$label.bin" --report "$work/$label.json" \
        --expected-sha256 "$hash" --base-address 0x8000 --timing-policy ordinary \
        --assert-no-interior-entries --assert-no-code-as-data "$@"
}
reduce_demo conservative
reduce_demo accumulator --terminal-live A
od -An -tx1 "$work/conservative.bin"
od -An -tx1 "$work/accumulator.bin"
```

Expect `a0 42 98 60` (10 nominal cycles including RTS) and `a9 42 60` (8 cycles).  Compare `contract.terminalLive` and `summary` in the two JSON files.  Omitting the option protects all modeled outputs.  Supplying the option **without names** declares none live.

Stop here: these are raw blocks, not replacement PRGs.  Changing the size inside a larger image needs [separate integration checks](whole-image-integration-v2.md).  The two assertion flags record your promises; they don't prove them.

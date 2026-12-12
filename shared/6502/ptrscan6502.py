#!/usr/bin/env python3
"""Find consecutive little-endian pointer-table candidates in a PRG.

Candidates are evidence only: tables can resemble data, and data can resemble tables.
"""
import argparse
from analysis6502 import cli_prg, read_json, dump


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('prg'); p.add_argument('--min-run', type=int, default=3)
    p.add_argument('--cfg-json', help='cfg6502 --json output; ranks pointers to its decoded instructions')
    args = p.parse_args()
    if args.min_run < 1:
        p.error('--min-run must be positive')
    base, mem = cli_prg(p, args.prg)
    end = base + len(mem)
    code = set()
    if args.cfg_json:
        # The CFG retains failed decodes to explain why traversal stopped.
        code = {ins['pc'] for ins in read_json(args.cfg_json)['instructions']
                if not ins.get('invalid') and not ins.get('truncated')}
    candidates = []
    for start in range(len(mem) - args.min_run * 2 + 1):
        # Skip suffixes of the same run, never the other byte alignment.
        # Each word belongs to just one maximal run on its alignment.
        if start >= 2 and base <= (mem[start - 2] | mem[start - 1] << 8) < end:
            continue
        values = []
        while start + (len(values) + 1) * 2 <= len(mem):
            i = start + len(values) * 2
            value = mem[i] | mem[i + 1] << 8
            if not base <= value < end: break
            values.append(value)
        if len(values) >= args.min_run:
            hits = sum(value in code for value in values)
            candidates.append({'address': base + start, 'count': len(values), 'targets': values,
                               'codeTargetCount': hits,
                               'confidence': 'high' if code and hits == len(values) else 'candidate'})
    dump({'loadAddress': base, 'candidates': candidates,
          'warning': 'Do not classify a region as a table solely from this scan.'})
if __name__ == '__main__': main()

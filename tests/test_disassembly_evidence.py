"""Offline CLI regressions for instruction bytes, C64 mapping, and NMOS indirect JMP."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'shared/6502'


class DisassemblyEvidenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cwd = Path(tmp.name)

    def cli(self, script, *args):
        output = subprocess.check_output([sys.executable, '-B', str(TOOLS / script), *args],
                                         cwd=self.cwd, text=True)
        return json.loads(output)

    def test_diff_cfg_spans_and_trace_points(self):
        # LDA #$10; RTS; one data byte.  Change the opcode, operand, and data.
        (self.cwd / 'before.prg').write_bytes(bytes.fromhex('00 20 a9 10 60 00'))
        (self.cwd / 'after.prg').write_bytes(bytes.fromhex('00 20 a2 11 60 01'))
        graph = self.cli('cfg6502.py', 'before.prg', '--entry', '0x2000', '--json')
        (self.cwd / 'cfg.json').write_text(json.dumps(graph))
        (self.cwd / 'trace.json').write_text(json.dumps({'executedPcs': [0x2000]}))
        for option, source, expected in [('--cfg-json', 'cfg.json', [0x2000, 0x2001]),
                                         ('--executed-json', 'trace.json', [0x2000])]:
            with self.subTest(source=source):
                diff = self.cli('code-write-diff.py', 'before.prg', 'after.prg', option, source)
                self.assertEqual([c['address'] for c in diff['changes']], [0x2000, 0x2001, 0x2003])
                self.assertEqual([c['address'] for c in diff['changedExecutedOrCode']], expected)

    def test_invalid_and_truncated_cfg_entries_do_not_establish_code(self):
        # Invalid opcode at $2000; truncated JSR at the separate entry $2001.
        (self.cwd / 'before.prg').write_bytes(bytes.fromhex('00 20 02 20 aa'))
        (self.cwd / 'after.prg').write_bytes(bytes.fromhex('00 20 ea ea ea'))
        graph = self.cli('cfg6502.py', 'before.prg', '--entry', '0x2000', '--entry', '0x2001', '--json')
        (self.cwd / 'cfg.json').write_text(json.dumps(graph))
        diff = self.cli('code-write-diff.py', 'before.prg', 'after.prg', '--cfg-json', 'cfg.json')
        self.assertEqual(diff['changedExecutedOrCode'], [])

    def test_ptrscan_counts_only_complete_cfg_instructions(self):
        # Three pointers to separate entries.  Compare RTS, invalid, and
        # truncated JSR against three complete instructions that also stop flow.
        table = bytes.fromhex('00 20  06 20  07 20  08 20')
        for body, expected in [('60 02 20 aa', (1, 'candidate')), ('60 00 60', (3, 'high'))]:
            with self.subTest(body=body):
                (self.cwd / 'table.prg').write_bytes(table + bytes.fromhex(body))
                graph = self.cli('cfg6502.py', 'table.prg', '--entry', '0x2006',
                                 '--entry', '0x2007', '--entry', '0x2008', '--json')
                (self.cwd / 'cfg.json').write_text(json.dumps(graph))
                scan = self.cli('ptrscan6502.py', 'table.prg', '--cfg-json', 'cfg.json')
                run, = scan['candidates']
                self.assertEqual(run['targets'], [0x2006, 0x2007, 0x2008])
                self.assertEqual((run['codeTargetCount'], run['confidence']), expected)
                subprocess.run([sys.executable, '-B', str(TOOLS / 'disassembly-report.py'),
                                'cfg.json', '--output', 'report.md'], cwd=self.cwd, check=True)
                report = (self.cwd / 'report.md').read_text()
                self.assertIn(f"- Recursively reached instructions: {expected[0]}\n", report)
                self.assertIn("## Static control-flow evidence", report)

    def test_ptrscan_preserves_overlapping_opposite_alignment(self):
        # Four words include three RTS hits.  Starting one byte later gives
        # three hits out of three, not a suffix of the first table.
        (self.cwd / 'table.prg').write_bytes(bytes.fromhex('59 60  59 60 60 60 60 60 60 60'))
        graph = self.cli('cfg6502.py', 'table.prg', '--entry', '0x6060', '--json')
        (self.cwd / 'cfg.json').write_text(json.dumps(graph))
        runs = self.cli('ptrscan6502.py', 'table.prg', '--cfg-json', 'cfg.json')['candidates']
        self.assertEqual([(r['address'], r['targets'], r['codeTargetCount'], r['confidence'])
                          for r in runs], [(0x6059, [0x6059] + [0x6060] * 3, 3, 'candidate'),
                                           (0x605a, [0x6060] * 3, 3, 'high')])

    def test_ptrscan_returns_maximal_runs_on_both_sides_of_gap(self):
        body = bytes([0x20]) * 10 + b'\xff\xff' + bytes([0x20]) * 6
        (self.cwd / 'table.prg').write_bytes(b'\x20\x20' + body)
        runs = self.cli('ptrscan6502.py', 'table.prg')['candidates']
        self.assertEqual([(r['address'], r['count']) for r in runs],
                         [(0x2020, 5), (0x2021, 4), (0x202c, 3)])

    def test_vic_report_requires_visible_io(self):
        ram = bytearray(65536)
        ram[0], ram[0xdd00], ram[0xd018] = 0x2f, 3, 0x14
        ram[0xd011], ram[0xd016] = 0x1b, 8
        visible = {'dd00': 3, 'd011': 0x1b, 'd016': 8, 'd018': 0x14,
                   'bank': 0, 'screenAddress': 0x0400, 'charsetAddress': 0x1000}
        for port, io_visible in [(0x37, True), (0x34, False)]:
            with self.subTest(port=port):
                ram[1] = port
                (self.cwd / 'snapshot.bin').write_bytes(ram)
                state = self.cli('c64-state-report.py', 'snapshot.bin')
                self.assertIs(state['cpuPort']['ioVisible'], io_visible)
                self.assertEqual(state['vic'], visible if io_visible else dict.fromkeys(visible))

    def test_nmos_indirect_jump_writer_addresses(self):
        # Absolute stores to $12FF, $1200, and $1300, then JMP ($12xx).
        prefix = bytes.fromhex('00 20 8d ff 12 8d 00 12 8d 00 13 6c')
        for lo, expected in [(0xff, [(0x2000, 'low'), (0x2003, 'high')]),
                             (0xfe, [(0x2000, 'high')])]:
            with self.subTest(pointer_low=lo):
                (self.cwd / 'jump.prg').write_bytes(prefix + bytes([lo, 0x12]))
                site, = self.cli('indirect-flow6502.py', 'jump.prg')['indirectJumpSites']
                self.assertEqual([(w['pc'], w['byte']) for w in site['staticPointerByteWrites']], expected)


if __name__ == '__main__':
    unittest.main()

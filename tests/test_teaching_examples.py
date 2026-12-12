"""Exercise self-contained worked examples that aren't unittest discovery suites."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TeachingExamples(unittest.TestCase):
    def test_offline_examples(self):
        # Explicit allowlist: nearby exercises also accept external tools or images.
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'shared' / '6502'))
        env.pop('PYTHONOPTIMIZE', None)  # check_sprite.py uses plain assertions.
        for example in (
            '6502-commenting/scripts/check_returns.py',
            '6502-disassembly/scripts/check_dispatch.py',
            '6502-disassembly/scripts/check_fetch_witness.py',
            '6502-disassembly/scripts/stack_lookback_check.py',
            'c64-disk-preservation-cracking/scripts/check_bam.py',
            'c64-rom-reference/scripts/check_bitmap.py',
            'game-mechanics-reversing/scripts/check_sprite.py',
        ):
            with self.subTest(example=example):
                result = subprocess.run([sys.executable, '-B', str(ROOT / 'skills' / example)],
                                        cwd=ROOT, env=env, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

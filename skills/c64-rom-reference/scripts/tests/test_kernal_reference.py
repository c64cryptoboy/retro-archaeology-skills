"""Check the published labels, and cross-check their targets if KERNAL is installed."""

import hashlib
import os
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))
from rom_manifest import ROMS

# Public jump slot, internal target in revision 901227-03.
DIRECT_JUMPS = {
    "TALK": (0xFFB4, 0xED09), "LISTEN": (0xFFB1, 0xED0C),
    "SECND": (0xFF93, 0xEDB9), "TKSA": (0xFF96, 0xEDC7),
    "CIOUT": (0xFFA8, 0xEDDD), "UNTLK": (0xFFAB, 0xEDEF),
    "UNLSN": (0xFFAE, 0xEDFE), "ACPTR": (0xFFA5, 0xEE13),
    "SCREEN": (0xFFED, 0xE505), "PLOT": (0xFFF0, 0xE50A),
    "SCNKEY": (0xFF9F, 0xEA87),
}


class KernalReferenceTests(unittest.TestCase):
    def test_tables_and_quick_reference(self):
        doc = (SKILL / "references" / "kernal-symbols.md").read_text(encoding="utf-8")
        for name, (slot, target) in DIRECT_JUMPS.items():
            with self.subTest(name=name):
                self.assertIn(f"| `${slot:04X}` | `{name}` |", doc)
                self.assertIn(f"| `${target:04X}` | `{name}_INTERNAL` |", doc)
                self.assertIn(f"\n${target:04X} {name} internal\n", doc)
        self.assertNotIn("| `$E87C` | `PLOT_INTERNAL` |", doc)
        self.assertNotIn("$E505 CHRIN", doc)
        for address, symbol, summary in (
            ("FF48", "IRQ_ENTRY", "hardware IRQ/BRK entry"),
            ("FEBC", "RESTORE_RTI", "restore registers and RTI"),
            ("E4DA", "STORE_CURRENT_COLOR", "store current color"),
            ("E6B6", "ADVANCE_CURSOR", "advance cursor"),
            ("E716", "CHROUT_SCREEN", "screen CHROUT path"),
            ("E8EA", "SCROLL_UP", "scroll screen up"),
            ("E9F0", "SET_SCREEN_ROW_PTR", "set screen row pointer"),
            ("EA61", "IRQ_CASSETTE", "IRQ cassette check"),
            ("EA81", "IRQ_EXIT", "IRQ exit"),
        ):
            self.assertIn(f"| `${address}` | `{symbol}` |", doc)
            self.assertIn(f"\n${address} {summary}\n", doc)

    def test_editor_entries(self):
        rows = (SKILL / "references" / "kernal-symbols.md").read_text(encoding="utf-8").splitlines()
        for address, symbol in (
            ("E544", "CLEAR_SCREEN"),
            ("E566", "HOME_CURSOR"),
            ("E56C", "UPDATE_LOGICAL_LINE"),
            ("E5B4", "DEQUEUE_KEY"),
            ("E632", "CHRIN_EDITOR"),
        ):
            with self.subTest(address=address):
                labels = [row.split("|")[2].strip() for row in rows if row.startswith(f"| `${address}` |")]
                self.assertEqual(labels, [f"`{symbol}`"])

    def test_targets_in_supplied_kernal(self):
        rom = ROMS["kernal"]
        path = Path(os.environ.get("C64_ROM_DIR", SKILL / "assets" / "roms")) / rom.filename
        if not path.exists():
            self.skipTest("optional kernal.bin not installed")
        data = path.read_bytes()
        self.assertEqual(len(data), rom.size)
        self.assertEqual(hashlib.sha256(data).hexdigest(), rom.sha256)

        def at(address, size):
            offset = address - rom.base
            return data[offset:offset + size]

        for name, (slot, target) in DIRECT_JUMPS.items():
            with self.subTest(name=name):
                jump = at(slot, 3)
                self.assertEqual(jump[0], 0x4C)  # JMP absolute
                self.assertEqual(int.from_bytes(jump[1:], "little"), target)

        # SCREEN returns X=40, Y=25.  PLOT branches on carry past the setter.
        self.assertEqual(at(0xE505, 5), bytes.fromhex("A2 28 A0 19 60"))
        self.assertEqual(at(0xE50A, 9), bytes.fromhex("B0 07 86 D6 84 D3 20 6C E5"))
        self.assertEqual(at(0xE513, 5), bytes.fromhex("A6 D6 A4 D3 60"))

        entry = int.from_bytes(at(0xFFFE, 2), "little")
        self.assertEqual(entry, 0xFF48)
        self.assertEqual(at(entry, 5), bytes.fromhex("48 8A 48 98 48"))  # save A, X, Y
        restore_rti = bytes.fromhex("68 A8 68 AA 68 40")
        self.assertEqual(at(0xFEBC, 6), restore_rti)
        self.assertEqual(at(0xEA81, 6), restore_rti)
        self.assertNotEqual(at(entry, 6), restore_rti)

        # GETIN checks for a queued key.  CHROUT selects screen output for device 3.
        self.assertEqual(at(0xF142, 8), bytes.fromhex("A5 C6 F0 0F 78 4C B4 E5"))
        self.assertEqual(at(0xF1CA, 11), bytes.fromhex("48 A5 9A C9 03 D0 04 68 4C 16 E7"))
        # The IRQ calls SCNKEY's target, then reads CIA1 ICR before restoring registers.
        self.assertEqual(at(0xEA7B, 6), bytes.fromhex("20 87 EA AD 0D DC"))

        # CLR and HOME enter separately.  CLR calls the row fill for X=24 down to 0.
        self.assertEqual(at(0xE86E, 3), bytes.fromhex("20 44 E5"))
        self.assertEqual(at(0xE78F, 3), bytes.fromhex("20 66 E5"))
        self.assertEqual(at(0xE544, 5), bytes.fromhex("AD 88 02 09 80"))
        self.assertEqual(at(0xE55E, 8), bytes.fromhex("A2 18 20 FF E9 CA 10 FA"))
        self.assertEqual(at(0xE9FF, 2), bytes.fromhex("A0 27"))
        self.assertEqual(at(0xEA07, 10), bytes.fromhex("20 DA E4 A9 20 91 D1 88 10 F6"))
        self.assertEqual(at(0xE4DA, 6), bytes.fromhex("AD 86 02 91 F3 60"))

        # HOME zeros column and row, then falls into the linked-line code also used by PLOT.
        self.assertEqual(at(0xE566, 6), bytes.fromhex("A0 00 84 D3 84 D6"))
        self.assertEqual(at(0xE56C, 13), bytes.fromhex("A6 D6 A5 D3 B4 D9 30 08 18 69 28 85 D3"))
        self.assertEqual(at(0xE58C, 5), bytes.fromhex("85 D5 4C 24 EA"))

"""Check BASIC input references against the stock statement table and scanner."""

import hashlib
import os
from pathlib import Path
import sys
import unittest

SKILL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILL / "scripts"))
from rom_manifest import ROMS


def lines(name):
    return (SKILL / "references" / name).read_text(encoding="utf-8").splitlines()


class BasicInputReferenceTests(unittest.TestCase):
    def rom(self, name):
        rom = ROMS[name]
        path = Path(os.environ.get("C64_ROM_DIR", SKILL / "assets" / "roms")) / rom.filename
        data = path.read_bytes()
        self.assertEqual(len(data), rom.size)
        self.assertEqual(hashlib.sha256(data).hexdigest(), rom.sha256)
        return data

    def test_get_references(self):
        basic = lines("basic-symbols.md")
        kernal = lines("kernal-symbols.md")
        self.assertTrue(any(row.startswith("| `$AB7B` | `GET` |") for row in basic), "Missing GET handler")
        self.assertIn("| `$AB7B` | GET |", basic)
        self.assertIn("$AB7B GET", basic)
        self.assertNotIn("GET", next(row for row in basic if row.startswith("LOAD, SAVE,")))
        self.assertNotIn("$E20E GET statement", kernal)
        for address, name in (("E124", "GETIN_BASIC"), ("E200", "COMBYT"), ("E206", "CHECK_MORE"),
                              ("E20E", "REQUIRE_COMMA_ARG"), ("E219", "OPEN_CLOSE_PARAMS")):
            with self.subTest(address=address):
                labels = [row.split("|")[2].strip() for row in kernal if row.startswith(f"| `${address}` |")]
                self.assertEqual(labels, [f"`{name}`"])

    def test_chrgot_references(self):
        rows = [row for row in lines("c64-rom-workspace.md") if row.startswith(("| `$0079` |", "$0079 CHRGOT"))]
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertIn("no initial increment", row.lower())
            self.assertIn("skips spaces", row.lower())

    def test_get_dispatch_and_input_path(self):
        basic, kernal = self.rom("basic"), self.rom("kernal")
        slot = 0xA00C + 2 * (0xA1 - 0x80) - ROMS["basic"].base
        self.assertEqual(int.from_bytes(basic[slot:slot + 2], "little") + 1, 0xAB7B)
        self.assertEqual(basic[0xC35:0xC38], bytes.fromhex("20 24 E1"))  # JSR $E124
        self.assertEqual(kernal[0x124:0x127], bytes.fromhex("20 E4 FF"))  # JSR GETIN
        self.assertEqual(kernal[0x200:0x206], bytes.fromhex("20 0E E2 4C 9E B7"))
        self.assertEqual(kernal[0x206:0x20E], bytes.fromhex("20 79 00 D0 02 68 68 60"))
        self.assertEqual(kernal[0x20E:0x219], bytes.fromhex("20 FD AE 20 79 00 D0 F7 4C 08 AF"))
        for caller in (0x1BE, 0x1C7):  # OPEN and CLOSE
            self.assertEqual(kernal[caller:caller + 3], bytes.fromhex("20 19 E2"))

    def test_chrgot_space_vs_digit(self):
        kernal = self.rom("kernal")
        # Startup copies $E3A2 to $0073.  CHRGOT starts at the LDA, after both INCs.
        self.assertEqual(kernal[0x3E0:0x3EA], bytes.fromhex("A2 1C BD A2 E3 95 73 CA 10 F8"))
        scan = kernal[0x3A2:0x3BA]
        self.assertEqual(scan[:9], bytes.fromhex("E6 7A D0 02 E6 7B AD 60 EA"))
        self.assertEqual(scan[9:16], bytes.fromhex("C9 3A B0 0A C9 20 F0"))
        target = 0x0073 + 17 + int.from_bytes(scan[16:17], "little", signed=True)
        self.assertEqual(target, 0x0073)
        # Both controls reach CMP #$20.  Only equality takes BEQ back to INC TXTPTR.
        for text, expected in ((b" 7", 1), (b"7", 0)):
            self.assertLess(text[0], scan[10])
            offset = 1 if text[0] == scan[14] else 0
            self.assertEqual(offset, expected)
            self.assertEqual(text[offset], ord("7"))

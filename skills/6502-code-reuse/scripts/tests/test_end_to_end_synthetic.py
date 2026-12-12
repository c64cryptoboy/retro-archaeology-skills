import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from calibrate_reuse6502 import build_lock
from make_region_manifest6502 import create_manifest
from render_alignment6502 import render_table, select_match
from reuse_align6502 import analyze_manifests, render_markdown
from run_locked_reuse6502 import run_locked
from reuse_fixture import complete_calibration


LEFT = bytes.fromhex(
    "a510 290f 8511 a612 e8 8612 c908 d0f3 "
    "a000 b120 8513 c8 b120 8514 a513 18 6514 8515 60"
)
RIGHT = bytes.fromhex(
    "ad0040 290f 8d0140 ae0240 e8 8e0240 c908 d0f0 "
    "a000 b150 8d0340 c8 b150 8d0440 ad0340 18 6d0440 8d0540 60"
)


class EndToEndSyntheticTest(unittest.TestCase):
    def test_relocated_branch_without_a_base_does_not_claim_a_cpu_target(self):
        # Both branches target two bytes before the captured fragment.
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name, base, code in (
                ("raw", None, "a510 290f 8511 a612 e8 8612 c908 d0ef 60"),
                ("mapped", 0x8000, "ad0040 290f 8d0140 ae0240 e8 8e0240 c908 d0eb 60"),
            ):
                source = root / f"{name}.bin"
                source.write_bytes(bytes.fromhex(code))
                create_manifest(source, root / name, name, base_address=base)
            report = analyze_manifests(root / "raw/regions.json", root / "mapped/regions.json")
        _, match = select_match(report)
        table = render_table(match, "RAW", "MAPPED")
        self.assertNotIn("$FFFE", table)
        self.assertEqual(table.splitlines()[1].split(),
                         ["Offset", "Operator", "Operand", "|", "Address", "Operator", "Operand"])
        branch = next(line for line in table.splitlines() if "BNE" in line)
        self.assertEqual(branch.split(), ["$000D", "BNE", "next-17", "|", "$8011", "BNE", "$7FFE"])

        pair = next(col for col in match["columns"] if col["left"] and col["left"]["mode"] == "rel")
        raw, mapped = pair["left"], pair["right"]
        self.assertEqual((raw["address"], raw["offset"], raw["operand"]), (None, 13, 0xEF))
        self.assertEqual(mapped["text"], "BNE $7FFE")
        with self.subTest(output="JSON"):
            self.assertEqual(raw["text"], "BNE next-17")

        markdown = render_markdown(report)
        with self.subTest(output="Markdown"):
            self.assertIn("offset $000D d0ef", markdown)
            self.assertIn("BNE next-17", markdown)
            self.assertNotIn("BNE $FFFE", markdown)
            self.assertIn("BNE $7FFE", markdown)

        raw["text"] = "BNE $FFFE"  # Old reports used the offset as a PC.
        self.assertEqual(render_table(match, "RAW", "MAPPED"), table)
        self.assertEqual(render_markdown(report), markdown)
        self.assertEqual(raw["text"], "BNE $FFFE")

    def test_raw_manifests_find_probable_relocated_routine(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            left_raw = root / "left.bin"
            right_raw = root / "right.bin"
            left_raw.write_bytes(LEFT)
            right_raw.write_bytes(RIGHT)
            create_manifest(left_raw, root / "left", "left-main", base_address=0x2000)
            create_manifest(right_raw, root / "right", "right-main", base_address=0x8000)
            report = analyze_manifests(
                root / "left/regions.json",
                root / "right/regions.json",
                seed_instruction_count=8,
                max_seed_clusters=50,
                max_reported_matches=20,
            )
            aggregate = report["comparisons"][0]["aggregate"]
            self.assertGreaterEqual(aggregate["probableSharedRoutines"], 1)
            self.assertGreaterEqual(aggregate["uniqueLeftBytes"], len(LEFT) - 1)
            match = report["comparisons"][0]["matches"][0]
            self.assertGreaterEqual(match["metrics"]["relationalExact"], 16)
            self.assertEqual(match["metrics"]["different"], 0)

            calibration, _ = complete_calibration(root)
            self.assertTrue(calibration["stage3GatePassed"], calibration["gateFailures"])
            calibration_path = root / "calibration.json"
            lock_path = root / "lock.json"
            calibration_path.write_text(json.dumps(calibration))
            lock = build_lock(calibration, calibration_path, lock_path)
            lock_path.write_text(json.dumps(lock))
            locked_report = run_locked(
                lock_path,
                root / "left/regions.json",
                root / "right/regions.json",
            )
            self.assertEqual(
                locked_report["overallEvidence"]["classification"],
                "limited-shared-routine-evidence",
            )


if __name__ == "__main__":
    unittest.main()

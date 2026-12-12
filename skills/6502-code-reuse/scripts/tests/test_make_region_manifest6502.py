import json
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from anchor_scan6502 import load_regions
from make_region_manifest6502 import create_manifest
from region_manifest import ManifestError, validate_manifest


class RawManifestTests(unittest.TestCase):
    def test_wraps_raw_binary_with_address_and_mask(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "capture.bin"
            mask = root / "capture.mask"
            output = root / "out"
            source.write_bytes(bytes.fromhex("a9 01 85 10 60"))
            mask.write_bytes(b"\xff\xff\xff\xff\x00")
            manifest = create_manifest(
                source,
                output,
                "synthetic-main",
                base_address=0x8000,
                known_mask=mask,
            )
            validate_manifest(manifest, output)
            reloaded = json.loads((output / "regions.json").read_text())
            validate_manifest(reloaded, output)
            region = reloaded["regions"][0]
            self.assertEqual(region["baseAddress"], 0x8000)
            self.assertEqual(region["size"], 5)
            self.assertEqual(region["knownMask"]["path"], "synthetic-main.known.mask")

    def test_loaded_cpu_range_must_fit_through_ffff(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "capture.bin"
            source.write_bytes(bytes.fromhex("a9 01 60"))
            output = root / "out"
            manifest = create_manifest(source, output, "code", base_address=0xFFFD)
            path = output / "regions.json"
            load_regions(path)

            # Change only the claimed mapping, not the bytes or their hash.
            for base in (0xFFFE, 0x18000):
                with self.subTest(base=base):
                    manifest["regions"][0]["baseAddress"] = base
                    path.write_text(json.dumps(manifest))
                    with self.assertRaisesRegex(ManifestError, "16-bit"):
                        load_regions(path)

    def test_large_offset_only_region_cannot_be_mapped_at_zero(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "capture.bin"
            source.write_bytes(bytes(0x10001))
            create_manifest(source, root / "raw", "data")
            load_regions(root / "raw" / "regions.json")
            with self.assertRaisesRegex(ManifestError, "16-bit"):
                create_manifest(source, root / "mapped", "data", base_address=0)
            self.assertFalse((root / "mapped" / "data.bin").exists())

    def test_rejects_empty_region(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "empty.bin"
            source.write_bytes(b"")
            with self.assertRaisesRegex(ValueError, "must not be empty"):
                create_manifest(source, root / "out", "empty-region")


if __name__ == "__main__":
    unittest.main()

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from source_probe import ProbeError, probe


class SourceProbeTests(unittest.TestCase):
    def test_native_extension_is_candidate_not_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.b3d"
            path.write_bytes(b"not-a-decoded-bazis-file")
            result = probe(path)
            self.assertEqual(result["source"]["format_candidate"], "native_b3d")
            self.assertEqual(result["identity"]["identity_status"], "unresolved")
            self.assertIsNone(result["identity"]["build"])

    def test_xml_root_is_only_a_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.xml"
            path.write_bytes(b'<?xml version="1.0"?><Specification/>')
            result = probe(path)
            self.assertEqual(result["source"]["xml_root_name_candidate"], "Specification")
            self.assertEqual(result["source"]["format_candidate"], "production_xml_candidate")
            self.assertEqual(result["identity"]["vendor"], "unknown")

    def test_unknown_extension_stays_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.bin"
            path.write_bytes(b"B3D")
            result = probe(path)
            self.assertEqual(result["source"]["format_candidate"], "unknown")

    def test_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "real.b3d"
            target.write_bytes(b"content")
            link = Path(tmp) / "alias.b3d"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation unavailable")
            with self.assertRaises(ProbeError) as ctx:
                probe(link)
            self.assertEqual(ctx.exception.code, "symlink_not_allowed")

    def test_missing_source_is_diagnostic(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ProbeError) as ctx:
                probe(Path(tmp) / "missing.b3d")
            self.assertEqual(ctx.exception.code, "source_read_failed")


if __name__ == "__main__":
    unittest.main()

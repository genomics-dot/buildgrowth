import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

TOOL = pathlib.Path(__file__).with_name("buildgrowth.py").resolve()


class Integration(unittest.TestCase):
    def test_build_artifacts_and_failed_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "old").write_bytes(b"abc")
            (root / "external").symlink_to(TOOL.parent, target_is_directory=True)
            program = """from pathlib import Path
Path('old').unlink()
Path('dist').mkdir()
Path('dist/output').write_bytes(b'x' * 8192)
print('build stdout')
raise SystemExit(7)"""
            proc = subprocess.run([sys.executable, str(TOOL), "--json", "--", sys.executable,
                                   "-c", program], cwd=tmp, text=True, capture_output=True)
            report = json.loads(proc.stderr)
            self.assertEqual((proc.returncode, report["exit_code"]), (7, 7))
            self.assertEqual(proc.stdout.strip(), "build stdout")
            self.assertEqual(report["file_bytes_change"], 8189)
            self.assertEqual(report["paths"], [{"path":"dist","change_bytes":8192},
                                               {"path":"old","change_bytes":-3}])
            self.assertEqual(report["skipped_after"], 0)

    def test_no_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([sys.executable, str(TOOL), "--root", tmp, "--json",
                                   "--", sys.executable, "-c", "pass"], capture_output=True)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(json.loads(proc.stderr)["paths"], [])


if __name__ == "__main__":
    unittest.main()

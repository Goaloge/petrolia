import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import release  # noqa: E402


class Zip(unittest.TestCase):
    def test_zip_has_diz_and_runs_on_its_own(self):
        with tempfile.TemporaryDirectory() as folder:
            target = release.build(folder)
            out = Path(folder) / "x"
            with zipfile.ZipFile(target) as archive:
                self.assertEqual(archive.namelist()[0], "FILE_ID.DIZ")
                archive.extractall(out)
            done = subprocess.run([sys.executable, "-B", str(out / "petrolia_door.py"), "--local", "A"],
                                  input=b"x1\rq", capture_output=True, cwd=folder, timeout=30)
            self.assertEqual((done.returncode, done.stderr), (0, b""))
            self.assertTrue((out / "tools" / "install_petrolia.py").exists())


if __name__ == "__main__":
    unittest.main()

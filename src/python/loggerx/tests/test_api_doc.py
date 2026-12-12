"""Checks that docs/PythonAPI.md is up to date with the docstrings. After
changing a docstring of an exportable name, or the code above one, run
`python tools/gen_api_md.py` from src/python/loggerx."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # src/python/loggerx


class APIDocTest(unittest.TestCase):
    def test_up_to_date(self) -> None:
        if not (ROOT.parents[2] / "docs").is_dir():
            self.skipTest("not in the project's repository")
        proc = subprocess.run(
            [sys.executable, "tools/gen_api_md.py", "--check"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()

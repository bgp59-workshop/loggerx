"""Runs every example of specs/examples.md, which must exit with status 0,
so that none drifts from the API."""

import os
import subprocess
import sys
import unittest

# src/python/loggerx, whose loggerx the examples import, rather than an
# installed one, so that they run against the code under test.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "examples")


def run(args: list[str], cwd: str) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONPATH=ROOT)
    return subprocess.run(
        [sys.executable, *args], cwd=cwd, env=env, capture_output=True, text=True
    )


class ExamplesTest(unittest.TestCase):
    def test_examples(self) -> None:
        names = sorted(os.listdir(EXAMPLES))
        self.assertEqual(
            names,
            sorted(
                [
                    "quick-start",
                    "levels",
                    "child-loggers",
                    "config-map",
                    "set-level",
                    "log-file",
                    "capture",
                ]
            ),
        )
        for name in names:
            with self.subTest(name):
                proc = run(["main.py"], os.path.join(EXAMPLES, name))
                self.assertEqual(
                    proc.returncode, 0, f"stdout:\n{proc.stdout}stderr:\n{proc.stderr}"
                )

    def test_capture_tests(self) -> None:
        """Runs test_capture.py, the tests of the capture example."""
        proc = run(["-m", "unittest", "-q"], os.path.join(EXAMPLES, "capture"))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("Ran 2 tests", proc.stderr)


if __name__ == "__main__":
    unittest.main()

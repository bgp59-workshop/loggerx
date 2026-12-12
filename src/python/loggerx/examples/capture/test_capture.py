"""Tests Greeter with the Testing Support of specs/user-api.md; see capture
in specs/examples.md. Run it with `python -m unittest` in its directory."""

import unittest

from main import Greeter

import loggerx


def has_fields(line: str, *want: str) -> bool:
    """Tells whether line has every field of want, e.g. "lvl=warning": the
    test checks fields, not whole lines, since entries differ across
    languages."""
    fields = line.split()
    return all(w in fields for w in want)


class GreeterTest(unittest.TestCase):
    def test_capture_logger(self) -> None:
        """Tests with the logger created by the test."""
        log = loggerx.new_capture_logger(loggerx.new_logger_config(), 0)
        Greeter(log.child_logger("greeter")).greet("")
        capture = log.stop_capture()

        lines = capture.Output.decode().splitlines()
        self.assertEqual(len(lines), 1, capture.Output)
        self.assertTrue(has_fields(lines[0], "lvl=warning", "comp=greeter"), lines[0])
        self.assertEqual(capture.Dropped, 0)

    def test_start_capture(self) -> None:
        """Tests with the logger of the application, with a size limit."""
        root = loggerx.new_root_logger(loggerx.new_logger_config())
        root.start_capture(200)
        greeter = Greeter(root.child_logger("greeter"))
        for _ in range(10):
            greeter.greet("name")
        capture = root.stop_capture()

        self.assertTrue(not capture.Output or capture.Output.endswith(b"\n"))
        self.assertGreater(capture.Dropped, 0)
        self.assertEqual(capture.Output.count(b"\n") + capture.Dropped, 10)


if __name__ == "__main__":
    unittest.main()

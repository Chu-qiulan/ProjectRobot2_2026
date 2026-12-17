"""Run from the project root with python -m unittest discover -s tests."""

import runpy
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]


class RobotTests(unittest.TestCase):
    def test_button_cycle(self):
        digits = []
        board = SimpleNamespace(
            button_a=SimpleNamespace(was_pressed=Mock(side_effect=[True] * 3)),
            display=SimpleNamespace(show=digits.append),
            sleep=Mock(),
        )
        # The mock button runs out of presses after the third loop.
        with patch.dict(sys.modules, {"microbit": board}):
            with self.assertRaises(StopIteration):
                runpy.run_path(str(ROOT / "Task 1 - LED Display/microbit_display.py"))
        self.assertEqual(digits, ["1", "2", "3", "1"])

    def test_uart_results(self):
        driver = ROOT / "Task 2 - Face Recognition/microbit/microbit_k210.py"
        with patch.dict(sys.modules, {"microbit": Mock()}):
            symbol = runpy.run_path(str(driver))["face_symbol"]
        for packet, expected in [
            (b"08Y00", "1"), (b"08Y01", "2"), (b"08Y02", "3"),
            (b"08N", "?"), (b"08Y03", "?"), (b"08Y", None), (b"", None),
        ]:
            with self.subTest(packet=packet):
                self.assertEqual(symbol(packet), expected)

    def test_sha256(self):
        digest = runpy.run_path(str(ROOT / "Task 3 - SHA256/face_hash.py"))["face_digest"]
        self.assertEqual(
            digest(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )
        self.assertNotEqual(digest(b"abc"), digest(b"abd"))

    def test_shared_board_scripts(self):
        camera = ROOT / "Task 2 - Face Recognition"
        hashing = ROOT / "Task 3 - SHA256"
        for script in ["K210/main.py", "microbit/microbit_k210.py"]:
            with self.subTest(script=script):
                self.assertEqual((camera / script).read_bytes(), (hashing / script).read_bytes())


if __name__ == "__main__":
    unittest.main()

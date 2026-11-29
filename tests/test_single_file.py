"""Tests for txt_recovery_single_file.py (the whole program in one file)."""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SINGLE_FILE = os.path.join(ROOT, "txt_recovery_single_file.py")


def read_text(path):
    with open(path, "r", encoding="utf-8") as file:
        return file.read()


def load_builder():
    """Load tools/make_single_file.py so we can see what the big file SHOULD contain."""
    spec = importlib.util.spec_from_file_location("make_single_file", os.path.join(ROOT, "tools", "make_single_file.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SingleFileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = self.temp.name
        # Copy the big file ALONE into an empty folder: nothing else of the project is nearby.
        self.script = os.path.join(self.folder, "txt_recovery_single_file.py")
        shutil.copy(SINGLE_FILE, self.script)
        self.vault = os.path.join(self.folder, "vault")

    def run_program(self, *words):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        env.pop("PYTHONPATH", None)
        return subprocess.run(
            [sys.executable, self.script, "--vault", self.vault] + list(words),
            cwd=self.folder, env=env, capture_output=True, text=True, encoding="utf-8",
        )

    def test_big_file_is_up_to_date(self):
        expected = load_builder().build()
        self.assertEqual(
            read_text(SINGLE_FILE), expected,
            "The big file is out of date. Run:  python tools/make_single_file.py",
        )

    def test_big_file_does_not_need_the_other_files(self):
        text = read_text(SINGLE_FILE)
        self.assertIsNone(re.search(r"^\s*(from|import)\s+txt_recovery", text, re.MULTILINE))

    def test_delete_list_restore_journey(self):
        note = os.path.join(self.folder, "notes.txt")
        with open(note, "w", encoding="utf-8") as file:
            file.write("Shopping list: milk, eggs, bread")

        result = self.run_program("delete", note)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(os.path.exists(note))

        result = self.run_program("list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("notes.txt", result.stdout)

        result = self.run_program("restore", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("identical", result.stdout)
        self.assertEqual(read_text(note), "Shopping list: milk, eggs, bread")

    def test_scan_finds_text_in_an_image(self):
        image = os.path.join(self.folder, "disk.img")
        with open(image, "wb") as file:
            file.write(b"\x00" * 100 + b"A readable sentence that is long enough." + b"\x00" * 100)

        result = self.run_program("scan", image, "--out", os.path.join(self.folder, "found"))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.folder, "found", "recovered_1.txt")))

    def test_demo_works(self):
        result = self.run_program("demo", os.path.join(self.folder, "demo"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Both hidden texts recovered exactly? True", result.stdout)

    def test_help_shows_the_big_file_name(self):
        result = self.run_program("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("txt_recovery_single_file.py", result.stdout)


if __name__ == "__main__":
    unittest.main()

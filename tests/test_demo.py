"""Tests for demo.py (Student 4 - The Detective's show)."""

import contextlib
import io
import os
import tempfile
import unittest

from txt_recovery.demo import run_demo


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = os.path.join(self.temp.name, "demo")

    def run_quietly(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return run_demo(self.folder)

    def test_demo_works_from_start_to_end(self):
        self.assertTrue(self.run_quietly())

    def test_demo_leaves_its_results_in_the_folder(self):
        self.run_quietly()
        self.assertTrue(os.path.exists(os.path.join(self.folder, "my_notes.txt")))
        self.assertTrue(os.path.exists(os.path.join(self.folder, "fake_disk.img")))
        self.assertTrue(os.path.exists(os.path.join(self.folder, "recovered", "recovered_1.txt")))
        self.assertTrue(os.path.exists(os.path.join(self.folder, "recovered", "recovered_2.txt")))

    def test_demo_gives_the_same_result_every_time(self):
        self.run_quietly()
        with open(os.path.join(self.folder, "fake_disk.img"), "rb") as file:
            first_disk = file.read()

        self.temp.cleanup()
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = os.path.join(self.temp.name, "demo")
        self.run_quietly()
        with open(os.path.join(self.folder, "fake_disk.img"), "rb") as file:
            self.assertEqual(file.read(), first_disk)

    def test_demo_refuses_a_folder_that_already_has_files(self):
        os.makedirs(self.folder)
        keep = os.path.join(self.folder, "mine.txt")
        with open(keep, "w", encoding="utf-8") as file:
            file.write("do not touch")

        with self.assertRaises(ValueError):
            self.run_quietly()

        with open(keep, "r", encoding="utf-8") as file:
            self.assertEqual(file.read(), "do not touch")


if __name__ == "__main__":
    unittest.main()

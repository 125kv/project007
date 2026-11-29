"""Tests for main.py (Student 1 - The Front Door)."""

import contextlib
import io
import os
import tempfile
import unittest

from txt_recovery.main import main


class MainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = self.temp.name
        self.vault = os.path.join(self.folder, "vault")

    def write_file(self, name, text="some text"):
        path = os.path.join(self.folder, name)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def run_program(self, *words):
        """Run the program like a user would. Returns (exit_code, printed_text)."""
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            code = main(["--vault", self.vault] + list(words))
        return code, printed.getvalue()

    def test_delete_then_list_then_restore(self):
        path = self.write_file("notes.txt", "hello")

        code, text = self.run_program("delete", path)
        self.assertEqual(code, 0)
        self.assertIn("#1", text)
        self.assertFalse(os.path.exists(path))

        code, text = self.run_program("list")
        self.assertEqual(code, 0)
        self.assertIn("notes.txt", text)

        code, text = self.run_program("restore", "1")
        self.assertEqual(code, 0)
        self.assertIn("identical", text)
        self.assertTrue(os.path.exists(path))

    def test_list_says_so_when_the_vault_is_empty(self):
        code, text = self.run_program("list")
        self.assertEqual(code, 0)
        self.assertIn("empty", text)

    def test_delete_several_files_at_once(self):
        first = self.write_file("a.txt")
        second = self.write_file("b.txt")
        code, _ = self.run_program("delete", first, second)
        self.assertEqual(code, 0)
        self.assertFalse(os.path.exists(first))
        self.assertFalse(os.path.exists(second))

    def test_one_bad_file_does_not_stop_the_others(self):
        good = self.write_file("good.txt")
        photo = self.write_file("photo.jpg")

        code, text = self.run_program("delete", photo, good)

        self.assertEqual(code, 1)
        self.assertIn("Error", text)
        self.assertFalse(os.path.exists(good))
        self.assertTrue(os.path.exists(photo))

    def test_delete_missing_file_prints_error_and_returns_1(self):
        code, text = self.run_program("delete", os.path.join(self.folder, "nothing.txt"))
        self.assertEqual(code, 1)
        self.assertIn("Error", text)

    def test_restore_unknown_number_prints_error_and_returns_1(self):
        code, text = self.run_program("restore", "42")
        self.assertEqual(code, 1)
        self.assertIn("Error", text)

    def test_restore_to_another_folder(self):
        self.run_program("delete", self.write_file("notes.txt", "hello"))
        target = os.path.join(self.folder, "elsewhere")
        code, _ = self.run_program("restore", "1", "--to", target)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(os.path.join(target, "notes.txt")))

    def test_scan_finds_text_in_an_image(self):
        image = os.path.join(self.folder, "disk.img")
        with open(image, "wb") as file:
            file.write(b"\x00" * 100 + b"A readable sentence that is long enough." + b"\x00" * 100)
        out = os.path.join(self.folder, "found")

        code, text = self.run_program("scan", image, "--out", out)

        self.assertEqual(code, 0)
        self.assertIn("recovered_1.txt", text)
        self.assertTrue(os.path.exists(os.path.join(out, "recovered_1.txt")))

    def test_scan_says_so_when_nothing_is_found(self):
        image = os.path.join(self.folder, "disk.img")
        with open(image, "wb") as file:
            file.write(b"\x00" * 1000)
        code, text = self.run_program("scan", image, "--out", os.path.join(self.folder, "found"))
        self.assertEqual(code, 0)
        self.assertIn("No readable text", text)

    def test_demo_runs_and_succeeds(self):
        code, text = self.run_program("demo", os.path.join(self.folder, "demo"))
        self.assertEqual(code, 0)
        self.assertIn("PART 1", text)
        self.assertIn("PART 2", text)

    def test_no_command_shows_a_usage_message(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main([])
        self.assertEqual(caught.exception.code, 2)

    def test_restore_needs_a_number(self):
        with contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                main(["--vault", self.vault, "restore", "abc"])
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()

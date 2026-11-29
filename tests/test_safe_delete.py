"""Tests for safe_delete.py (Student 1 - The Guard)."""

import os
import tempfile
import unittest
from unittest import mock

from txt_recovery.recovery_log import load_log
from txt_recovery.safe_delete import safe_delete


class SafeDeleteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = self.temp.name
        self.vault = os.path.join(self.folder, "vault")

    def write_file(self, name, text="some text"):
        path = os.path.join(self.folder, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def test_file_leaves_its_folder_and_goes_into_the_vault(self):
        path = self.write_file("notes.txt", "my secret notes")
        entry = safe_delete(path, self.vault)

        self.assertFalse(os.path.exists(path))
        stored_path = os.path.join(self.vault, "files", entry["stored_name"])
        self.assertTrue(os.path.isfile(stored_path))
        with open(stored_path, "r", encoding="utf-8") as file:
            self.assertEqual(file.read(), "my secret notes")

    def test_file_is_written_in_the_log(self):
        path = self.write_file("notes.txt")
        entry = safe_delete(path, self.vault)

        entries = load_log(self.vault)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["id"], entry["id"])
        self.assertEqual(entries[0]["original_path"], os.path.abspath(path))

    def test_two_files_get_two_different_numbers(self):
        first = safe_delete(self.write_file("a.txt"), self.vault)
        second = safe_delete(self.write_file("b.txt"), self.vault)
        self.assertEqual(first["id"], 1)
        self.assertEqual(second["id"], 2)

    def test_two_files_with_the_same_name_do_not_overwrite_each_other(self):
        first = safe_delete(self.write_file("one/notes.txt", "first"), self.vault)
        second = safe_delete(self.write_file("two/notes.txt", "second"), self.vault)
        self.assertNotEqual(first["stored_name"], second["stored_name"])

        for entry, text in ((first, "first"), (second, "second")):
            with open(os.path.join(self.vault, "files", entry["stored_name"]), "r", encoding="utf-8") as file:
                self.assertEqual(file.read(), text)

    def test_capital_txt_ending_is_accepted(self):
        path = self.write_file("NOTES.TXT")
        safe_delete(path, self.vault)
        self.assertFalse(os.path.exists(path))

    def test_arabic_file_name_works(self):
        path = self.write_file("ملاحظات.txt", "نص عربي")
        entry = safe_delete(path, self.vault)
        self.assertFalse(os.path.exists(path))
        self.assertTrue(entry["stored_name"].endswith("ملاحظات.txt"))

    def test_other_file_types_are_refused_and_left_alone(self):
        path = self.write_file("photo.jpg")
        with self.assertRaises(ValueError):
            safe_delete(path, self.vault)
        self.assertTrue(os.path.exists(path))
        self.assertEqual(load_log(self.vault), [])

    def test_missing_file_raises_an_error(self):
        with self.assertRaises(FileNotFoundError):
            safe_delete(os.path.join(self.folder, "nothing.txt"), self.vault)

    def test_a_folder_is_refused(self):
        folder = os.path.join(self.folder, "folder.txt")
        os.makedirs(folder)
        with self.assertRaises(FileNotFoundError):
            safe_delete(folder, self.vault)
        self.assertTrue(os.path.isdir(folder))

    def test_a_file_already_inside_the_vault_is_refused(self):
        entry = safe_delete(self.write_file("notes.txt"), self.vault)
        inside = os.path.join(self.vault, "files", entry["stored_name"])
        with self.assertRaises(ValueError):
            safe_delete(inside, self.vault)
        self.assertTrue(os.path.exists(inside))

    def test_file_is_put_back_if_the_log_cannot_be_written(self):
        path = self.write_file("notes.txt", "important")
        with mock.patch("txt_recovery.safe_delete.add_entry", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                safe_delete(path, self.vault)

        self.assertTrue(os.path.exists(path))
        with open(path, "r", encoding="utf-8") as file:
            self.assertEqual(file.read(), "important")
        self.assertEqual(os.listdir(os.path.join(self.vault, "files")), [])


if __name__ == "__main__":
    unittest.main()

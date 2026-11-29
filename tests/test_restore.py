"""Tests for restore.py (Student 3 - The Rescuer)."""

import os
import tempfile
import unittest

from txt_recovery.recovery_log import load_log
from txt_recovery.restore import free_name, list_deleted, restore
from txt_recovery.safe_delete import safe_delete


class RestoreTests(unittest.TestCase):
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

    def read_file(self, path):
        with open(path, "r", encoding="utf-8") as file:
            return file.read()

    def test_list_is_empty_at_the_start(self):
        self.assertEqual(list_deleted(self.vault), [])

    def test_list_shows_deleted_files(self):
        safe_delete(self.write_file("a.txt"), self.vault)
        safe_delete(self.write_file("b.txt"), self.vault)
        self.assertEqual(len(list_deleted(self.vault)), 2)

    def test_restore_brings_the_same_text_back_to_the_same_place(self):
        path = self.write_file("notes.txt", "my secret notes")
        entry = safe_delete(path, self.vault)

        new_path, is_intact = restore(entry["id"], self.vault)

        self.assertEqual(new_path, os.path.abspath(path))
        self.assertTrue(is_intact)
        self.assertEqual(self.read_file(new_path), "my secret notes")

    def test_restore_empties_the_vault_and_the_log(self):
        entry = safe_delete(self.write_file("notes.txt"), self.vault)
        restore(entry["id"], self.vault)

        self.assertEqual(load_log(self.vault), [])
        self.assertEqual(os.listdir(os.path.join(self.vault, "files")), [])

    def test_restore_only_touches_the_file_you_asked_for(self):
        first = safe_delete(self.write_file("a.txt"), self.vault)
        safe_delete(self.write_file("b.txt"), self.vault)
        restore(first["id"], self.vault)
        remaining = load_log(self.vault)
        self.assertEqual(len(remaining), 1)
        self.assertEqual(remaining[0]["id"], 2)

    def test_restore_into_another_folder(self):
        entry = safe_delete(self.write_file("notes.txt", "hello"), self.vault)
        other = os.path.join(self.folder, "somewhere_else")

        new_path, _ = restore(entry["id"], self.vault, to_folder=other)

        self.assertEqual(new_path, os.path.join(other, "notes.txt"))
        self.assertEqual(self.read_file(new_path), "hello")

    def test_restore_never_overwrites_a_file_that_exists_now(self):
        path = self.write_file("notes.txt", "old text")
        entry = safe_delete(path, self.vault)
        self.write_file("notes.txt", "new text written after deleting")

        new_path, _ = restore(entry["id"], self.vault)

        self.assertEqual(os.path.basename(new_path), "notes (restored).txt")
        self.assertEqual(self.read_file(new_path), "old text")
        self.assertEqual(self.read_file(path), "new text written after deleting")

    def test_restore_creates_the_original_folder_if_it_is_gone(self):
        path = self.write_file("projects/school/notes.txt", "homework")
        entry = safe_delete(path, self.vault)
        os.rmdir(os.path.dirname(path))
        os.rmdir(os.path.dirname(os.path.dirname(path)))

        new_path, _ = restore(entry["id"], self.vault)

        self.assertEqual(new_path, os.path.abspath(path))
        self.assertEqual(self.read_file(new_path), "homework")

    def test_restore_warns_when_the_saved_copy_was_changed(self):
        entry = safe_delete(self.write_file("notes.txt", "original"), self.vault)
        stored_path = os.path.join(self.vault, "files", entry["stored_name"])
        with open(stored_path, "w", encoding="utf-8") as file:
            file.write("someone changed me")

        new_path, is_intact = restore(entry["id"], self.vault)

        self.assertFalse(is_intact)
        self.assertEqual(self.read_file(new_path), "someone changed me")  # still given back

    def test_restore_with_unknown_number_raises_error(self):
        with self.assertRaises(ValueError):
            restore(5, self.vault)

    def test_restore_when_the_saved_copy_is_missing_raises_error(self):
        entry = safe_delete(self.write_file("notes.txt"), self.vault)
        os.remove(os.path.join(self.vault, "files", entry["stored_name"]))
        with self.assertRaises(FileNotFoundError):
            restore(entry["id"], self.vault)

    def test_free_name_counts_up(self):
        path = self.write_file("notes.txt")
        self.write_file("notes (restored).txt")
        self.assertEqual(os.path.basename(free_name(path)), "notes (restored 2).txt")


if __name__ == "__main__":
    unittest.main()

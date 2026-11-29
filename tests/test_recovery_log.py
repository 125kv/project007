"""Tests for recovery_log.py (Student 2 - The Record Keeper)."""

import os
import tempfile
import unittest

from txt_recovery.recovery_log import (
    add_entry,
    find_entry,
    load_log,
    make_fingerprint,
    next_id,
    remove_entry,
    save_log,
)


class RecoveryLogTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.vault = os.path.join(self.temp.name, "vault")

    def write_file(self, name, text):
        path = os.path.join(self.temp.name, name)
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
        return path

    def test_log_is_empty_when_there_is_no_log_yet(self):
        self.assertEqual(load_log(self.vault), [])

    def test_added_entry_can_be_loaded_back(self):
        add_entry(1, "/a/notes.txt", "1_notes.txt", "abc123", self.vault)
        entries = load_log(self.vault)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["id"], 1)
        self.assertEqual(entries[0]["original_path"], "/a/notes.txt")
        self.assertEqual(entries[0]["stored_name"], "1_notes.txt")
        self.assertEqual(entries[0]["fingerprint"], "abc123")
        self.assertIn("deleted_at", entries[0])

    def test_next_id_starts_at_one_and_counts_up(self):
        self.assertEqual(next_id(self.vault), 1)
        add_entry(1, "/a.txt", "1_a.txt", "x", self.vault)
        self.assertEqual(next_id(self.vault), 2)
        add_entry(2, "/b.txt", "2_b.txt", "y", self.vault)
        self.assertEqual(next_id(self.vault), 3)

    def test_find_entry_returns_the_right_one(self):
        add_entry(1, "/a.txt", "1_a.txt", "x", self.vault)
        add_entry(2, "/b.txt", "2_b.txt", "y", self.vault)
        self.assertEqual(find_entry(2, self.vault)["original_path"], "/b.txt")

    def test_find_entry_with_unknown_number_raises_error(self):
        with self.assertRaises(ValueError):
            find_entry(99, self.vault)

    def test_remove_entry_removes_only_that_entry(self):
        add_entry(1, "/a.txt", "1_a.txt", "x", self.vault)
        add_entry(2, "/b.txt", "2_b.txt", "y", self.vault)
        remove_entry(1, self.vault)
        entries = load_log(self.vault)
        self.assertEqual([entry["id"] for entry in entries], [2])

    def test_fingerprint_is_the_same_for_the_same_text(self):
        first = self.write_file("first.txt", "hello world")
        second = self.write_file("second.txt", "hello world")
        self.assertEqual(make_fingerprint(first), make_fingerprint(second))

    def test_fingerprint_changes_when_the_text_changes(self):
        first = self.write_file("first.txt", "hello world")
        second = self.write_file("second.txt", "hello world!")
        self.assertNotEqual(make_fingerprint(first), make_fingerprint(second))

    def test_damaged_log_raises_a_clear_error(self):
        os.makedirs(self.vault)
        with open(os.path.join(self.vault, "log.json"), "w", encoding="utf-8") as file:
            file.write("this is not valid json {{{")
        with self.assertRaises(ValueError):
            load_log(self.vault)

    def test_arabic_text_stays_readable_in_the_log_file(self):
        add_entry(1, "/ملاحظات.txt", "1_ملاحظات.txt", "x", self.vault)
        with open(os.path.join(self.vault, "log.json"), "r", encoding="utf-8") as file:
            self.assertIn("ملاحظات", file.read())

    def test_saving_leaves_no_draft_file_behind(self):
        save_log([], self.vault)
        self.assertEqual(os.listdir(self.vault), ["log.json"])


if __name__ == "__main__":
    unittest.main()

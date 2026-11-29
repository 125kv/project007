"""Tests for deep_scan.py (Student 4 - The Detective)."""

import hashlib
import os
import random
import tempfile
import unittest
from unittest import mock

from txt_recovery.deep_scan import deep_scan

ZEROS = b"\x00" * 256


def noise(size, seed=1):
    """Random bytes that stand for old unreadable data on a disk."""
    rng = random.Random(seed)
    return bytes(rng.randrange(256) for _ in range(size))


class DeepScanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = self.temp.name
        self.out = os.path.join(self.folder, "out")

    def make_image(self, data, name="disk.img"):
        path = os.path.join(self.folder, name)
        with open(path, "wb") as file:
            file.write(data)
        return path

    def read_bytes(self, path):
        with open(path, "rb") as file:
            return file.read()

    def test_finds_english_text_hidden_in_noise(self):
        text = b"Dear students, the exam will be held on Sunday morning.\n"
        image = self.make_image(noise(5000) + ZEROS + text + ZEROS + noise(5000, seed=2))

        found = deep_scan(image, self.out)

        self.assertEqual(len(found), 1)
        saved_file, offset, size = found[0]
        self.assertEqual(self.read_bytes(saved_file), text)
        self.assertEqual(size, len(text))
        self.assertEqual(os.path.basename(saved_file), "recovered_1.txt")

    def test_finds_arabic_text(self):
        text = "هذا نص عربي مخفي داخل القرص الوهمي للتجربة.\n".encode("utf-8")
        image = self.make_image(noise(3000) + ZEROS + text + ZEROS + noise(3000, seed=2))

        found = deep_scan(image, self.out)

        self.assertEqual(len(found), 1)
        self.assertEqual(self.read_bytes(found[0][0]), text)

    def test_reports_where_the_text_was_found(self):
        text = b"This sentence starts exactly at a known place."
        before = noise(4000) + ZEROS
        image = self.make_image(before + text + ZEROS)

        found = deep_scan(image, self.out)

        self.assertEqual(found[0][1], len(before))

    def test_finds_several_pieces_and_numbers_them_in_order(self):
        first = b"First hidden file: shopping list for the weekend."
        second = b"Second hidden file: phone numbers of the team members."
        image = self.make_image(
            noise(2000) + ZEROS + first + ZEROS + noise(2000, seed=2) + ZEROS + second + ZEROS
        )

        found = deep_scan(image, self.out)

        self.assertEqual([os.path.basename(item[0]) for item in found], ["recovered_1.txt", "recovered_2.txt"])
        self.assertEqual(self.read_bytes(found[0][0]), first)
        self.assertEqual(self.read_bytes(found[1][0]), second)

    def test_short_text_is_ignored(self):
        image = self.make_image(ZEROS + b"too short" + ZEROS)
        self.assertEqual(deep_scan(image, self.out), [])

    def test_min_chars_can_be_lowered(self):
        image = self.make_image(ZEROS + b"short text" + ZEROS)
        found = deep_scan(image, self.out, min_chars=8)
        self.assertEqual(len(found), 1)

    def test_blank_pieces_are_ignored(self):
        image = self.make_image(ZEROS + b" " * 200 + b"\n" * 50 + ZEROS)
        self.assertEqual(deep_scan(image, self.out), [])

    def test_pure_noise_gives_nothing(self):
        image = self.make_image(noise(50000))
        self.assertEqual(deep_scan(image, self.out), [])

    def test_the_image_is_never_changed(self):
        image = self.make_image(noise(2000) + ZEROS + b"A readable sentence that is long enough." + ZEROS)
        before = hashlib.sha256(self.read_bytes(image)).hexdigest()

        deep_scan(image, self.out)

        after = hashlib.sha256(self.read_bytes(image)).hexdigest()
        self.assertEqual(before, after)

    def test_missing_image_raises_an_error(self):
        with self.assertRaises(FileNotFoundError):
            deep_scan(os.path.join(self.folder, "nothing.img"), self.out)

    def test_output_folder_that_is_not_empty_is_refused(self):
        os.makedirs(self.out)
        keep = os.path.join(self.out, "important.txt")
        with open(keep, "w", encoding="utf-8") as file:
            file.write("do not touch")
        image = self.make_image(ZEROS + b"A readable sentence that is long enough." + ZEROS)

        with self.assertRaises(ValueError):
            deep_scan(image, self.out)

        self.assertEqual(os.listdir(self.out), ["important.txt"])
        with open(keep, "r", encoding="utf-8") as file:
            self.assertEqual(file.read(), "do not touch")

    def test_empty_output_folder_is_fine(self):
        os.makedirs(self.out)
        image = self.make_image(ZEROS + b"A readable sentence that is long enough." + ZEROS)
        self.assertEqual(len(deep_scan(image, self.out)), 1)

    def test_image_that_is_too_big_is_refused(self):
        image = self.make_image(b"x" * 100)
        with mock.patch("txt_recovery.deep_scan.MAX_SIZE", 10):
            with self.assertRaises(ValueError):
                deep_scan(image, self.out)

    def test_min_chars_below_five_is_refused(self):
        image = self.make_image(b"hello world, this is text")
        with self.assertRaises(ValueError):
            deep_scan(image, self.out, min_chars=1)


if __name__ == "__main__":
    unittest.main()

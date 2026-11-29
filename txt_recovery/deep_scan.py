"""Student 4 - The Detective.

When a file is "deleted" by a normal program, its data often stays on the disk
until something else is written over it. This is how real recovery tools work.

The Detective reads a disk image (a file that is an exact copy of a disk),
looks for pieces that look like readable text, and saves each piece as a new .txt file.
The disk image itself is only read, never changed.
"""

import os
import re

# Images bigger than this are refused. It keeps the program simple and safe.
MAX_SIZE = 200 * 1024 * 1024  # 200 MB


def make_pattern(min_chars):
    """Build a pattern that means: at least min_chars readable characters in a row.

    One readable character is either
      - a plain keyboard character, a space, a tab or a new line (English text), or
      - a 2-byte or 3-byte UTF-8 letter (Arabic, accents, ...).
    """
    one_char = rb"(?:[\x20-\x7e\r\n\t]|[\xc2-\xdf][\x80-\xbf]|[\xe0-\xef][\x80-\xbf]{2})"
    return re.compile(one_char + b"{%d,}" % min_chars)


def deep_scan(image_path, output_folder, min_chars=30):
    """Search a disk image for readable text and save every piece as recovered_1.txt, recovered_2.txt ...

    Returns a list of (saved_file, offset, size) - offset is where the text was found inside the image.
    """
    if not os.path.isfile(image_path):
        raise FileNotFoundError("Image file not found, or it is not an ordinary file: " + image_path)
    if os.path.getsize(image_path) > MAX_SIZE:
        raise ValueError("The image is bigger than 200 MB. Please use a smaller one.")
    if min_chars < 5:
        raise ValueError("min_chars must be at least 5")
    if os.path.exists(output_folder) and os.listdir(output_folder):
        raise ValueError("The output folder must be empty: " + output_folder)

    with open(image_path, "rb") as file:  # "rb" means: read only, as raw bytes
        data = file.read()

    os.makedirs(output_folder, exist_ok=True)
    found = []
    for match in make_pattern(min_chars).finditer(data):
        piece = match.group()
        if not piece.strip():
            continue  # skip pieces made only of spaces and blank lines

        number = len(found) + 1
        saved_file = os.path.join(output_folder, "recovered_" + str(number) + ".txt")
        with open(saved_file, "wb") as out:
            out.write(piece)
        found.append((saved_file, match.start(), len(piece)))
    return found

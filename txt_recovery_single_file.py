"""TXT File Recovery - everything in ONE file.

This file is built automatically from the files inside the txt_recovery folder
(by tools/make_single_file.py). It does exactly the same work, so you can copy
this one file anywhere and run it. To change the program, change the real files
and build this file again.

Run it:
    python txt_recovery_single_file.py demo
    python txt_recovery_single_file.py delete notes.txt
    python txt_recovery_single_file.py list
    python txt_recovery_single_file.py restore 1
    python txt_recovery_single_file.py scan disk.img

What is inside, in order:
    1. Student 2 - The Record Keeper.  (recovery_log.py)
    2. Student 1 - The Guard.  (safe_delete.py)
    3. Student 3 - The Rescuer.  (restore.py)
    4. Student 4 - The Detective.  (deep_scan.py)
    5. Student 4 - The Detective's show.  (demo.py)
    6. Student 1 - The Front Door.  (main.py)
"""

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import sys
from datetime import datetime


# ============================================================================
# Student 2 - The Record Keeper.
#
# This part remembers every file that was safely deleted.
# The memory is a small text file called log.json that lives inside the vault folder.
# Each entry in the log is one deleted file.
# ============================================================================


# The vault is a folder in the user's home folder. Deleted files wait inside it.
DEFAULT_VAULT = os.path.join(os.path.expanduser("~"), ".txt_recovery_vault")


def load_log(vault=DEFAULT_VAULT):
    """Read the log and return it as a list of entries (an empty list if there is no log yet)."""
    log_file = os.path.join(vault, "log.json")
    if not os.path.exists(log_file):
        return []
    try:
        with open(log_file, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        raise ValueError("The log file is damaged: " + log_file)


def save_log(entries, vault=DEFAULT_VAULT):
    """Write the whole list of entries to log.json."""
    os.makedirs(vault, exist_ok=True)
    log_file = os.path.join(vault, "log.json")
    # Write to a draft file first, then swap it in.
    # This way a power cut in the middle can never leave a half-written log.
    draft_file = log_file + ".tmp"
    with open(draft_file, "w", encoding="utf-8") as file:
        json.dump(entries, file, indent=2, ensure_ascii=False)
    os.replace(draft_file, log_file)


def make_fingerprint(path):
    """Return the fingerprint (SHA-256) of a file. Same content = same fingerprint."""
    with open(path, "rb") as file:
        return hashlib.sha256(file.read()).hexdigest()


def next_id(vault=DEFAULT_VAULT):
    """Return the next free number: 1, 2, 3 ..."""
    biggest = 0
    for entry in load_log(vault):
        if entry["id"] > biggest:
            biggest = entry["id"]
    return biggest + 1


def add_entry(entry_id, original_path, stored_name, fingerprint, vault=DEFAULT_VAULT):
    """Write one new deleted file into the log and return the entry."""
    entries = load_log(vault)
    entry = {
        "id": entry_id,
        "original_path": original_path,
        "stored_name": stored_name,
        "deleted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "fingerprint": fingerprint,
    }
    entries.append(entry)
    save_log(entries, vault)
    return entry


def find_entry(entry_id, vault=DEFAULT_VAULT):
    """Return the entry with this number, or raise an error if there is none."""
    for entry in load_log(vault):
        if entry["id"] == entry_id:
            return entry
    raise ValueError("No deleted file has the number " + str(entry_id))


def remove_entry(entry_id, vault=DEFAULT_VAULT):
    """Cross one entry out of the log (used after the file has been restored)."""
    kept = []
    for entry in load_log(vault):
        if entry["id"] != entry_id:
            kept.append(entry)
    save_log(kept, vault)


# ============================================================================
# Student 1 - The Guard.
#
# Instead of deleting a .txt file forever, the Guard moves it into the vault
# and asks the Record Keeper to write it down. Nothing is really lost.
# ============================================================================


def safe_delete(path, vault=DEFAULT_VAULT):
    """Move one .txt file into the vault and write it in the log. Returns the log entry."""
    path = os.path.abspath(path)

    # 1. Check the file is something we are allowed to handle.
    if not os.path.isfile(path):
        raise FileNotFoundError("File not found: " + path)
    if not path.lower().endswith(".txt"):
        raise ValueError("Only .txt files are supported: " + path)
    if path.startswith(os.path.abspath(vault) + os.sep):
        raise ValueError("That file is already inside the vault: " + path)

    # 2. Prepare a name and a fingerprint for the file.
    entry_id = next_id(vault)
    stored_name = str(entry_id) + "_" + os.path.basename(path)
    stored_path = os.path.join(vault, "files", stored_name)
    fingerprint = make_fingerprint(path)

    # 3. Move the file into the vault (we move it, we do not erase it).
    os.makedirs(os.path.join(vault, "files"), exist_ok=True)
    shutil.move(path, stored_path)

    # 4. Write it in the log. If that fails, put the file back so nothing is lost.
    try:
        return add_entry(entry_id, path, stored_name, fingerprint, vault)
    except Exception:
        shutil.move(stored_path, path)
        raise


# ============================================================================
# Student 3 - The Rescuer.
#
# Shows what is waiting in the vault and brings a file back to where it came from.
# ============================================================================


def list_deleted(vault=DEFAULT_VAULT):
    """Return every file waiting in the vault (a list of log entries)."""
    return load_log(vault)


def free_name(path):
    """Return a name that is not used yet: notes (restored).txt, notes (restored 2).txt ..."""
    base, ending = os.path.splitext(path)
    number = 1
    new_path = base + " (restored)" + ending
    while os.path.exists(new_path):
        number += 1
        new_path = base + " (restored " + str(number) + ")" + ending
    return new_path


def restore(entry_id, vault=DEFAULT_VAULT, to_folder=None):
    """Bring a deleted file back. Returns (new_path, is_intact).

    is_intact is True when the file is exactly the same as when it was deleted.
    """
    entry = find_entry(entry_id, vault)
    stored_path = os.path.join(vault, "files", entry["stored_name"])
    if not os.path.isfile(stored_path):
        raise FileNotFoundError("The saved copy is missing from the vault: " + stored_path)

    # Compare the fingerprint now with the fingerprint written on the day of deletion.
    is_intact = make_fingerprint(stored_path) == entry["fingerprint"]

    # Decide where the file goes. Never overwrite a file that already exists.
    if to_folder is None:
        to_folder = os.path.dirname(entry["original_path"])
    os.makedirs(to_folder, exist_ok=True)
    new_path = os.path.join(to_folder, os.path.basename(entry["original_path"]))
    if os.path.exists(new_path):
        new_path = free_name(new_path)

    shutil.move(stored_path, new_path)
    remove_entry(entry_id, vault)
    return new_path, is_intact


# ============================================================================
# Student 4 - The Detective.
#
# When a file is "deleted" by a normal program, its data often stays on the disk
# until something else is written over it. This is how real recovery tools work.
#
# The Detective reads a disk image (a file that is an exact copy of a disk),
# looks for pieces that look like readable text, and saves each piece as a new .txt file.
# The disk image itself is only read, never changed.
# ============================================================================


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


# ============================================================================
# Student 4 - The Detective's show.
#
# Runs the whole story in one go, inside a throw-away folder,
# so you can watch everything work without risking any real file.
# ============================================================================


NOTE_TEXT = (
    "Project notes: the meeting is on Sunday at 10:00.\n"
    "Remember to bring the final report and the USB drive.\n"
    "ملاحظة: لا تنسَ إحضار التقرير النهائي.\n"
)
SECRET_TEXT = "Secret idea: the password for the lab computer is written under the keyboard.\n"


def make_noise(rng, size):
    """Make random bytes. They stand for the old, unreadable data on a disk."""
    return bytes(rng.randrange(256) for _ in range(size))


def run_demo(folder="txt_recovery_demo"):
    """Run the demonstration inside 'folder'. Returns True if everything worked."""
    folder = os.path.abspath(folder)
    if os.path.exists(folder) and os.listdir(folder):
        raise ValueError("The demo folder already exists and is not empty: " + folder)
    os.makedirs(folder, exist_ok=True)
    vault = os.path.join(folder, "vault")
    all_ok = True

    # ---------- PART 1: safe delete and restore ----------
    print("PART 1 - Safe delete and restore")
    note = os.path.join(folder, "my_notes.txt")
    with open(note, "w", encoding="utf-8") as file:
        file.write(NOTE_TEXT)
    print("  1. We created the file:", note)

    entry = safe_delete(note, vault)
    print("  2. We deleted it with the Guard. Still in its folder?", os.path.exists(note))
    print("  3. The Record Keeper wrote it in the log as number", entry["id"])
    print("     Files waiting in the vault:", len(list_deleted(vault)))

    new_path, is_intact = restore(entry["id"], vault)
    with open(new_path, "r", encoding="utf-8") as file:
        same_text = file.read() == NOTE_TEXT
    print("  4. The Rescuer brought it back to:", new_path)
    print("     Fingerprint check passed?", is_intact)
    print("     Text identical to the original?", same_text)
    all_ok = all_ok and is_intact and same_text

    # ---------- PART 2: deep scan of a fake disk ----------
    print()
    print("PART 2 - Deep scan of a fake disk")
    rng = random.Random(2026)
    zeros = b"\x00" * 512
    disk = (
        make_noise(rng, 20000) + zeros
        + NOTE_TEXT.encode("utf-8") + zeros
        + make_noise(rng, 30000) + zeros
        + SECRET_TEXT.encode("utf-8") + zeros
        + make_noise(rng, 10000)
    )
    image = os.path.join(folder, "fake_disk.img")
    with open(image, "wb") as file:
        file.write(disk)
    print("  1. We built a fake disk:", image, "(" + str(len(disk)) + " bytes)")
    print("     It holds two texts hidden between random bytes. Imagine they were deleted long ago.")

    found = deep_scan(image, os.path.join(folder, "recovered"))
    print("  2. The Detective scanned the disk and found", len(found), "readable pieces:")
    for saved_file, offset, size in found:
        print("     -", os.path.basename(saved_file), "| found at byte", offset, "| size", size, "bytes")

    wanted = [NOTE_TEXT.encode("utf-8"), SECRET_TEXT.encode("utf-8")]
    got = []
    for saved_file, offset, size in found:
        with open(saved_file, "rb") as file:
            got.append(file.read())
    both_back = got == wanted
    print("  3. Both hidden texts recovered exactly?", both_back)
    all_ok = all_ok and both_back

    print()
    print("Demo finished. Look inside the folder:", folder)
    return all_ok


# ============================================================================
# Student 1 - The Front Door.
#
# Reads what the user typed in the terminal and calls the right helper.
#
#     python txt_recovery_single_file.py delete notes.txt
#     python txt_recovery_single_file.py list
#     python txt_recovery_single_file.py restore 1
#     python txt_recovery_single_file.py scan disk.img
#     python txt_recovery_single_file.py demo
# ============================================================================


def build_parser():
    """Describe the commands the user is allowed to type."""
    parser = argparse.ArgumentParser(
        prog="python txt_recovery_single_file.py",
        description="Safe delete, restore and deep scan for .txt files.",
    )
    parser.add_argument("--vault", default=DEFAULT_VAULT, help="the folder where deleted files are kept")
    commands = parser.add_subparsers(dest="command", required=True)

    delete = commands.add_parser("delete", help="safely delete one or more .txt files")
    delete.add_argument("files", nargs="+", help="the .txt files to delete")

    commands.add_parser("list", help="show the deleted files that can be restored")

    restore_parser = commands.add_parser("restore", help="bring a deleted file back")
    restore_parser.add_argument("id", type=int, help="the number shown by the 'list' command")
    restore_parser.add_argument("--to", help="restore into this folder instead of the original one")

    scan = commands.add_parser("scan", help="search a disk image for readable text")
    scan.add_argument("image", help="the disk image file to search")
    scan.add_argument("--out", help="folder for the recovered files (must be empty or new)")
    scan.add_argument("--min", type=int, default=30, help="shortest text to keep, in characters")

    demo = commands.add_parser("demo", help="run a safe demonstration")
    demo.add_argument("folder", nargs="?", default="txt_recovery_demo", help="where to run the demo")
    return parser


def do_delete(args):
    failures = 0
    for path in args.files:
        try:
            entry = safe_delete(path, args.vault)
        except (OSError, ValueError) as error:
            print("Error:", error)
            failures += 1
        else:
            print("Moved to the vault as #" + str(entry["id"]) + ": " + entry["original_path"])
    return 1 if failures else 0


def do_list(args):
    entries = list_deleted(args.vault)
    if not entries:
        print("The vault is empty. Nothing to restore.")
        return 0
    print(f"{'ID':<5}{'DELETED AT':<22}FILE")
    for entry in entries:
        print(f"{entry['id']:<5}{entry['deleted_at']:<22}{entry['original_path']}")
    return 0


def do_restore(args):
    new_path, is_intact = restore(args.id, args.vault, args.to)
    print("Restored to:", new_path)
    if is_intact:
        print("Check passed: the file is identical to the one you deleted.")
    else:
        print("WARNING: the saved copy was changed after it was deleted.")
    return 0


def do_scan(args):
    out_folder = args.out or "recovered_" + datetime.now().strftime("%Y%m%d_%H%M%S")
    found = deep_scan(args.image, out_folder, args.min)
    if not found:
        print("No readable text found.")
        return 0
    print("Found", len(found), "readable piece(s). Saved in:", out_folder)
    for saved_file, offset, size in found:
        print("  " + os.path.basename(saved_file) + "  found at byte " + str(offset) + "  size " + str(size) + " bytes")
    return 0


def do_demo(args):
    return 0 if run_demo(args.folder) else 1


def main(argv=None):
    """Run the program. Returns 0 when everything went well, 1 when there was an error."""
    args = build_parser().parse_args(argv)
    try:
        if args.command == "delete":
            return do_delete(args)
        if args.command == "list":
            return do_list(args)
        if args.command == "restore":
            return do_restore(args)
        if args.command == "scan":
            return do_scan(args)
        return do_demo(args)
    except (OSError, ValueError) as error:
        print("Error:", error)
        return 1


if __name__ == "__main__":
    sys.exit(main())

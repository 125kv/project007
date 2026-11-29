"""Student 4 - The Detective's show.

Runs the whole story in one go, inside a throw-away folder,
so you can watch everything work without risking any real file.
"""

import os
import random

from txt_recovery.deep_scan import deep_scan
from txt_recovery.restore import list_deleted, restore
from txt_recovery.safe_delete import safe_delete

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

"""Student 1 - The Front Door.

Reads what the user typed in the terminal and calls the right helper.

    python -m txt_recovery delete notes.txt
    python -m txt_recovery list
    python -m txt_recovery restore 1
    python -m txt_recovery scan disk.img
    python -m txt_recovery demo
"""

import argparse
import os
from datetime import datetime

from txt_recovery.deep_scan import deep_scan
from txt_recovery.demo import run_demo
from txt_recovery.recovery_log import DEFAULT_VAULT
from txt_recovery.restore import list_deleted, restore
from txt_recovery.safe_delete import safe_delete


def build_parser():
    """Describe the commands the user is allowed to type."""
    parser = argparse.ArgumentParser(
        prog="python -m txt_recovery",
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

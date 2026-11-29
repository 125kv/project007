"""Student 2 - The Record Keeper.

This file remembers every file that was safely deleted.
The memory is a small text file called log.json that lives inside the vault folder.
Each entry in the log is one deleted file.
"""

import hashlib
import json
import os
from datetime import datetime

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

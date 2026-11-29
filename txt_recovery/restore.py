"""Student 3 - The Rescuer.

Shows what is waiting in the vault and brings a file back to where it came from.
"""

import os
import shutil

from txt_recovery.recovery_log import DEFAULT_VAULT, find_entry, load_log, make_fingerprint, remove_entry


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

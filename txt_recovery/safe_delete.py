"""Student 1 - The Guard.

Instead of deleting a .txt file forever, the Guard moves it into the vault
and asks the Record Keeper to write it down. Nothing is really lost.
"""

import os
import shutil

from txt_recovery.recovery_log import DEFAULT_VAULT, add_entry, make_fingerprint, next_id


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

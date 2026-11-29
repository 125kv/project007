# TXT File Recovery

A small, beginner-friendly Python tool that shows how **data file recovery** works — and is useful every day.
It works with **`.txt` files only**, needs **no extra libraries**, and is small enough to read in one sitting (about 450 lines of plain Python, comments included).

It does two things:

| | What it does | When to use it |
|---|---|---|
| **Safe delete + restore** | Moves a `.txt` file into a private "vault" instead of erasing it, remembers where it came from, and brings it back on request. | Every day, like a recycle bin for the terminal. |
| **Deep scan** | Reads a disk image byte by byte and pulls out every piece that looks like readable text. | To learn how real recovery tools find "deleted" data, or to look for lost text inside an image. |

> **Please read [DISCLAIMER.md](DISCLAIMER.md) before using this on anything important.**
> This is an educational project. It is not a replacement for backups.

---

## How file recovery works (in plain words)

When you delete a file in Windows, macOS or Linux, the computer usually does **not** wipe the data.
It only crosses the file's name off the "table of contents" and marks the space as free.
The text itself stays on the disk until something new is written over it.

This project shows both sides of that idea:

1. **Safe delete** — we never throw the file away. We move it to a vault and keep a notebook (the log) of where it came from.
2. **Deep scan** — we ignore the table of contents and read the raw bytes, looking for text. This is called *file carving*.

## Quick start

You need **Python 3.9 or newer**. Nothing else.

```bash
git clone https://github.com/<your-name>/txt-file-recovery.git
cd txt-file-recovery

python -m txt_recovery demo
```

On Windows, if `python` is not found, use `py` instead (for example `py -m txt_recovery demo`).

The `demo` command builds everything inside a new folder called `txt_recovery_demo`, so it cannot touch your real files.

### Optional: install the `txt-recovery` command

```bash
pip install .
txt-recovery list
```

After installing, you can type `txt-recovery` instead of `python -m txt_recovery`.

## Usage

```text
python -m txt_recovery [--vault FOLDER] <command> ...
```

### Safely delete files

```bash
python -m txt_recovery delete notes.txt
python -m txt_recovery delete a.txt b.txt c.txt
```

The files move into the vault. If one file cannot be handled (for example it is not a `.txt` file), the others are still processed.

### See what can be restored

```bash
python -m txt_recovery list
```

```text
ID   DELETED AT            FILE
1    2026-11-27 02:07:37   /home/you/notes.txt
```

### Restore a file

```bash
python -m txt_recovery restore 1
python -m txt_recovery restore 1 --to ~/Desktop
```

- The file goes back to its original folder (or to `--to`). The folder is re-created if it is gone.
- An existing file is **never overwritten**. You get `notes (restored).txt` instead.
- The program compares a fingerprint (SHA-256) taken at deletion time with the file now, and tells you if the saved copy was changed.

### Deep-scan a disk image

```bash
python -m txt_recovery scan disk.img
python -m txt_recovery scan disk.img --out found_text --min 50
```

```text
Found 2 readable piece(s). Saved in: found_text
  recovered_1.txt  found at byte 20512  size 174 bytes
  recovered_2.txt  found at byte 51710  size 78 bytes
```

- `--out` is the folder for the results. It must be new or empty. Without it, a folder named `recovered_<date>_<time>` is created.
- `--min` is the shortest piece of text to keep, in characters (default 30, minimum 5).
- The image is opened **read-only**. It is never changed.
- You can get a disk image from a disk-imaging tool. Follow that tool's own instructions and always write the image to a *different* drive than the one you are copying.

### Run the demonstration

```bash
python -m txt_recovery demo
python -m txt_recovery demo my_demo_folder
```

Example output (your paths will differ):

```text
PART 1 - Safe delete and restore
  1. We created the file: /home/you/txt_recovery_demo/my_notes.txt
  2. We deleted it with the Guard. Still in its folder? False
  3. The Record Keeper wrote it in the log as number 1
     Files waiting in the vault: 1
  4. The Rescuer brought it back to: /home/you/txt_recovery_demo/my_notes.txt
     Fingerprint check passed? True
     Text identical to the original? True

PART 2 - Deep scan of a fake disk
  1. We built a fake disk: /home/you/txt_recovery_demo/fake_disk.img (62300 bytes)
     It holds two texts hidden between random bytes. Imagine they were deleted long ago.
  2. The Detective scanned the disk and found 2 readable pieces:
     - recovered_1.txt | found at byte 20512 | size 174 bytes
     - recovered_2.txt | found at byte 51710 | size 78 bytes
  3. Both hidden texts recovered exactly? True
```

### Where is the vault?

By default in your home folder, in a folder called `.txt_recovery_vault`
(for example `C:\Users\you\.txt_recovery_vault` on Windows, `/home/you/.txt_recovery_vault` on Linux).
It contains the saved files in `files/` and the notebook `log.json`.
Use `--vault FOLDER` (before the command) to use a different place.

## Limitations

Being honest about what this tool **cannot** do:

- **`.txt` files only.** Other file types are refused by `delete` and are not meaningful for `scan`.
- **`restore` only brings back files you deleted with this tool's `delete` command.** It cannot undelete files removed by Windows, macOS, Linux or another program.
- **`scan` works on disk image files, not on live drives.** It refuses anything that is not an ordinary file, and anything larger than 200 MB.
- **`scan` finds plain English text and UTF-8 text (such as Arabic).** It does not find UTF-16 files or old code-page encodings (for example Windows-1256).
- **`scan` cannot recover file names, dates or folders.** It only finds text, so results are named `recovered_1.txt`, `recovered_2.txt`, ...
- **`scan` can be wrong.** Two text files stored next to each other may come out as one piece, and some pieces it finds are not real files (for example text inside programs).
- **Overwritten data is gone.** If new data was written over the old text, no tool can bring it back.
- **The vault is not secure.** Files in the vault are plain, readable copies. `delete` is *not* a secure erase.

## Project layout

```text
txt-file-recovery/
├── README.md              <- you are here
├── DISCLAIMER.md          <- safety notes, please read
├── LICENSE                <- MIT license
├── pyproject.toml         <- lets you run "pip install ."
├── .gitignore
├── .github/workflows/
│   └── tests.yml          <- runs the tests automatically on GitHub
├── docs/student-guides/   <- Arabic PDF guides for the team (see below)
├── txt_recovery_single_file.py  <- the whole program in ONE file (see below)
├── tools/
│   └── make_single_file.py      <- builds the one-file version
├── txt_recovery/          <- the program
│   ├── __main__.py        <- starts the program (python -m txt_recovery)
│   ├── main.py            <- reads your command and calls the right helper
│   ├── safe_delete.py     <- moves a .txt file into the vault
│   ├── recovery_log.py    <- the notebook: log.json, numbers, fingerprints
│   ├── restore.py         <- lists the vault and brings files back
│   ├── deep_scan.py       <- finds readable text inside a disk image
│   └── demo.py            <- runs a safe demonstration
└── tests/                 <- automatic tests, one file per part
```

### How the parts work together

```text
                    you type a command
                            |
                        main.py
        ____________________|______________________
       |              |              |             |
    delete       list / restore     scan          demo
       |              |              |         (uses all of them)
 safe_delete.py   restore.py    deep_scan.py
       \_____________/
              |
       recovery_log.py  ->  vault/log.json
```

### The one-file version

`txt_recovery_single_file.py` is the whole program glued into **one file** — all four team members' parts, in order, each under its own heading.
Copy that single file anywhere and run it. It needs nothing else:

```bash
python txt_recovery_single_file.py demo
python txt_recovery_single_file.py delete notes.txt
```

It uses the same vault as the folder version, so both see the same deleted files.
It is **built automatically** from the files in `txt_recovery/` — please do not edit it by hand. After you change any file in `txt_recovery/`, rebuild it:

```bash
python tools/make_single_file.py
```

A test (`test_big_file_is_up_to_date`) fails if you forget.

### Arabic guides (دلائل بالعربية)

The folder [`docs/student-guides/`](docs/student-guides/) holds seven Arabic PDF guides written for people with no programming background:
a master guide for the whole project (`00_Master_Guide.pdf`), one guide for each of the four team members (`01` to `04`)
explaining that member's part of the code and how to present it, a step-by-step guide to installing Python
and running the program on your own computer (`05_How_To_Run_The_Program.pdf`),
and a guide to opening and running the project in PyCharm (`05_Run_in_PyCharm.pdf`).

## Run the tests

```bash
python -m unittest -v
```

All tests should end with `OK`. The tests use temporary folders, so they never touch your real files or your real vault.

## Contributing

Ideas and fixes are welcome. Please keep the code simple and readable — this project is meant for learning — and make sure `python -m unittest` passes before you open a pull request.

## Authors

Made by a team of four students as a college project on data file recovery.
Replace this line with your names.

## License

[MIT](LICENSE). Use it freely, but read the [disclaimer](DISCLAIMER.md).

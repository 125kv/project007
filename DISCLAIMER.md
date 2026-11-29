# Safety Disclaimer

**TXT File Recovery is an educational project.** It was written by students to demonstrate how data file recovery works.
Please read this page before you use it on anything that matters to you.

## 1. This is not a backup

Keep real backups of every file you care about. This tool can move, restore and read files, and like any software it can have bugs.
Do not rely on it as the only copy of important data.

## 2. No warranty

The software is provided **"as is"**, without warranty of any kind, under the [MIT License](LICENSE).
The authors are not responsible for lost, damaged or exposed data, or for any other harm caused by using it.
You use it at your own risk.

## 3. What the program does to your files

| Command | What it changes |
|---|---|
| `delete` | **Moves** a `.txt` file into the vault folder and writes a line in `log.json`. It does not erase anything. |
| `restore` | **Moves** a file out of the vault back to a folder. It never overwrites an existing file. |
| `scan` | **Reads** one image file and **creates new files** in a new or empty output folder. It never changes the image, and it refuses to write into a folder that already has files in it. |
| `demo` | Creates and changes files only inside its own demo folder, and refuses to run in a folder that already has files. |

The program never formats a disk, never writes to a disk or partition directly, and never deletes anything permanently.

## 4. Safe delete is not secure erase

Files in the vault are plain, readable copies stored in your home folder.
Anyone who can open your user account can read them.
**Do not use `delete` to get rid of passwords or private data** — it keeps them on purpose. To remove files from the vault for good, delete the vault folder yourself (by default `.txt_recovery_vault` in your home folder).

## 5. Deep scan is limited

- It works on disk **image files**, not on live drives, and refuses images larger than 200 MB.
- It can find only plain English and UTF-8 text. It cannot recover file names, dates, folders, other file types or text that has been overwritten.
- It can return false results and can join two neighbouring files into one.
- It is a learning tool. It is **not** a forensic tool and its output must not be used as evidence.

## 6. Use it only on data you are allowed to inspect

Only scan images of disks and files that belong to you, or that the owner has clearly allowed you to examine.
Reading other people's data without permission can be illegal. Respect people's privacy.

## 7. If you really lost important data

Stop using the device right away — every new write can destroy the data you want back — and ask a professional data recovery service or an experienced technician.
Do not install or run recovery software on the same drive you are trying to recover from.

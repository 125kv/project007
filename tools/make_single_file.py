"""Builds txt_recovery_single_file.py: every file of the program glued together into ONE file.

Run it from the project folder whenever you change something inside txt_recovery/:

    python tools/make_single_file.py
"""

import ast
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE = os.path.join(ROOT, "txt_recovery")
OUTPUT = os.path.join(ROOT, "txt_recovery_single_file.py")

# The order the parts appear in the big file.
PARTS = ["recovery_log.py", "safe_delete.py", "restore.py", "deep_scan.py", "demo.py", "main.py"]

# Small text changes, because the code now lives in a different file.
REPLACEMENTS = [
    ("python -m txt_recovery", "python txt_recovery_single_file.py"),
    ("This file remembers", "This part remembers"),
]

HEADER = '''"""TXT File Recovery - everything in ONE file.

This file is built automatically from the files inside the txt_recovery folder
(by tools/make_single_file.py). It does exactly the same work, so you can copy
this one file anywhere and run it. To change the program, change the real files
and build this file again.

Run it:
    python -m txt_recovery demo
    python -m txt_recovery delete notes.txt
    python -m txt_recovery list
    python -m txt_recovery restore 1
    python -m txt_recovery scan disk.img

What is inside, in order:
{contents}
"""'''


def read_part(name):
    """Return (docstring, imports, body) of one file of the program."""
    with open(os.path.join(PACKAGE, name), encoding="utf-8") as file:
        source = file.read()
    tree = ast.parse(source)
    lines = source.split("\n")

    skip = set()  # line numbers we do not copy: the docstring and the imports
    imports = []
    for index, node in enumerate(tree.body):
        is_docstring = index == 0 and isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        is_import = isinstance(node, (ast.Import, ast.ImportFrom))
        if is_docstring or is_import:
            skip.update(range(node.lineno - 1, node.end_lineno))
        if is_import and not (isinstance(node, ast.ImportFrom) and node.module.startswith("txt_recovery")):
            imports.append(ast.unparse(node))

    body = "\n".join(line for number, line in enumerate(lines) if number not in skip).strip("\n")
    return ast.get_docstring(tree), imports, body


def build():
    """Return the text of the big file."""
    all_imports = {"import sys"}
    sections = []
    contents = []
    for number, name in enumerate(PARTS, 1):
        docstring, imports, body = read_part(name)
        all_imports.update(imports)
        title = docstring.split("\n")[0]
        contents.append("    " + str(number) + ". " + title + "  (" + name + ")")

        rule = "# " + "=" * 76
        banner = [rule] + [("# " + line).rstrip() for line in docstring.split("\n")] + [rule]
        sections.append("\n".join(banner) + "\n\n\n" + body)

    ordered_imports = sorted(all_imports, key=lambda text: (text.startswith("from"), text))
    text = (
        HEADER.format(contents="\n".join(contents))
        + "\n\n"
        + "\n".join(ordered_imports)
        + "\n\n\n"
        + "\n\n\n".join(sections)
        + '\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n'
    )
    for old, new in REPLACEMENTS:
        text = text.replace(old, new)
    return text


if __name__ == "__main__":
    with open(OUTPUT, "w", encoding="utf-8", newline="\n") as file:
        file.write(build())
    print("Built", OUTPUT)

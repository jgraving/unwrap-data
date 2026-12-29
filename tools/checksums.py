"""Record and check the SHA-256 checksum of every data file.

Usage, from the folder of the repository (Python 3.10 or newer, nothing to install)::

    python tools/checksums.py check                     # files against SHA256SUMS
    python tools/checksums.py check --base origin/main  # also against another commit
    python tools/checksums.py write                     # write SHA256SUMS

The first check can also be made without this script: ``sha256sum -c SHA256SUMS``.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

#: The list of checksums, in the format of ``sha256sum``.
LIST = "SHA256SUMS"
#: Files and folders that hold no data. Every other file in Git counts as data,
#: so a new data folder is covered without a change here.
NOT_DATA = {LIST, "README.md", "LICENSE", "CITATION.bib", ".zenodo.json",
            ".gitignore", ".gitattributes", ".github", "tools"}


def git(*arguments: str) -> str:
    """The output of a Git command."""
    return subprocess.run(["git", *arguments], check=True, capture_output=True,
                          encoding="utf-8").stdout


def is_data(path: str) -> bool:
    """Whether a path in the repository is a data file."""
    return path.split("/")[0] not in NOT_DATA


def sha256(path: str | Path) -> str:
    """The SHA-256 checksum of a file."""
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def data_files() -> dict[str, str]:
    """``{path: checksum}`` of every data file in the working folder."""
    paths = git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")
    return {path: sha256(path) for path in sorted(set(paths))
            if path and is_data(path) and Path(path).is_file()}


def read_list(text: str) -> dict[str, str]:
    """``{path: checksum}`` from the text of a list of checksums."""
    lines = (line.split("  ", 1) for line in text.splitlines() if line)
    return {path: checksum for checksum, path in lines}


def compare(files: dict[str, str], recorded: dict[str, str]) -> list[str]:
    """One line for each data file that is not as recorded."""
    problems = []
    for path in sorted(files.keys() | recorded.keys()):
        if path not in files:
            problems.append(f"missing      {path}")
        elif path not in recorded:
            problems.append(f"not in list  {path}")
        elif files[path] != recorded[path]:
            problems.append(f"changed      {path}")
    return problems


def changed_since(base: str) -> list[str]:
    """One line for each data file of the commit ``base`` that the current
    commit changes, moves or deletes. This compares the files in Git and does
    not read the list, so changing a file and its checksum together is found."""
    rows = git("diff", "--no-renames", "--name-status", "-z", base, "HEAD").split("\0")
    names = {"M": "changed", "D": "deleted", "T": "changed"}
    return [f"{names.get(status, status):<12} {path}"
            for status, path in zip(rows[::2], rows[1::2])
            if status != "A" and is_data(path)]


def main() -> int:
    """Run one command. Returns 1 when a data file is not as it should be."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["check", "write"])
    parser.add_argument("--base", help="also compare the data files with this commit")
    arguments = parser.parse_args()

    files = data_files()
    if arguments.command == "write":
        text = "".join(f"{checksum}  {path}\n" for path, checksum in files.items())
        Path(LIST).write_text(text, encoding="utf-8", newline="\n")
    else:
        problems = compare(files, read_list(Path(LIST).read_text(encoding="utf-8")))
        if problems:
            print(f"Not as recorded in {LIST}:", *problems, sep="\n  ")
        if arguments.base:
            changes = changed_since(arguments.base)
            if changes:
                print("Data files that were already in the repository and are different now:",
                      *changes, sep="\n  ")
            problems += changes
        if problems:
            return 1
    print(f"{len(files)} data files, as recorded in {LIST}")
    print(f"Fingerprint of the list: {sha256(LIST)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

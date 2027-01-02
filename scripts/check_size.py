"""Fail when a packaged list is longer than on the base branch.

    python scripts/check_size.py [--base origin/dev]

An entry stands for a word that the o2i rules read wrong, so a repaired rule
makes a list shorter. The check counts the rows of each TSV file and the
``entries`` of each fragment sidecar.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = "o2i_lexicons/data"


def sizes(files: dict[str, str]) -> dict[str, int]:
    """The length of each list in *files*, a mapping of path to text."""
    out = {}
    for path, text in files.items():
        if path.endswith(".tsv"):
            out[path] = sum(1 for line in text.splitlines() if line and not line.startswith("#"))
        else:
            for name, count in json.loads(text)["entries"].items():
                out[f"{path} {name}"] = count
    return out


def is_list(path: str) -> bool:
    return path.endswith(".tsv") or ("/fragments/" in path and path.endswith(".meta.json"))


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, encoding="utf-8").stdout


def base_files(ref: str) -> dict[str, str]:
    paths = git("ls-tree", "-r", "--name-only", ref, "--", DATA).splitlines()
    return {path: git("show", f"{ref}:{path}") for path in paths if is_list(path)}


def head_files() -> dict[str, str]:
    paths = (p.relative_to(ROOT).as_posix() for p in (ROOT / DATA).rglob("*") if p.is_file())
    return {path: (ROOT / path).read_text(encoding="utf-8") for path in paths if is_list(path)}


def grown(before: dict[str, int], after: dict[str, int]) -> list[tuple[str, int, int]]:
    """The lists of *after* that are longer than in *before*. A list that is not in *before* counts from 0."""
    return [(name, before.get(name, 0), count) for name, count in sorted(after.items()) if count > before.get(name, 0)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="origin/dev")
    before, after = sizes(base_files(parser.parse_args().base)), sizes(head_files())
    longer = grown(before, after)
    for name, old, new in longer:
        print(f"{name}: {old} -> {new}")
    print(f"{len(after)} lists, {sum(before.values())} -> {sum(after.values())} entries, {len(longer)} longer")
    if longer:
        print("Repair the rule in orthography2ipa. See docs/contributing.md, 'The lexicon only gets smaller'.")
    return 1 if longer else 0


if __name__ == "__main__":
    sys.exit(main())

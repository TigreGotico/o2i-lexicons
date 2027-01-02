"""Merge the word rows of a language into its packaged lexicon.

    python scripts/word_rows.py <code>

``sources/<code>/word_rows.tsv`` holds words whose reading a dictionary build
does not give: an inflected form or a compound that the dictionary lacks, a
loan, or a word whose dictionary reading a screen refuses. Each row has the
word, the reading, the reason class and the source of the reading. Run the
script after the build of the language. A second run changes nothing.

A row goes to the exception file and replaces the reading that the build gives
the same word. The merge stops when the word is a homograph.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

import lexicon_build as lb  # noqa: E402
import o2i_lexicons  # noqa: E402
from o2i_lexicons.schema import EVERY_WORD  # noqa: E402

HEADER = ["word", "ipa", "reason", "source"]
BASIS = {
    "lexical_stress": "The spelling does not show the stressed syllable of the word; the source of "
                      "the row gives it.",
    "irregular": "The spelling does not show a sound of the word; the source of the row gives it.",
    "homograph_default": "The spelling has more than one reading; the row gives the usual one.",
    "loanword": "The word keeps a foreign spelling; the source of the row gives the reading.",
}


def read_rows(path: Path) -> dict[str, tuple[str, str, str]]:
    """The rows as ``{word: (reading, reason, source)}``."""
    header, *lines = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()]
    if header != HEADER or any(len(f) != 4 or not all(f) or f[2] not in BASIS for f in lines):
        raise SystemExit(f"{path}: a row needs the fields {HEADER} and a reason of {sorted(BASIS)}")
    rows = {word: (ipa, reason, source) for word, ipa, reason, source in lines}
    if list(rows) != sorted(rows) or len(rows) != len(lines):
        raise SystemExit(f"{path}: the words must be sorted, with no word twice")
    return rows


def read_entries(tsv: Path) -> dict[str, str]:
    return dict(line.split("\t") for line in tsv.read_text(encoding="utf-8").splitlines())


#: The maps of a sidecar that have a key for each word.
PER_WORD = ("reasons", "citations", "gaps", "lexical_classes", "confirmation")


def forget(meta: dict, word: str) -> None:
    """Remove *word* from each per-word map and each word list of the sidecar."""
    for key, value in meta.items():
        if key in PER_WORD:
            value.pop(word, None)
        elif isinstance(value, dict) and word in value.get("words", ()):
            value["words"].remove(word)


def remove(entries: dict[str, str], meta: dict) -> None:
    """Drop the word rows, so that *entries* and *meta* are those of the build."""
    for word in meta.pop("word_rows", {}).get("words", ()):
        entries.pop(word, None)
        forget(meta, word)


def with_default(values: dict[str, str]) -> dict[str, str]:
    """*values* with the most frequent value under ``*``, which holds for each word that has no key."""
    values = {word: value for word, value in values.items() if word != EVERY_WORD}
    usual = Counter(values.values()).most_common(1)[0][0]
    return {EVERY_WORD: usual, **{word: value for word, value in values.items() if value != usual}}


#: Words of ``verb_form_homographs.tsv`` whose second reading is of Portugal only.
ONE_READING = {"pesa", "derrete", "voltes", "abordo", "postes"}


def homographs(code: str) -> set[str]:
    """Each word that a homograph list of the repository names for the language of *code*."""
    language, listed = code[:2], set(lb.HOMOGRAPHS.get(code, ()))
    if language == "nl":
        from build_nl_int_residual import HOMOGRAPH_WORDS
        return listed | HOMOGRAPH_WORDS
    files = {"pt": ["bifonia_homographs.txt"]}.get(language, [])
    if code.startswith("pt-BR"):
        files += [f"pt-BR/{name}" for name in ("verb_form_homographs.tsv", "form_homographs.tsv",
                                               "strong_preterite_homographs.tsv", "verb_form_withheld.txt")]
    for name in files:
        lines = (ROOT / "sources" / name).read_text(encoding="utf-8").splitlines()
        listed.update(line.split("\t")[0] for line in lines if line and line[0] != "#")
    return listed - ONE_READING


def add(entries: dict[str, str], meta: dict, code: str, rows: dict[str, tuple[str, str, str]]) -> None:
    refused = sorted(rows.keys() & homographs(code))
    if refused:
        raise SystemExit(f"{code}: {len(refused)} rows are homographs: {refused[:20]}")
    for word, (ipa, reason, source) in rows.items():
        forget(meta, word)
        entries[word] = ipa
        meta["reasons"][word] = reason
        meta["citations"][word] = source
        if "confirmation" in meta:
            meta["confirmation"][word] = "word_row"
    for reason in {r for _, r, _ in rows.values()}:
        meta["reason_basis"].setdefault(reason, BASIS[reason])
    if rows and "confirmation" in meta:
        meta["confirmation_basis"]["word_row"] = "the citation of the word names its source"
    if len(rows) == len(entries):
        for key in ("reasons", "citations"):
            meta[key] = with_default(meta[key])
    meta["word_rows"] = {"count": len(rows), "input": f"sources/{code}/word_rows.tsv", "words": sorted(rows)}


def merge(code: str, rows: dict[str, tuple[str, str, str]]) -> dict[str, int]:
    exceptions, patches = o2i_lexicons.tsv_path(code), o2i_lexicons.patch_tsv_path(code)
    entries, meta = read_entries(exceptions), o2i_lexicons.load_meta(code)
    patched, patch_meta = read_entries(patches), o2i_lexicons.load_patch_meta(code)
    remove(entries, meta)
    add(entries, meta, code, rows)
    replaced = [w for w in rows if w in patched]
    for word in replaced:
        del patched[word]
        forget(patch_meta, word)
    lb.write_lexicon(exceptions.parent, exceptions.stem, entries, meta)
    lb.write_lexicon(patches.parent, patches.stem, patched, patch_meta)
    return {"rows in": len(rows), "patches replaced": len(replaced), "exception entries": len(entries),
            "patch entries": len(patched), **Counter(r for _, r, _ in rows.values())}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("code")
    args = ap.parse_args(argv)
    if "build_regional" in (command := o2i_lexicons.load_meta(args.code)["build_command"]):
        raise SystemExit(f"{args.code} is a computed variety: run {command}")
    print(json.dumps(merge(args.code, read_rows(ROOT / "sources" / args.code / "word_rows.tsv"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())

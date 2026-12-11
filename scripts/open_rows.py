"""Helpers that the generators of open-vowel rows share.

A row of these classes is the o2i rules reading of a word with only the stressed
⟨e⟩ or ⟨o⟩ opened. ``open_reading`` makes that reading and ``refusal`` applies the
homograph guard of the repository.
"""
from __future__ import annotations

import functools
import json
import sys
import unicodedata
from pathlib import Path
from typing import Iterable, Iterator

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

import lexicon_build as lb  # noqa: E402
from orthography2ipa import G2P, Pipeline  # noqa: E402
from o2i_lexicons.schema import validate_tsv  # noqa: E402

SOURCES = ROOT / "sources"
DATA = ROOT / "o2i_lexicons" / "data"
OPEN = {"e": "ɛ", "o": "ɔ"}
CLOSE = {"ɛ": "e", "ɔ": "o"}


@functools.cache
def rules_engine(code: str) -> G2P:
    return G2P(code, expose_ambiguous_endings=False, pipeline=Pipeline(lexicon={}))


def read_list(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


def read_rows(path: Path) -> list[list[str]]:
    """The rows of a TSV file with a header line, as lists of fields."""
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]


def write_tsv(path: Path, header: list[str], rows: Iterable[Iterable[str]]) -> None:
    path.write_text("".join("\t".join(r) + "\n" for r in [header, *rows]), encoding="utf-8")


def stressed_index(reading: str) -> int | None:
    """The index of the plain close ⟨e⟩ or ⟨o⟩ that carries the one stress mark of *reading*, or ``None``."""
    if reading.count("ˈ") != 1:
        return None
    at = next((i for i in range(reading.index("ˈ"), len(reading)) if reading[i] in lb.VOWELS), None)
    if at is None or reading[at] not in OPEN or unicodedata.combining(reading[at + 1:at + 2] or "a"):
        return None
    return at


@functools.cache
def open_reading(word: str, code: str) -> str | None:
    """The rules reading of *word* with its stressed ⟨e⟩ or ⟨o⟩ open, or ``None`` when the rules read it open
    already, or do not stress a plain ⟨e⟩ or ⟨o⟩."""
    reading = rules_engine(code).transcribe(word)
    at = stressed_index(reading)
    return None if at is None else reading[:at] + OPEN[reading[at]] + reading[at + 1:]


def inventory_problem(word: str, ipa: str, code: str) -> bool:
    """Whether *ipa* has a phone outside the inventory of *code*."""
    return bool(validate_tsv(f"{word}\t{ipa}\n", code))


def height(ipa: str) -> str | None:
    """``close`` or ``open`` for the stressed ⟨e⟩ or ⟨o⟩ of *ipa*, else ``None``."""
    vowel = lb.stressed_vowel(ipa)
    return "close" if vowel in ("e", "o") else "open" if vowel in ("ɛ", "ɔ") else None


def reading_heights(row: dict) -> set[str | None]:
    """The heights of the readings of a lexicon row; ``ipa_narrow`` may list several, separated by commas."""
    return {height(reading.strip()) for reading in row["ipa_narrow"].split(",")}


def lexicon_rows(path: Path) -> Iterator[dict]:
    """The rows of the unified pronunciation lexicon."""
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            yield json.loads(line)


#: The rows of the unified lexicon that are dictionary readings of a lect: Michaelis and the pt.wiktionary Brazil
#: lines for pt-BR (the Portal rows of São Paulo and Rio are one weak source and never count), Infopédia for pt-PT.
def is_dictionary_row(row: dict, code: str) -> bool:
    if code == "pt-BR":
        return row["region"] == "pt-BR" and bool(row["michaelis_url"] or row["wiktionary_url"])
    return row["region"] == "pt-PT" and bool(row["infopedia_url"])


def dictionary_close_rows(path: Path, words: Iterable[str], code: str) -> list[list[str]]:
    """``[word, headword, region, pos, reading]`` for each dictionary reading of a spelling of *words*
    that reads its stressed vowel close, when no dictionary reading of that spelling reads it open."""
    wanted = set(words)
    found: dict[str, list[dict]] = {}
    for row in lexicon_rows(path):
        word = row["word"].lower()
        if word in wanted and is_dictionary_row(row, code):
            found.setdefault(word, []).append(row)
    out = []
    for word, rows in sorted(found.items()):
        heights = {h for r in rows for h in reading_heights(r)}
        if "close" in heights and "open" not in heights:
            out += [[word, r["word"], r["region"], r["pos"] or "-", r["ipa_narrow"]]
                    for r in rows if "close" in reading_heights(r)]
    return out

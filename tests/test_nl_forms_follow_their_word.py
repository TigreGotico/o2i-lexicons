"""A row "form of X" starts with the reading of X in the same variety, when X has a row too."""

import csv
import re
from pathlib import Path

import pytest

SOURCES = Path(__file__).parents[1] / "sources"


def _rows(code):
    with open(SOURCES / code / "word_rows.tsv", encoding="utf-8") as file:
        return {row["word"]: row for row in csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE)}


def _sounds(ipa):
    """The reading without what an ending can change: stress, length, the kind of r, the voice of a consonant, the glide of ⟨w⟩ and ⟨i⟩."""
    return re.sub("[ˈː\u0325 ]", "", ipa).translate(str.maketrans("ɹvzdbɣχʋwj", "rfstpxxuui"))


def _base(row):
    match = re.match("form of (.+?):", row["source"]) if row else None
    return match and match[1]


@pytest.mark.parametrize("code", ["nl-NL", "nl-BE"])
def test_a_form_starts_with_the_reading_of_its_word(code):
    rows, northern = _rows(code), _rows("nl-NL")
    checked, wrong = 0, []
    for word, row in rows.items():
        base = rows.get(_base(row) or _base(northern.get(word)))
        if not base or word[:3] != base["word"][:3]:
            continue
        checked += 1
        reading = _sounds(base["ipa"])
        start = reading[: max(2, len(reading) - 2)]
        if not _sounds(row["ipa"]).startswith(start):
            wrong.append((word, row["ipa"], base["word"], base["ipa"]))
    assert checked > 500
    assert wrong == []

"""The packaged files of the computed varieties are the output of ``scripts/build_regional.py``."""
import sys
from pathlib import Path

import pytest

import o2i_lexicons

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_regional  # noqa: E402
import word_rows  # noqa: E402
from regional_sounds import is_vowel, sounds  # noqa: E402


def rows(code):
    return word_rows.read_rows(ROOT / "sources" / code / "word_rows.tsv")


@pytest.mark.parametrize("code", ["nl-NL-x-groninge", "pt-BR-x-sul", "pt-PT-x-minho"])
def test_the_packaged_file_is_the_script_output(code):
    entries, _ = build_regional.build(code, rows(code))
    assert entries == word_rows.read_entries(o2i_lexicons.tsv_path(code))


@pytest.mark.parametrize("code", sorted(build_regional.NATIONAL))
def test_each_row_is_in_the_package(code):
    packaged = word_rows.read_entries(o2i_lexicons.tsv_path(code))
    assert {word: packaged.get(word) for word in rows(code)} == {word: row[0] for word, row in rows(code).items()}


def test_the_row_merge_refuses_a_computed_variety():
    with pytest.raises(SystemExit, match="is a computed variety"):
        word_rows.main(["pt-PT-x-minho"])


def doubled(reading):
    """How many consonants of *reading* are the same as the sound before them."""
    word = [sound.ipa for sound in sounds(reading)]
    return sum(a == b and not is_vowel(a) for a, b in zip(word, word[1:]))


@pytest.mark.parametrize("code", [code for code in o2i_lexicons.available_codes()
                                  if code.startswith(("pt-", "nl-")) and code not in ("pt-PT", "pt-BR", "nl-NL")])
def test_no_regional_reading_doubles_a_consonant(code):
    nation = "nl-NL" if code.startswith("nl") else "pt-BR" if code.startswith(("pt-BR", "pt-UY")) else "pt-PT"
    national = word_rows.read_entries(o2i_lexicons.tsv_path(nation))
    regional = word_rows.read_entries(o2i_lexicons.tsv_path(code))
    # Two parts of a hyphenated word can meet in one consonant (caçador-recoletor).
    assert [word for word, ipa in regional.items()
            if "-" not in word and doubled(ipa) > doubled(national.get(word, ""))] == []

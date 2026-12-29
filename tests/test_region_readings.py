"""The comparison of the regional readings before and after a change."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import region_readings  # noqa: E402


@pytest.fixture
def runs(tmp_path):
    def write(code, before, after):
        for name, readings in (("before", before), ("after", after)):
            (tmp_path / name).mkdir(exist_ok=True)
            (tmp_path / name / f"{code}.json").write_text(json.dumps(readings), encoding="utf-8")
        return tmp_path / "before", tmp_path / "after"
    return write


def test_a_word_that_falls_back_to_the_rules_is_counted(runs, capsys):
    # pt-PT-x-braga takes no lexicon of another variety, and "zzz" has no row.
    assert region_readings.compare(*runs("pt-PT-x-braga", {"zzz": "a"}, {"zzz": "b"})) == 1
    assert capsys.readouterr().out == "pt-PT-x-braga\trules\tzzz\ta\tb\n"


def test_a_word_of_the_national_lexicon_is_listed_as_inherited(runs, capsys):
    word = sorted(region_readings.entries("pt-PT") - region_readings.entries("pt-PT-x-coimbra"))[0]
    assert region_readings.compare(*runs("pt-PT-x-coimbra", {word: "a"}, {word: "b"})) == 0
    assert f"inherited\t{word}\ta\tb" in capsys.readouterr().out


def test_a_word_with_an_entry_of_the_variety_is_listed_and_an_equal_reading_is_not(runs, capsys):
    word = sorted(region_readings.entries("pt-PT-x-braga"))[0]
    assert region_readings.compare(*runs("pt-PT-x-braga", {word: "a", "zzz": "a"}, {word: "b", "zzz": "a"})) == 0
    assert capsys.readouterr().out == f"pt-PT-x-braga\town\t{word}\ta\tb\n"


def test_two_runs_with_other_words_are_refused(runs):
    with pytest.raises(SystemExit, match="did not read the same words"):
        region_readings.compare(*runs("pt-PT-x-braga", {"a": "a"}, {"b": "a"}))

"""The size check finds each list that got longer."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_size import grown, sizes  # noqa: E402


def test_counts_rows_and_fragment_lists():
    files = {"data/nl-NL/ipadict.tsv": "# head\naap\taːp\nnoot\tnoᵊt\n",
             "data/fragments/nl.meta.json": '{"entries": {"joins": 7}}'}
    assert sizes(files) == {"data/nl-NL/ipadict.tsv": 2, "data/fragments/nl.meta.json joins": 7}


def test_a_shorter_list_does_not_pay_for_a_longer_one():
    assert grown({"a": 10, "b": 5}, {"a": 2, "b": 6}) == [("b", 5, 6)]


def test_a_new_list_counts_from_zero():
    assert grown({}, {"a": 1}) == [("a", 0, 1)]


def test_the_same_or_a_shorter_list_passes():
    assert grown({"a": 3, "b": 3}, {"a": 3, "b": 2}) == []

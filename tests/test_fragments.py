"""The packaged IR fragments: which codes they serve and what they change."""
import json
import tomllib
from pathlib import Path

import pytest
from orthography2ipa import G2P, Pipeline

import o2i_lexicons

ROOT = Path(__file__).parent.parent
ENTRY_POINTS = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
    "project"]["entry-points"]["orthography2ipa.fragments"]
SIDECARS = sorted((o2i_lexicons.DATA_DIR / o2i_lexicons.FRAGMENT_DIR).glob("*.meta.json"))


@pytest.mark.parametrize("sidecar", SIDECARS, ids=lambda p: p.name)
def test_the_sidecar_describes_the_fragment(sidecar):
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    fragment = json.loads(o2i_lexicons.fragment_path(meta["langs"][0]).read_text(encoding="utf-8"))
    assert meta["langs"] == fragment["langs"]
    assert meta["entries"] == {key: len(value) for key, value in fragment["stress"].items()}
    assert (ROOT / meta["source_notes"]).is_file()


def test_each_code_of_a_fragment_has_an_entry_point():
    langs = [c for s in SIDECARS for c in json.loads(s.read_text(encoding="utf-8"))["langs"]]
    assert sorted(langs) == sorted(ENTRY_POINTS)
    assert set(ENTRY_POINTS.values()) == {"o2i_lexicons:fragment_path"}


def test_a_code_with_no_fragment_is_an_error():
    with pytest.raises(LookupError, match="pt-PT"):
        o2i_lexicons.fragment_path("pt-PT")


# zithoogte: ANS §1.6.1, a compound keeps the stress of its first part, and its
# second part keeps the [h] of hoogte. domenica: DìPIn, the stress is on the third
# syllable from the end, and the regional spec keeps it.
@pytest.mark.parametrize("code, word, start", [
    ("nl-NL", "zithoogte", "ˈzɪt"),
    ("nl-BE", "zithoogte", "ˈzɪt"),
    ("it-IT-x-roma", "domenica", "doˈme"),
])
def test_the_fragment_places_the_stress(code, word, start):
    fragment = json.loads(o2i_lexicons.fragment_path(code).read_text(encoding="utf-8"))
    assert G2P(code, pipeline=Pipeline(fragments=(fragment,))).transcribe_word(word).startswith(start)

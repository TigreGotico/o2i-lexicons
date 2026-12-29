"""The packaged IR fragments: which codes they serve and what they change."""
import functools
import json
import tomllib
from pathlib import Path

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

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
    counts = {key: len(value) for key, value in fragment["stress"].items()}
    counts["allophony"] = len(fragment.get("allophony", ()))
    counts["composition"] = len(fragment.get("composition", {}).get("first", ()))
    assert meta["entries"] == {key: count for key, count in counts.items() if count}
    assert (ROOT / meta["source_notes"]).is_file()


def test_each_code_of_a_fragment_has_an_entry_point():
    langs = [c for s in SIDECARS for c in json.loads(s.read_text(encoding="utf-8"))["langs"]]
    assert sorted(langs) == sorted(ENTRY_POINTS)
    assert set(ENTRY_POINTS.values()) == {"o2i_lexicons:fragment_path"}


def test_a_code_with_no_fragment_is_an_error():
    with pytest.raises(LookupError, match="fi"):
        o2i_lexicons.fragment_path("fi")


# zithoogte: ANS §1.6.1, a compound keeps the stress of its first part, and its
# second part keeps the [h] of hoogte. domenica: DìPIn, the stress is on the third
# syllable from the end, and the regional spec keeps it.
@pytest.mark.parametrize("code, word, start", [
    ("nl-NL", "zithoogte", "ˈz"),
    ("nl-BE", "zithoogte", "ˈz"),
    ("it-IT-x-roma", "domenica", "doˈm"),
])
def test_the_fragment_places_the_stress(code, word, start):
    fragment = json.loads(o2i_lexicons.fragment_path(code).read_text(encoding="utf-8"))
    assert G2P(code, pipeline=Pipeline(fragments=(fragment,))).transcribe_word(word).startswith(start)


@pytest.fixture(scope="module")
def engine():
    return functools.lru_cache(lambda code: G2P(code, pipeline=Pipeline(
        lexicon=packaged_lexicon(code), fragments=packaged_fragments(code))))


# Compounds and derived forms that no dictionary lists. The part that a dictionary lists gives the sound:
# INT for nl-NL (functie [ˈfʏŋksi], machine [maːˈʃinə], garage [χaːˈraːʒə], slag [slɑχ], geld [χɛlt]),
# Infopédia for pt-PT (auto- [awtɔ], tele- [tɛlɛ], micro- [mikɾɔ]).
@pytest.mark.parametrize("code, word, sound", [
    ("nl-NL", "functiegroep", "ksi"),
    ("nl-NL", "informatieavond", "tsi"),
    ("nl-NL", "vakantiegevoel", "nsi"),
    ("nl-BE", "functiegroep", "ksi"),
    ("nl-NL", "machinebouw", "ʃin"),
    ("nl-NL", "garagebox", "ʒə"),
    ("nl-NL", "slagroomtaart", "slɑχ"),
    ("nl-NL", "collegegeldavond", "χɛld"),
    ("pt-PT", "autovila", "awtɔ"),
    ("pt-PT", "teletrabalho", "tɛlɛ"),
    ("pt-PT", "microempresa", "mikɾɔ"),
])
def test_a_compound_that_no_lexicon_lists_keeps_the_sounds_of_its_parts(engine, code, word, sound):
    assert word not in packaged_lexicon(code)
    assert sound in engine(code).transcribe_word(word)


# Britfone: haven't [hˈævənt]. CMUdict: amicable [AE1 M IH0], colander [K AA1 L], photometer [T AA1 M].
@pytest.mark.parametrize("code, word, sound", [
    ("en-GB", "haven't", "ˈhæv"),
    ("en-GB", "haven’t", "ˈhæv"),
    ("en-US", "haven't", "ˈhæv"),
    ("en-CA", "haven't", "ˈhæv"),
    ("en-US", "amicable", "ˈæmɪ"),
    ("en-US", "colander", "ˈkɑl"),
    ("en-GB", "photometer", "ˈtɒm"),
])
def test_a_word_that_only_looks_like_a_stem_keeps_its_own_sound(engine, code, word, sound):
    assert sound in engine(code).transcribe(word)


# Martinon (1913), Comment on prononce le français: p. 269 village, million; p. 266 cheville; p. 275 damner;
# p. 283 baptême, sculpter, exemption; pp. 239, 242 aiguille, linguiste; p. 74 solennel; p. 336 initier.
# cheville, famille, septembre and anguille only look like a stem.
@pytest.mark.parametrize("code, word, reading", [
    ("fr-FR", "village", "vilaʒ"),
    ("fr-FR", "bidonvilles", "bidɔ̃vil"),
    ("fr-FR", "million", "miljɔ̃"),
    ("fr-FR", "milligramme", "miliɡʁam"),
    ("fr-FR", "millilitre", "mililitʁ"),
    ("fr-FR", "millefeuille", "miləfœj"),
    ("fr-FR", "fourmillions", "fuʁmijjɔ̃"),
    ("fr-FR", "tranquillité", "tʁɑ̃kilite"),
    ("fr-FR", "cheville", "ʃəvij"),
    ("fr-FR", "famille", "famij"),
    ("fr-FR", "condamner", "kɔ̃dane"),
    ("fr-FR", "baptiser", "batize"),
    ("fr-FR", "sculpture", "skyltyʁ"),
    ("fr-FR", "exempter", "ɛɡzɑ̃te"),
    ("fr-FR", "exemptiez", "ɛɡzɑ̃tje"),
    ("fr-FR", "exemption", "ɛɡzɑ̃psjɔ̃"),
    ("fr-FR", "septième", "sɛtjɛm"),
    ("fr-FR", "septembre", "sɛptɑ̃bʁ"),
    ("fr-FR", "aiguille", "ɛɡɥij"),
    ("fr-FR", "linguistique", "lɛ̃ɡɥistik"),
    ("fr-FR", "anguille", "ɑ̃ɡij"),
    ("fr-FR", "solennité", "sɔlanite"),
    ("fr-FR", "initiative", "inisjativ"),
    ("fr-BE", "village", "vilaʒ"),
    ("fr-FR-x-midi", "village", "vilaʒə"),
])
def test_a_french_stem_keeps_its_sound(code, word, reading):
    # The fragment alone: the lexicon already lists some of the words.
    assert G2P(code, pipeline=Pipeline(fragments=packaged_fragments(code))).transcribe_word(word) == reading


@pytest.mark.parametrize("sidecar", SIDECARS, ids=lambda p: p.name)
def test_each_sound_rule_and_first_part_has_a_source_or_says_that_it_has_none(sidecar):
    fragment = json.loads(sidecar.with_name(sidecar.name.replace(".meta", "")).read_text(encoding="utf-8"))
    rows = [*fragment.get("allophony", ()), *fragment.get("composition", {}).get("first", ())]
    assert [r for r in rows if not (r.get("source_id") or r.get("notes"))] == []

"""A Dutch preposition has no mark in a sentence, and a particle at the end of a sentence has one.

ANS §1.7.1.3: "functiewoorden krijgen normaal gesproken geen zinsaccent. Dit zijn bijvoorbeeld lidwoorden,
voorzetsels, en hulpwerkwoorden."
"""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@pytest.fixture(scope="module", params=["nl-NL", "nl-BE"])
def engine(request):
    code = request.param
    return G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))


@pytest.mark.parametrize("sentence,word", [
    ("Na de oorlog kwam hij.", 0), ("Hij loopt langs de rivier.", 2), ("De kerk staat naast het park.", 3),
    ("Rond de tafel zitten mensen.", 0), ("Sinds de oorlog woont hij hier.", 0),
])
def test_a_preposition_has_no_mark(engine, sentence, word):
    assert "ˈ" not in engine.transcribe(sentence).split()[word]


@pytest.mark.parametrize("sentence", ["Hij komt langs.", "Ik denk erover na.", "Ze kijken rond.", "De bal ging naast."])
def test_a_final_particle_has_the_mark(engine, sentence):
    assert engine.transcribe(sentence).split()[-1].startswith("ˈ")


# INT pronunciation data (ipa-dict nl.txt): naapen ˈnaː.aː.pə, naaper ˈnaː.aː.pər, naijver ˈnaː.ɛi.vər, naoogst ˈnaː.oːxst.
@pytest.mark.parametrize("word", ["na-apen", "na-aper", "na-ijver", "na-ijlen", "na-isoleren"])
def test_na_with_a_hyphen_has_the_mark_of_the_word(engine, word):
    assert engine.transcribe(f"Het {word} van de hond.").split()[1].startswith("ˈn")

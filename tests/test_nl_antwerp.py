"""The words that Antwerp takes from the Belgian Dutch lexicon have the sounds of Antwerp."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

CODE = "nl-BE-x-antwerp"


@pytest.fixture(scope="module")
def engine():
    return G2P(CODE, pipeline=Pipeline(lexicon=packaged_lexicon(CODE), fragments=packaged_fragments(CODE)))


# The spec of Antwerp has [ɾ] at the start of a syllable and [r] in the coda. The other sounds are those of the nl-BE rows.
@pytest.mark.parametrize("word, reading", [
    ("aantreft", "ˈaːntɾɛft"), ("routine", "ɾuˈtiːnə"), ("research", "ɾiˈsʏrtʃ"), ("team", "ˈtiːm"),
    ("energiegebruik", "eːnɛrˈɣiːɣəbɾœyk"), ("gevaren", "ɣəˈvaːɾən"), ("kernenergie", "ˈkɛrneːnɛrɣiː"),
    ("rancher", "ˈɾɛnʃər̥"),
    # [i] and [u] are long under the stress of the word, also where the rules stress another syllable
    ("financiert", "finɑnˈsiːr̥t"), ("chicago", "ʃiˈkaːɡoː"), ("groepeer", "ɣɾuˈpeːr̥"), ("machine", "mɑˈʃiːnə"),
])
def test_an_inherited_word_has_the_sounds_of_antwerp(engine, word, reading):
    assert engine.transcribe_word(word) == reading


# Hiligsmann & Rasier 2007, Uitspraakleer Nederlands voor Franstaligen: energie (B. [enɛrɣi.]). INT: energie eː.nɛr.ˈʒiː.
@pytest.mark.parametrize("code, word, reading", [
    ("nl-BE", "energiedrank", "eːnɛrˈɣidrɑŋk"), ("nl-BE", "energie", "eːnɛrˈɣi"), ("nl-BE", "origineel", "oːriʒiˈneːl"),
    (CODE, "energiedrank", "eːnɛrˈɣiːdɾɑŋk"),
    ("nl-NL", "energiedrank", "einɛɹˈʒidrɑŋk"), ("nl-NL-x-limburg", "energiedrank", "einɛrˈʒidrɑŋk"),
])
def test_energie_has_the_belgian_sound_in_belgium_only(code, word, reading):
    g2p = G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))
    assert g2p.transcribe_word(word) == reading

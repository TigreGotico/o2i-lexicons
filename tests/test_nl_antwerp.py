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

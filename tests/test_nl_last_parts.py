"""The last part of a Dutch compound keeps its own vowel, also in a word that no list holds."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


def engine(code):
    return G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))


# INT pronunciation data (ipa-dict nl.txt): rijles ˈrɛi.lɛs, zwemles ˈzʋɛm.lɛs, formule fɔr.ˈmyː.lə,
# jodenkerk ˈjoː.də.kɛrk, mensenkenner ˈmɛn.sə.kɛ.nər, controle kɔn.ˈtrɒː.lə, controleren kɔn.troː.ˈleː.rə.
@pytest.mark.parametrize("word, reading", [
    ("gitaarles", "χiˈtaːɹlɛs"),
    ("kookles", "ˈkouklɛs"),
    ("tennisles", "ˈtɛnɪslɛs"),
    ("autorijles", "ˈɑutoᵊrɛilɛs"),
    ("wiskundebijles", "ˈʋɪskʏndəbɛilɛs"),
    ("gymles", "ˈχɪmlɛs"),
    ("trawler", "ˈtrɒːləɹ"),
    ("formules", "fɔɹˈmyləs"),
    ("vrouwenkerk", "ˈvrɑuəkɛɹk"),
    ("oudenkerk", "ˈɑudəkɛɹk"),
    ("fietsenkelder", "ˈfitsəkɛldəɹ"),
    ("havenkerk", "ˈɦaːvəŋkɛɹk"),
    ("venkelknol", "ˈvɛŋkəlknɔl"),
    ("enkelketting", "ˈɛŋkəlkɛtɪŋ"),
    ("denkerkring", "ˈdɛŋkəɹkrɪŋ"),
    ("wijnschenkerkring", "ˈʋɛinsχɛŋkəɹkrɪŋ"),
    ("bessenkelk", "ˈbɛsəkɛlk"),
    ("controleronde", "kɔnˈtrɒːlərɔndə"),
    ("gymlessen", "ˈχɪmlɛsən"),
    ("schenker", "ˈsχɛŋkəɹ"),
    ("controles", "kɔnˈtrɒːləs"),
    ("controlepunt", "kɔnˈtrɒːləpʏnt"),
    ("grenscontroles", "ˈχrɛnskɔntrɒːləs"),
    ("controleren", "kɔntrouˈleᵊrən"),
])
def test_reading(word, reading):
    assert engine("nl-NL").transcribe_word(word) == reading


@pytest.mark.parametrize("word, reading", [
    ("vrouwenkerk", "ˈvrɑuəŋkɛr̥k"),
    ("controles", "kɔnˈtroːləs"),
])
def test_belgian_dutch(word, reading):
    assert engine("nl-BE").transcribe_word(word) == reading

"""A Dutch compound without its obligatory hyphen reads as the form with the hyphen (orthography2ipa#3525)."""
import functools

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@functools.cache
def engine(code):
    return G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))


# INT prints ˈkɔ.fiː.yːr, prə.ˈsiː.ziː.yːr.ʋɛrk and ˈraː.diː.joː.œyt.sɛn.dɪŋ: each part keeps its own vowel.
@pytest.mark.parametrize("word, ipa", [
    ("studieuur", "ˈstydiyːɹ"), ("koffieuurtje", "ˈkɔfiyːɹtjə"), ("precisieuurwerk", "prəˈsiziyːɹʋɛɹk"),
    ("energieuitval", "einɛɹˈʒiœytfɑl"), ("politieuniform", "pouˈlitsiynifɔɹm"), ("radiouitzendingen", "ˈraːdiouœytsɛndɪŋən"),
    ("videouitgang", "ˈvideiouœytχɑŋ"), ("autouitlaat", "ˈɑutouœytlaːt"), ("diplomauitreiking", "ˈdiploumaːœytrɛikɪŋ"),
    ("zonneuitbarsting", "ˈzɔnəœydbɑɹstɪŋ"), ("controleunit", "kɔnˈtrɒːləynɪt"), ("autoonderdelen", "ˈɑutouɔndəɹdeilən"),
])
def test_each_part_of_the_compound_keeps_its_vowel(word, ipa):
    assert engine("nl-NL").transcribe(word) == ipa


def test_the_belgian_reading_has_the_same_boundary():
    assert engine("nl-BE").transcribe("energieuitval") == "eːnɛrˈɣiœytfɑl"


@pytest.mark.parametrize("word, part", [
    ("opnieuw", "ˈniu"), ("superieure", "iˈøᵊr"), ("milieuinspecteur", "milˈjøːɪ"), ("louitje", "ˈlɑuɪ"),
    ("geuit", "χəˈœyt"), ("leuning", "ˈløynɪŋ"),
])
def test_another_word_with_these_letters_is_unchanged(word, part):
    assert part in engine("nl-NL").transcribe(word)

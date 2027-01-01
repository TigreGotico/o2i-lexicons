"""A Dutch compound without its obligatory hyphen reads as the form with the hyphen (orthography2ipa#3525)."""
import functools
import json
import re

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

import o2i_lexicons

CODES = ("nl-NL", "nl-BE", "nl-BE-x-antwerp", "nl-NL-x-groninge", "nl-NL-x-limburg", "nl-NL-x-polder")


@functools.cache
def engine(code):
    return G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))


# INT prints ˈkɔ.fiː.yːr, prə.ˈsiː.ziː.yːr.ʋɛrk and ˈraː.diː.joː.œyt.sɛn.dɪŋ: each part keeps its own vowel.
@pytest.mark.parametrize("word, ipa", [
    ("studieuur", "ˈstydiyːɹ"), ("koffieuurtje", "ˈkɔfiyːɹtjə"), ("precisieuurwerk", "prəˈsiziyːɹʋɛɹk"),
    ("energieuitval", "einɛɹˈʒiœytfɑl"), ("politieuniform", "pouˈlitsiynifɔɹm"), ("radiouitzendingen", "ˈraːdiouœytsɛndɪŋən"),
    ("videouitgang", "ˈvideiouœytχɑŋ"), ("autouitlaat", "ˈɑutouœytlaːt"), ("diplomauitreiking", "ˈdiploumaːœytrɛikɪŋ"),
    ("zonneuitbarsting", "ˈzɔnəœydbɑɹstɪŋ"), ("controleunit", "kɔnˈtrɒːləynɪt"), ("autoonderdelen", "ˈɑutouɔndəɹdeilən"),
    ("autoongeluk", "ˈɑutouɔŋχəlʏk"), ("autoongelukken", "ˈɑutouɔŋχəlʏkən"), ("politieuitkeringen", "pouˈlitsiœytkeᵊrɪŋən"),
])
def test_each_part_of_the_compound_keeps_its_vowel(word, ipa):
    assert engine("nl-NL").transcribe(word) == ipa


def test_the_belgian_reading_has_the_same_boundary():
    assert engine("nl-BE").transcribe("energieuitval") == "eːnɛrˈɣiœytfɑl"


@pytest.mark.parametrize("word, part", [
    ("opnieuw", "ˈniu"), ("superieure", "iˈjøᵊr"), ("milieuinspecteur", "milˈjøːɪ"), ("louitje", "ˈlɑuɪ"),
    ("geuit", "χəˈœyt"), ("leuning", "ˈløynɪŋ"),
])
def test_another_word_with_these_letters_is_unchanged(word, part):
    assert part in engine("nl-NL").transcribe(word)


@pytest.mark.parametrize("code", CODES)
def test_a_row_without_the_hyphen_keeps_its_reading(code):
    fragment = json.loads(o2i_lexicons.fragment_path(code).read_text(encoding="utf-8"))
    joined = re.compile("|".join(row["pattern"] for row in fragment["respell"]["rewrite"]))
    rows = dict(line.split("\t")[:2] for line in o2i_lexicons.tsv_path(code).read_text(encoding="utf-8").splitlines())
    words = {word: ipa for word, ipa in rows.items() if joined.search(word)}
    assert {word: engine(code).transcribe(word) for word in words} == words

"""Forms and compounds of a loanword have the sounds of the loanword."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@pytest.fixture(scope="module")
def engines():
    return {code: G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))
            for code in ("nl-NL", "nl-BE", "nl-BE-x-antwerp", "nl-NL-x-limburg")}


# INT: enquete ɑŋ.ˈkɛː.tə, enqueteur ɑŋ.kɛː.ˈtøːr, enqueteren ɑŋ.kɛː.ˈteː.rə, enquetrice ɑŋ.kɛː.ˈtriː.sə,
# geenqueteerde xə.ɑŋ.kɛː.ˈteːr.də.
@pytest.mark.parametrize("code", ["nl-NL", "nl-BE", "nl-BE-x-antwerp", "nl-NL-x-limburg"])
@pytest.mark.parametrize("word, start", [
    ("enquetes", "ɑŋˈkɛːtə"), ("enquêtes", "ɑŋˈkɛːtə"), ("enquêteurs", "ɑŋkɛːˈtø"), ("enqueteurs", "ɑŋkɛːˈtø"),
    ("enquêteformulier", "ɑŋˈkɛːtəf"), ("enquêtecommissie", "ɑŋˈkɛːtək"), ("enquêteren", "ɑŋkɛːˈte"),
    ("enquêteerde", "ɑŋkɛːˈte"), ("enqueteert", "ɑŋkɛːˈte"), ("enquêtrices", "ɑŋkɛːˈt"), ("enquêtevragen", "ɑŋˈkɛːtəv"),
    ("enquêtecommissies", "ɑŋˈkɛːtək"), ("enquêtelijst", "ɑŋˈkɛːtəl"),
])
def test_enquete_has_french_sounds_in_each_form(engines, code, word, start):
    assert engines[code].transcribe(word).startswith(start)


@pytest.mark.parametrize("word", ["geënquêteerd", "geënquêteerde", "geënqueteerden", "straatenquête"])
def test_enquete_has_french_sounds_after_another_part(engines, word):
    assert "ɑŋkɛːt" in engines["nl-NL"].transcribe(word).replace("ˈ", "")
    assert "ɑŋkɛːt" in engines["nl-BE"].transcribe(word).replace("ˈ", "")


# Onze Taal, Paprika (uitspraak): the long first vowel is the usual one in the Netherlands.
def test_the_plural_of_paprika_has_the_vowels_of_the_singular(engines):
    engine = engines["nl-NL"]
    assert engine.transcribe("paprika's") == engine.transcribe("paprika") + "s" == "ˈpaːprikaːs"


# nl.wiktionary: nerd nʏrt. INT: game ˈɡeːm.
@pytest.mark.parametrize("word, reading", [
    ("nerd", "ˈnʏɹt"), ("computernerd", "kɔmˈpjutəɹnʏɹt"), ("games", "ˈɡeims"), ("computergame", "kɔmˈpjutəɹɡeim"), ("cybergame", "ˈsɑjbəɹɡeim"), ("politiekredenaar", "pouliˈtikreidənaːɹ"),
])
def test_a_compound_has_the_sounds_of_its_parts(engines, word, reading):
    assert engines["nl-NL"].transcribe(word) == reading

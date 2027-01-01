"""Forms and compounds of a loanword have the sounds of the loanword."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@pytest.fixture(scope="module")
def engines():
    return {code: G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))
            for code in ("nl-NL", "nl-BE", "nl-BE-x-antwerp", "nl-NL-x-limburg")}


# INT: enquete ɑŋ.ˈkɛː.tə, enqueteur ɑŋ.kɛː.ˈtøːr, enqueteren ɑŋ.kɛː.ˈteː.rə, enquetrice ɑŋ.kɛː.ˈtriː.sə.
@pytest.mark.parametrize("code", ["nl-NL", "nl-BE", "nl-BE-x-antwerp", "nl-NL-x-limburg"])
@pytest.mark.parametrize("word, start", [
    ("enquetes", "ɑŋˈkɛːtə"), ("enquêtes", "ɑŋˈkɛːtə"), ("enquêteurs", "ɑŋkɛːˈtø"), ("enqueteurs", "ɑŋkɛːˈtø"),
    ("enquêteformulier", "ɑŋˈkɛːtəf"), ("enquêtecommissie", "ɑŋˈkɛːtək"), ("enquêteren", "ɑŋkɛːˈte"),
])
def test_enquete_has_french_sounds_in_each_form(engines, code, word, start):
    assert engines[code].transcribe(word).startswith(start)


# Onze Taal, Paprika (uitspraak): the long first vowel is the usual one in the Netherlands.
def test_the_plural_of_paprika_has_the_vowels_of_the_singular(engines):
    engine = engines["nl-NL"]
    assert engine.transcribe("paprika's") == engine.transcribe("paprika") + "s" == "ˈpaːprikaːs"


@pytest.mark.parametrize("word, reading", [
    ("computernerd", "kɔmˈpjutəɹnɛɹt"), ("cybergame", "ˈsɑjbəɹɡeim"), ("politiekredenaar", "pouliˈtikreidənaːɹ"),
])
def test_a_compound_has_the_sounds_of_its_parts(engines, word, reading):
    assert engines["nl-NL"].transcribe(word) == reading

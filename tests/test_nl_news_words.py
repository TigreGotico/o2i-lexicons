"""Dutch words of news texts: the loans cyber, hack and security, and the participles of vergelijken and vergezellen,
and the names of the letters T and R."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@pytest.fixture(scope="module")
def engine():
    return G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL"), fragments=packaged_fragments("nl-NL")))


# nl.wiktionary: cyber ˈsɑjbər, cybercriminaliteit, cyberpesten ˈsɑjbərpɛstən, cyberspace ˈsɑjbərspes, security siˈkjurəˌti.
# en.wiktionary, Dutch section: hacken /ˈɦɛ.kə(n)/. INT pronunciation data (ipa-dict nl.txt): cybernetica siː.bər.ˈneː.tiː.kaː,
# vergelijken vər.ɣə.ˈlɛi.kə, vergezellen vər.ɣə.ˈzɛ.lə, t ˈteː, r ˈɛr.
@pytest.mark.parametrize("word, reading", [
    ("cyber", "ˈsɑjbəɹ"), ("cybercriminaliteit", "ˈsɑjbəɹkriminaːlitɛit"), ("cyberaanvallen", "ˈsɑjbəraːnvɑlən"),
    ("cyberpesten", "ˈsɑjbəɹpɛstən"), ("cyberspace", "ˈsɑjbəɹspeis"), ("cybersecurity", "ˈsɑjbəɹsikjurəti"),
    ("cybernetica", "sibəɹˈneitikaː"), ("cybernetisch", "sibəɹˈneitis"), ("security", "siˈkjurəti"),
    ("hacken", "ˈɦɛkən"), ("hackers", "ˈɦɛkəɹs"), ("gehackt", "χəˈɦɛkt"), ("hackpogingen", "ˈɦɛkpouχɪŋən"),
    ("schacht", "ˈsχɑχt"), ("vergeleken", "vəɹχəˈleikən"), ("vergeleek", "vəɹχəˈleik"), ("vergezeld", "vəɹχəˈzɛlt"),
    ("tee", "ˈtei"), ("err", "ˈɛɹ"),
])
def test_the_word_reads_as_the_source_gives_it(engine, word, reading):
    assert engine.transcribe_word(word) == reading

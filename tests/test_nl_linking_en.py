"""The simple stems in ⟨-en⟩ that keep the [n] which the rules of nl-NL drop inside a word."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@pytest.fixture(scope="module")
def engine():
    return G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL"), fragments=packaged_fragments("nl-NL")))


# INT pronunciation data (ipa-dict nl.txt): samenwerking ˈsaː.mən.ʋɛr.kɪŋ, onevenredig ɔn.eː.vən.ˈreː.dəx, tegenover teː.ɣə.ˈoː.vər.
@pytest.mark.parametrize("word, reading", [
    ("samenwerking", "ˈsaːmənʋɛɹkɪŋ"),
    ("samenleving", "ˈsaːmənleivɪŋ"),
    ("samengaan", "ˈsaːməŋχaːn"),
    ("onevenredig", "ɔneivənˈreidəχ"),
    ("wapenhandelaars", "ˈʋaːpənɦɑndəlaːɹs"),
    ("regenjas", "ˈreiχənjɑs"),
    ("havenkosten", "ˈɦaːvəŋkɔstən"),
    ("achtendertig", "ˈɑχtəndɛɹtəχ"),
    ("vijfentwintig", "ˈvɛifɛntʋɪntəχ"),
    ("tegenover", "teiχəˈouvəɹ"),
    ("goedenavond", "χudəˈaːvɔnt"),
    ("tussendoor", "tʏsəˈdoᵊɹ"),
    ("boekenkennis", "ˈbukəkɛnɪs"),
    ("binnenkort", "bɪnəˈkɔɹt"),
    ("binnenkant", "ˈbɪnəkɑnt"),
    ("bovendien", "bouvəˈdin"),
    ("morgenochtend", "mɔɹχəˈɔχtənt"),
    ("tegenaanvallen", "ˈteiχəaːnvɑlən"),  # INT: tegenaanval ˈteː.ɣə.aːn.vɑl
    ("goedenacht", "χudəˈnɑχt"),
    ("ziekenwagen", "ˈzikəʋaːχən"),
    ("regengebied", "ˈreiχəŋχəbit"),
    ("vijfenveertig", "ˈvɛifənveᵊɹtəχ"),
    ("ovendeur", "ˈouvəndøᵊɹ"),
    ("bovendeur", "ˈbouvədøᵊɹ"),
    ("sigarenknipper", "siˈχaːrəknɪpəɹ"),
    ("dankzij", "ˈdɑŋksɛi"),
    ("honkbal", "ˈɦɔŋɡbɑl"),
    ("dodenherdenking", "ˈdoudəɦɛɹdɛŋkɪŋ"),
    ("hedendaags", "ˈɦeidəndaːχs"),
])
def test_reading(engine, word, reading):
    assert engine.transcribe_word(word) == reading

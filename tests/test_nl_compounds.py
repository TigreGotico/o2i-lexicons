"""A Dutch compound that no lexicon lists has the reading of its parts.

INT has the parts: team ˈtiːm, mensen ˈmɛn.sə, schepen ˈsxeː.pə, stenen ˈsteː.nə, systemen siːs.ˈteː.mə, personeel pɛr.soː.ˈneːl,
schotel ˈsxoː.təl. The Netherlands drop the [n] of ⟨-en⟩ at the seam, Belgium keeps it (ANS §1.5.2.7)."""
import functools

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@functools.lru_cache
def engine(code):
    return G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))


@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "reddingsteam", "ˈrɛdɪŋstim"),
    ("nl-NL", "politiemensen", "pouˈlitsimɛnsən"),
    ("nl-NL", "ruimteschepen", "ˈrœymtəsχeipən"),
    ("nl-NL", "edelstenen", "ˈeidəlsteinən"),
    ("nl-NL", "wapensystemen", "ˈʋaːpənsisteimən"),
    ("nl-NL", "beveiligingspersoneel", "bəˈvɛiləχɪŋspɛɹsouneil"),
    ("nl-NL", "mannenteam", "ˈmɑnətim"),
    ("nl-NL", "keukenblok", "ˈkøykənblɔk"),
    ("nl-NL", "schoolbuschauffeur", "ˈsχoulbʏʃouføᵊɹ"),
    ("nl-BE", "mannenteam", "ˈmɑnəntim"),
    ("nl-BE", "ruimteschepen", "ˈrœymtəsxeːpən"),
    ("nl-BE", "chauffeurspet", "ʃoːˈføːrspɛt"),
    # no compound of the listed part at their end: soldaten is not sol + daten, begrepen is not beg + repen, aardappelschotels is not aardappelsc + hotels
    ("nl-NL", "soldaten", "sɔlˈdaːtən"),
    ("nl-BE", "belanghebbende", "bəlɑŋˈɦɛbəndə"),
    ("nl-NL", "begrepen", "bəˈχreipən"),
    ("nl-NL", "gegrepen", "χəˈχreipən"),
    ("nl-NL", "aardappelschotels", "ˈaːɹdɑpəlsχoutəls"),
])
def test_a_compound_has_the_reading_of_its_parts(code, word, reading):
    assert engine(code).transcribe_word(word) == reading

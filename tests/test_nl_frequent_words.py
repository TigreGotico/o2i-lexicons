"""Frequent words that INT does not list have the reading of a Wiktionary."""

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


# en.wiktionary, Dutch entries: product proːˈdʏkt, level ˈlɛ.vəl, tsunami tsuˈnaːmi, narcotica nɑrˈkoː.ti.kaː, teweeg təˈʋeːx,
# laptop ˈlɛp.tɔp, museumkaart myˈzeː.ʏmˌkaːrt, witwassen ˈʋɪtˌʋɑ.sə(n)
# nl.wiktionary: insecten ɪnˈsɛktə(n), musea myˈzeja, rouge ˈruːʒə, afgestemd ˈɑfxəstɛmt, relax riˈlɛks, jacuzzi dʒa'kuzi,
# chopper ˈtʃɔpər, honderdvier ˌhɔndərtˈfir, postmodern ˌpɔstmoˈdɛrᵊn, drugsmarkt ˈdrʏksmɑrᵊkt
# nl.wiktionary: Noord-Brabant noːrd.ˈbra.bɑnt; INT: smog ˈsmɔk, verenigbaar və.ˈreː.nəɣ.baːr
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "product", "prouˈdʏkt"),
    ("nl-NL", "level", "ˈlɛvəl"),
    ("nl-NL", "tsunami", "tsuˈnaːmi"),
    ("nl-NL", "narcotica", "nɑɹˈkoutikaː"),
    ("nl-NL", "teweeg", "təˈʋeiχ"),
    ("nl-NL", "laptop", "ˈlɛptɔp"),
    ("nl-NL", "museumkaart", "myˈzeiʏmkaːɹt"),
    ("nl-NL", "witwassen", "ˈʋɪtʋɑsən"),
    ("nl-NL", "insecten", "ɪnˈsɛktən"),
    ("nl-NL", "musea", "myˈzeiaː"),
    ("nl-NL", "rouge", "ˈruʒə"),
    ("nl-NL", "afgestemd", "ˈɑfχəstɛmt"),
    ("nl-NL", "relax", "riˈlɛks"),
    ("nl-NL", "jacuzzi", "dʒaːˈkuzi"),
    ("nl-NL", "chopper", "ˈtʃɔpəɹ"),
    ("nl-NL", "honderdvier", "ɦɔndəɹtˈfiːɹ"),
    ("nl-NL", "postmodern", "pɔstmouˈdɛɹn"),
    ("nl-NL", "drugsmarkt", "ˈdrʏksmɑɹkt"),
    ("nl-NL", "noord-brabant", "noᵊɹdˈbraːbɑnt"),
    ("nl-NL", "smog", "ˈsmɔk"),
    ("nl-NL", "verenigbaar", "vəˈreinəχbaːɹ"),
    ("nl-BE", "product", "proːˈdʏkt"),
    ("nl-BE", "teweeg", "təˈweːx"),
    ("nl-BE", "afgestemd", "ˈɑfxəstɛmt"),
    ("nl-BE", "laptop", "ˈlɛptɔp"),
])
def test_a_frequent_word_has_the_reading_of_its_source(code, word, reading):
    assert G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code))).transcribe_word(word) == reading


# INT: elixir eːˈlɪksər, talentscout ˈtɛləntskɑut, realiseren reːjaːliːˈzeːrə, tolerantie toːləˈrɑnsiː, gewricht xəˈʋrɪxt,
# madame maːˈdɑm, ballpoint ˈbɑlpɔjnt, yoghurt ˈjɔɣərt, account ɑˈkɑunt
@pytest.mark.parametrize("word, reading", [
    ("elixirs", "eiˈlɪksəɹs"), ("talentscouts", "ˈtɛləntskɑuts"), ("gerealiseerd", "χəreiaːliˈzeᵊɹt"),
    ("nultolerantie", "ˈnʏltoulərɑnsi"), ("polsgewricht", "ˈpɔlsχəʋrɪχt"), ("madames", "maːˈdɑms"),
    ("ballpoints", "ˈbɑlpɔints"), ("yoghurtje", "ˈjɔχəɹtjə"), ("accountmanager", "ɑˈkɑuntmɛnədʒəɹ"),
])
def test_int_decides_for_a_form_of_its_headword(word, reading):
    nl = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL"), fragments=packaged_fragments("nl-NL")))
    assert nl.transcribe_word(word) == reading


@pytest.mark.parametrize("base, form, ending", [
    ("tsunami", "tsunamis", "s"), ("nacho", "nachos", "s"), ("resort", "resorts", "s"), ("transgender", "transgenders", "s"),
    ("relatiebreuk", "relatiebreuken", "ən"), ("insect", "insectje", "jə"), ("synaps", "synapsen", "ən"),
    ("toekomstgericht", "toekomstgerichte", "ə"), ("relax", "relaxt", "t"), ("hiv-positief", "hiv-positieve", None),
])
def test_a_form_has_the_reading_of_its_base(base, form, ending):
    nl = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL"), fragments=packaged_fragments("nl-NL")))
    expected = nl.transcribe_word(base) + ending if ending else nl.transcribe_word(base)[:-1] + "və"
    assert nl.transcribe_word(form) == expected


# INT lists the form itself: g-strings dʒiːˈstrɪŋs, geinverteerde xəɪnvərˈteːrdə, succes syːkˈsɛs, mangoeste mɑŋˈɡuːstə
@pytest.mark.parametrize("word, reading", [
    ("g-strings", "dʒiˈstrɪŋs"), ("geinverteerde", "χəɪnvəɹˈteᵊɹdə"), ("succesrijk", "sykˈsɛsrɛik"), ("mangoesten", "mɑŋˈɡustən"),
])
def test_a_listed_form_wins_over_its_base(word, reading):
    assert packaged_lexicon("nl-NL")[word] == reading

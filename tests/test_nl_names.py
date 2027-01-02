"""Names and loanwords that INT does not list have the stress of Wiktionary, and the words of a name follow it."""

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


# nl.wiktionary: Berlijn bɛrˈlɛin, Japan jaˈpɑn, Marokko maˈrɔko, Egypte eˈɣɪptə, Oekraïne ˌukraˈinə, Maastricht masˈtrɪxt,
# Zuid-Afrika zœytˈafrika, Suriname ˌsyriˈnamə; en.wiktionary, Dutch entries: Maria maːˈri.aː, Wilhelmina ˌʋɪl.ɦɛlˈmi.naː;
# nl.wiktionary: lasagne laˈzɑɲə, momentum moˈmɛntʏm; en.wiktionary, Dutch entry: machien mɑˈʃin
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "berlijn", "bɛɹˈlɛin"),
    ("nl-NL", "berlijnse", "bɛɹˈlɛinsə"),
    ("nl-NL", "japan", "jaːˈpɑn"),
    ("nl-NL", "marokko", "maːˈrɔkou"),
    ("nl-NL", "egypte", "eiˈχɪptə"),
    ("nl-NL", "oekraïense", "ukraːˈinsə"),
    ("nl-NL", "maastricht", "maːsˈtrɪχt"),
    ("nl-NL", "zuid-afrika", "zœytˈaːfrikaː"),
    ("nl-NL", "maria's", "maːˈriaːs"),
    ("nl-NL", "wilhelmina", "ʋɪlɦɛlˈminaː"),
    ("nl-NL", "ruinen", "ryˈinən"),
    ("nl-NL", "lasagne", "laːˈzɑnjə"),
    ("nl-NL", "momentum", "mouˈmɛntʏm"),
    ("nl-BE", "machien", "mɑˈʃin"),
    ("nl-BE", "oostende", "oːstˈɛndə"),
    ("nl-BE", "suriname", "syːriˈnaːmə"),
    ("nl-NL-x-limburg", "maastricht", "maːsˈtrɪxt"),
])
def test_a_word_has_the_stress_of_its_source(code, word, reading):
    assert G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code))).transcribe_word(word) == reading


# INT: massage mɑ.ˈsaː.ʒə, massagetherapie mɑ.ˈsaː.ʒə.teː.raː.piː, massagetal ˈmɑ.saː.ɣə.tɑl, stagegeld, spionagedienst, sandwich ˈsɛnd.ʋɪtʃ, choqueren ʃɔ.ˈkeː.rə
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "massagesalon", "mɑˈsaːʒəsaːlɔn"),
    ("nl-NL", "rugmassage", "ˈrʏχmɑsaːʒə"),
    ("nl-NL", "stageplek", "ˈstaːʒəplɛk"),
    ("nl-NL", "spionagecamera", "spiouˈnaːʒəkaːməraː"),
    ("nl-NL", "etalagemodel", "eitaːˈlaːʒəmoudɛl"),
    ("nl-NL", "gestage", "χəˈstaːχə"),
    ("nl-NL", "montagestage", "mɔnˈtaːʒəstaːʒə"),
    ("nl-NL", "massagetal", "ˈmɑsaːχətɑl"),
    ("nl-NL", "massagedrag", "ˈmɑsaːχədrɑχ"),
    ("nl-NL", "massagetallen", "ˈmɑsaːχətɑlən"),
    ("nl-BE", "massagetallen", "ˈmɑsaːɣətɑlən"),
    ("nl-NL", "massagebed", "mɑˈsaːʒəbɛt"),
    ("nl-NL", "massagebeurten", "mɑˈsaːʒəbøᵊɹtən"),
    ("nl-NL", "voetmassagebeurten", "ˈvutmɑsaːʒəbøᵊɹtən"),
    ("nl-NL", "massa-gebeurtenis", "ˈmɑsaːχəbøᵊɹtənɪs"),
    ("nl-NL", "massa-getrouwd", "ˈmɑsaːχətrɑut"),
    ("nl-NL", "etalageraam", "eitaːˈlaːʒəraːm"),
    ("nl-BE", "massageheugen", "ˈmɑsaːɣəɦøːɣən"),
    ("nl-NL", "massageproduceerd", "ˈmɑsaːχəproudyseᵊɹt"),
    ("nl-NL", "rugmassages", "ˈrʏχmɑsaːʒəs"),
    ("nl-NL", "cornet", "ˈkɔɹnɛt"),
    ("nl-NL", "herkapitaliseren", "ˈɦɛɹkaːpitaːlizeᵊrən"),
    ("nl-NL", "sandwiches", "ˈsɛndʋɪtʃəs"),
    ("nl-NL", "kaassandwich", "ˈkaːsɛndʋɪtʃ"),
    ("nl-BE", "kaassandwich", "ˈkaːsɑndwɪtʃ"),
    ("nl-BE", "sandwich", "ˈsɑndwɪtʃ"),
    ("nl-BE", "sandwiches", "ˈsɑndwɪtʃəs"),
    ("nl-NL", "gechoqueerd", "χəʃɔˈkeᵊɹt"),
    ("nl-NL", "onderzoeksresultaten", "ˈɔndəɹzuksreizʏltaːtən"),
])
def test_a_loan_keeps_its_sounds_in_a_compound_and_a_form(code, word, reading):
    assert G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code))).transcribe_word(word) == reading

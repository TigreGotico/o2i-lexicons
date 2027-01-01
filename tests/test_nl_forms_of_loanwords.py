"""A form of a loanword keeps the sounds of the loanword."""

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

# INT pronunciation data: detail deː.ˈtɑj, team tim, weekend ˈʋi.kɛnt, interview ˈɪn.tər.vju, cake ˈkeːk, resteren rɛs.ˈteː.rə,
# toilet tʋɑ.ˈlɛt, militair miː.liː.ˈtɛːr, fondue fɔn.ˈdy, resultaat reː.zʉl.ˈtaːt, caissière kɛ.ˈʃɛː.rə.
FORMS = [
    ("nl-NL", "details", "deiˈtɑjs"), ("nl-NL", "teams", "ˈtims"), ("nl-NL", "weekends", "ˈʋikɛnts"), ("nl-NL", "interviews", "ˈɪntəɹvjus"),
    ("nl-NL", "cakeje", "ˈkeikjə"), ("nl-NL", "resterende", "rɛsˈteᵊrəndə"), ("nl-NL", "toiletten", "tʋɑˈlɛtən"), ("nl-NL", "militairen", "miliˈtɛːrən"),
    ("nl-NL", "gemengd", "χəˈmɛŋt"), ("nl-NL", "sensoren", "sɛnˈsoᵊrən"),
    ("nl-NL", "resultaten", "reizʏlˈtaːtən"),
    # INT: tekort tə.ˈkɔrt, persoon pər.ˈsoːn, politieagent poː.ˈliː.tsiː.aː.ɣɛnt, station stɑ.ˈtʃɔn, regering rə.ˈɣeː.rɪŋ, machinegeweer.
    ("nl-NL", "tekorten", "təˈkɔɹtən"), ("nl-NL", "personen", "pəɹˈsounən"), ("nl-NL", "politieagenten", "pouˈlitsiaːχɛntən"),
    ("nl-NL", "stations", "stɑˈtʃɔns"), ("nl-NL", "regerings", "rəˈχeᵊrɪŋs"), ("nl-NL", "machinegeweren", "mɑˈʃinəχəʋeᵊrən"),
    ("nl-NL", "rooms-katholieke", "roumskɑtouˈlikə"), ("nl-BE", "mousserende", "muˈseːrəndə"), ("nl-BE", "pulserend", "pʏlˈzeːrənt"),
    ("nl-BE", "gags", "ˈɡɛks"), ("nl-BE", "jackets", "ˈdʒɛkɪts"), ("nl-BE", "ambtenaartje", "ˈɑmtənaːr̥tjə"),
    # Belgian Dutch has [øː] for Greek ⟨eu⟩ (nl.wiktionary, euforie and fysiotherapeut: Belgium).
    ("nl-BE", "therapeuten", "teːraːˈpøːtən"), ("nl-BE", "farmaceut", "fɑrmaːˈsøːt"), ("nl-BE", "ergotherapeut", "ɛrɣoːteːraːˈpøːt"),
    # INT: bevelen bə.ˈveː.lə, chequeboek ˈʃɛɡ.buːk, christen ˈkrɪs.tə.
    ("nl-NL", "dwangbevelen", "ˈdʋɑŋbəveilən"), ("nl-NL", "chequeboekjes", "ˈʃɛɡbukjəs"), ("nl-NL", "christenen", "ˈkrɪstənən"),
    ("nl-BE", "machinegeweren", "mɑˈʃinəɣəweːrən"), ("nl-BE", "fantaseert", "fɑntaːˈzeːr̥t"),
    ("nl-BE", "details", "deːˈtɑjs"), ("nl-BE", "teams", "ˈtims"), ("nl-BE", "resterende", "rɛsˈteːrəndə"), ("nl-BE", "fondue", "fɔnˈdy"),
    ("nl-BE", "caissière", "kɛˈʃɛːrə"), ("nl-BE", "smartphones", "ˈsmɑr̥tfoːns"),
]
# Words that end in the letter s and are no plural, and the native words near the forms above. ⟨plannen⟩ is the plural of ⟨plan⟩
# before it is the verb (INT trouwplannen ˈtrɑuʋ.plɑ.nə); ⟨gaatje⟩ has the vowel of its compounds (INT knipgaatje ˈknɪp.xaːt.jə).
OTHERS = [("nl-NL", "parijs", "paːˈrɛis"), ("nl-NL", "plannen", "ˈplɑnən"), ("nl-NL", "gaatje", "ˈχaːtjə"), ("nl-NL", "luisterende", "ˈlœystərəndə"), ("nl-NL", "senatoren", "seinaːˈtoᵊrən"), ("nl-BE", "openbaar", "oːpənˈbaːr̥")]


@pytest.fixture(scope="module")
def engines():
    return {c: G2P(c, pipeline=Pipeline(lexicon=packaged_lexicon(c), fragments=packaged_fragments(c))) for c in ("nl-NL", "nl-BE")}


@pytest.mark.parametrize("code, word, reading", FORMS + OTHERS)
def test_form_keeps_the_sounds_of_its_word(engines, code, word, reading):
    assert engines[code].transcribe(word) == reading

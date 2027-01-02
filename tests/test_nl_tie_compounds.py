"""A Dutch noun in -tie keeps the value of its ending as the first part of a compound."""
import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon


@pytest.fixture(scope="module")
def engines():
    return {code: G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))
            for code in ("nl-NL", "nl-BE", "nl-BE-x-antwerp", "nl-NL-x-limburg")}


# INT prints politie poː.ˈliː.tsiː, actie ˈɑk.siː, vakantie vaː.ˈkɑn.siː, sectie ˈsɛk.siː and relatie reː.ˈlaː.tsiː.
@pytest.mark.parametrize("word, part", [
    ("politiemensen", "pouˈlitsim"), ("politieschool", "pouˈlitsisχ"), ("politie-uniform", "pouˈlitsiyn"),
    ("politieverordening", "pouˈlitsiv"), ("politieel", "pouliˈtʃeil"), ("actieheld", "ˈɑksiɦ"),
    ("productielijn", "prouˈdʏksil"), ("productieleider", "prouˈdʏksil"), ("sectieleider", "ˈsɛksil"),
    ("vakantie-uitje", "vaːˈkɑnsiœy"), ("vakantiekaart", "vaːˈkɑnsik"), ("redactiekamer", "ˈdɑksik"),
    ("isolatieveld", "ˈlaːtsiv"), ("encryptiesleutel", "ˈkripsisl"), ("relatiebreuk", "rəˈlaːtsib"),
    ("publicatiedatum", "pybliˈkaːtsid"), ("oriëntatiepunt", "ˈtaːtsip"), ("efficiëntiecontroleur", "ɛfiˈʃɛnsik"),
    ("specialisatiekeuze", "speiʃaːliˈzaːtsik"), ("productiefabriek", "prouˈdʏksif"), ("productieversie", "prouˈdʏksiv"),
    ("differentiatieproces", "dɪfərɛnˈʃaːtsip"), ("actiepotentieel", "ɑksip"),
    ("relatiepotentieel", "reiˈlaːtsip"), ("politievereniging", "pouˈlitsiv"), ("vakantievilla", "vaːˈkɑnsiv"),
    ("intelligentietest", "ˈχɛnsit"), ("chelatietherapie", "ˈlaːtsit"), ("portiecontrole", "ˈpɔɹsik"), ("kinderportie", "pɔɹsi"), ("politiekrediet", "ˈlitsikr"),
    ("suctietoilet", "ˈsʏksit"), ("transfectiecellen", "ˈfɛksis"), ("initiatiefeest", "ˈtʃaːtsif"), ("politiekritiek", "ˈlitsikr"),
    ("projectielicht", "ˈjɛksil"), ("proporties", "ˈpɔɹsis"),
    ("adoptieformulier", "sifɔɹm"), ("actiefiguren", "ˈɑksif"), ("registratieformulier", "ˈstraːtsif"),
])
def test_a_noun_in_tie_keeps_its_value_in_a_compound(engines, word, part):
    assert part in engines["nl-NL"].transcribe_word(word)


# INT prints [t] in intiem, legitiem, reptiel, antiek, atletiek, adoptiefkind, portiershokje and initiatiefrecht. nl.wiktionary: tiebreak ˈtɑjbrek.
@pytest.mark.parametrize("word, part", [
    ("intieme", "ˈtimə"), ("legitieme", "ˈtimə"), ("reptielen", "ˈtilən"), ("antiekzaak", "ˈtiks"),
    ("atletiekteam", "ˈtikt"), ("adoptiefkind", "ˈtifk"), ("portiershokje", "ˈtiːɹs"), ("initiatiefrecht", "ˈtifr"),
    ("stiekum", "ˈstik"), ("mortieraanval", "ˈtiːr"), ("tiebreak", "ˈtɑjb"), ("potentiele", "ˈtilə"),
    ("politiekunde", "ˈlitik"), ("politiekadviseur", "liˈtik"), ("productiefste", "dʏkˈtifstə"),
    ("productievere", "dʏkˈtivərə"), ("ambitieuzere", "ɑmbitˈjøːzərə"),
    ("adoptiefouders", "ˈtifɑu"), ("adoptiefmoeder", "ˈtifm"), ("projectielwapens", "tilʋ"), ("politiek-correcte", "tikɔ"),
    ("politiekvrouw", "tikf"), ("politiekredacteur", "liˈtikr"), ("exportief", "ˈtif"), ("supportief", "ˈtif"), ("optiekwinkel", "ˈtikʋ"), ("mortierinstallatie", "ˈtiːrɪ"), ("differentieelrekening", "ˈʃeilr"),
])
def test_another_word_with_tie_keeps_its_t(engines, word, part):
    assert part in engines["nl-NL"].transcribe_word(word)


# The ending -tie is [si] in the nl-BE spec: a compound has the value of the noun, also in the rows of the lexicon.
@pytest.mark.parametrize("code, word, part", [
    ("nl-BE", "politie", "poːˈlisi"), ("nl-BE", "politiemensen", "poːˈlisim"), ("nl-BE", "politieagent", "poːˈlisia"),
    ("nl-BE", "administratiekantoor", "ˈstraːsik"), ("nl-BE", "nazi-concentratiekamp", "ˈnaːtsi"), ("nl-BE", "adoptiefouders", "ˈtifɑu"),
    ("nl-BE-x-antwerp", "politieagent", "poːˈliːsia"), ("nl-BE-x-antwerp", "administratiekantoor", "ˈstɾaːsik"),
    ("nl-NL-x-limburg", "politieagent", "pouˈlitsia"),
])
def test_belgium_has_no_t_in_the_noun_or_in_its_compounds(engines, code, word, part):
    assert part in engines[code].transcribe_word(word)


# INT prints energie eː.nɛr.ˈʒiː and uitval ˈœyt.fɑl. Written as one word, ⟨ieu⟩ would read as one vowel and a glide.
@pytest.mark.parametrize("word, reading", [
    ("energieuitval", "einɛɹˈʒiœytfɑl"), ("politieuniform", "pouˈlitsiynifɔɹm"), ("vakantieuitje", "vaːˈkɑnsiœytjə"),
    ("milieunieuws", "milˈjøːnius"),
])
def test_ie_before_uit_or_uniform_belongs_to_the_first_noun(engines, word, reading):
    assert engines["nl-NL"].transcribe_word(word) == reading

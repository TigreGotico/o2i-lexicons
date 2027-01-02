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
    ("nl-NL", "avondvisite", "ˈaːvɔntfizitə"),
    ("nl-NL", "verplegende", "vəɹˈpleiχəndə"),
    ("nl-NL", "confederaties", "kɔnfədəˈraːtsis"),
    ("nl-NL", "lijkenstank", "ˈlɛikəstɑŋk"),
    ("nl-NL", "droomverhalen", "ˈdroumvəɹɦaːlən"),
    ("nl-BE", "droomverhalen", "ˈdroːmvərɦaːlən"),
    ("nl-NL", "soeprecept", "ˈsuprəsɛpt"),
    ("nl-NL", "doktersrecepten", "ˈdɔktəɹsrəsɛptən"),
    ("nl-NL", "telefoonmensen", "teiləˈfounmɛnsən"),
    ("nl-NL", "superaids", "ˈsypəreits"),
    # a stem in ⟨-en⟩ keeps its [n], also at the end of a longer first part: INT rekenboek, wapenwet, vuurtorenwachter
    ("nl-NL", "rekenmachines", "ˈreikənmɑʃinəs"),
    ("nl-NL", "kantorenteam", "kɑnˈtoᵊrətim"),
    ("nl-NL", "lijkenpatrouille", "ˈlɛikəpɑtrujə"),
    ("nl-NL", "oefenteam", "ˈufəntim"),
    ("nl-NL", "kerktorenpersoneel", "ˈkɛɹktoᵊrəmpɛɹsouneil"),
    # a plural in -toren is not the stem toren: INT lectorencollege lɛk.ˈtoː.rə.kɔ.leː.ʒə
    ("nl-NL", "detectorenteam", "deitɛkˈtoᵊrətim"),
    # two stresses keep the two parts apart (orthography2ipa#3523)
    ("nl-NL", "hypotheekaanvragen", "ɦipouˈteikˈaːnvraːχən"),
    ("nl-BE", "hypotheekaanvragen", "ɦipoːˈteːkˈaːnvraːɣən"),
    ("nl-NL", "kernwapenfabriek", "ˈkɛɹnʋaːpənfɑbrik"),
    ("nl-NL", "luchthavenpersoneel", "ˈlʏχtɦaːvəmpɛɹsouneil"),
    ("nl-NL", "steenovenpizza", "ˈsteinouvəmpitsaː"),
    ("nl-NL-x-limburg", "regenmachine", "ˈreixənmɑʃinə"),
    ("nl-NL-x-limburg", "wagenbestuurder", "ˈʋaːxəmbəstyːrdər"),
    ("nl-NL-x-groninge", "vrachtwagenchauffeur", "ˈfrɑχtʋaːχənʃouføᵊɹ"),
    # the first part is the number één, not the article
    ("nl-NL", "eenpersoons", "ˈeimpəɹsouns"),
    ("nl-BE", "eenpersoons", "ˈeːmpərsoːns"),
    # Antwerp has the tap between vowels
    ("nl-BE-x-antwerp", "computerresearch", "kɔmˈpjutəɾisʏrtʃ"),
    ("nl-BE-x-antwerp", "kantoorervaring", "kɑnˈtoːɾɛrvaːɾɪŋ"),
    ("nl-BE-x-antwerp", "brugrestaurant", "ˈbɾʏɣɾɛstoːɾɑnt"),
    # the English vowel of tank
    ("nl-NL", "hoofdtanks", "ˈɦouftɛŋks"),
    ("nl-NL", "olietankers", "ˈoulitɛŋkəɹs"),
    ("nl-NL", "plechtankers", "ˈplɛχtɑŋkəɹs"),
    ("nl-NL", "magneetankers", "mɑχˈneitɑŋkəɹs"),
    ("nl-BE", "tankauto", "ˈtɛŋkɑutoː"),
    ("nl-NL", "patiëntenzorg", "pɑˈʃɛntəzɔɹχ"),
    ("nl-NL", "regeringszaken", "rəˈχeᵊrɪŋsaːkən"),
])
def test_a_compound_has_the_reading_of_its_parts(code, word, reading):
    assert engine(code).transcribe_word(word) == reading


# INT lector ˈlɛk.tɔr and lectorencollege lɛk.ˈtoː.rə.kɔ.leː.ʒə: the plural has the stress on -o-
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "senioren", "seiniˈoᵊrən"),
    ("nl-NL", "donoren", "douˈnoᵊrən"),
    ("nl-NL", "mentoren", "mɛnˈtoᵊrən"),
    ("nl-NL", "mentorenteam", "mɛnˈtoᵊrətim"),
    ("nl-NL", "seniorenwoning", "seiniˈoᵊrəʋounɪŋ"),
    ("nl-NL", "straalmotoren", "ˈstraːlmoutoᵊrən"),
    ("nl-BE", "processoren", "proːsɛˈsoːrən"),
])
def test_the_plural_of_a_noun_in_or_moves_the_stress(code, word, reading):
    assert engine(code).transcribe_word(word) == reading


# a form has the sounds and the stress of its word: INT aandeel ˈaːn.deːl, ideaal iː.deː.ˈjaːl, tekort tə.ˈkɔrt
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "aandelen", "ˈaːndeilən"),
    ("nl-NL", "nadelen", "ˈnaːdeilən"),
    ("nl-NL", "idealen", "ideiˈaːlən"),
    ("nl-NL", "pensioenen", "pɛnˈʃunən"),
    ("nl-NL", "archeologe", "ɑɹχeiouˈlouχə"),
    ("nl-NL", "atmosferen", "ɑtmɔsˈfeᵊrən"),
    ("nl-NL", "coulissen", "kuˈlɪsən"),
    ("nl-NL", "doktoren", "dɔkˈtoᵊrən"),
    ("nl-NL", "tenoren", "təˈnoᵊrən"),
    ("nl-NL", "ingevallen", "ˈɪŋχəvɑlən"),
    ("nl-BE", "tekorten", "təˈkɔr̥tən"),
    ("nl-BE", "skeletten", "skəˈlɛtən"),
    ("nl-NL", "analysen", "aːnaːˈlizən"),
    ("nl-NL", "edelere", "ˈeidələrə"),
    ("nl-NL", "rachitische", "rɑˈχitisə"),
    ("nl-BE", "houdgrepen", "ˈɦɑutxreːpən"),
    ("nl-BE-x-antwerp", "carrousel", "kɑɾuˈsɛl"),
])
def test_a_form_follows_its_word(code, word, reading):
    assert engine(code).transcribe_word(word) == reading


# INT: pensioen pɛn.ˈʃuːn, koninginnedag koː.nɪ.ˈŋɪ.nə.dɑx; nl.wiktionary: contrapuntisch kɔntra'pʏntis
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL-x-polder", "ouderdomspensioen", "ˈaːudəɹdɔmspɛnʃun"),
    ("nl-NL-x-limburg", "bedrijfspensioenfonds", "bəˈdrɛifspɛnʃunfɔnts"),
    ("nl-BE", "bedrijfspensioenfonds", "bəˈdrɛifspɛnʃunfɔnts"),
    ("nl-NL", "koninginnestijl", "kounɪˈŋɪnəstɛil"),
    ("nl-NL", "contrapuntisch", "kɔntraːˈpʏntis"),
])
def test_a_compound_has_the_sounds_of_its_parts(code, word, reading):
    assert engine(code).transcribe_word(word) == reading


# INT: Hongaar hɔŋ.ˈɣaːr, Palestijns pɑ.ləs.ˈtɛins, Azteeks ɑs.ˈteːks, Nobelprijs noː.ˈbɛl.prɛis, legende lə.ˈɣɛn.də
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "hongaar", "ɦɔŋˈχaːɹ"),
    ("nl-NL", "hongaren", "ɦɔŋˈχaːrən"),
    ("nl-NL", "palestijnse", "pɑləsˈtɛinsə"),
    ("nl-NL", "nobelprijs", "nouˈbɛlprɛis"),
    ("nl-NL", "legenden", "ləˈχɛndən"),
    ("nl-BE", "azteekse", "ɑsˈteːksə"),
    ("nl-BE", "marokkanen", "maːrɔˈkaːnən"),
])
def test_a_word_that_int_writes_with_a_capital_has_the_stress_of_int(code, word, reading):
    assert engine(code).transcribe_word(word) == reading


# INT: fabriek fɑ.ˈbriːk, fabrikant fɑ.briː.ˈkɑnt, legende lə.ˈɣɛn.də, ion iː.ˈjɔn; nl.wiktionary: ionen 'jonə(n)
@pytest.mark.parametrize("code, word, reading", [
    ("nl-NL", "autofabrieken", "ˈɑutoufɑbrikən"),
    ("nl-NL", "abortusfabrieken", "aːˈbɔɹtʏsfɑbrikən"),
    ("nl-NL", "volkslegendes", "ˈvɔlksləχɛndəs"),
    ("nl-NL", "legendarisch", "leiχɛnˈdaːris"),
    ("nl-NL", "ionen", "iˈounən"),
    ("nl-NL", "spionen", "spiˈounən"),
    ("nl-BE", "fabriek", "fɑˈbrik"),
    ("nl-BE", "fabriekje", "fɑˈbrikjə"),
    ("nl-BE", "zuivelfabriek", "ˈzœyvəlfɑbrik"),
    ("nl-BE", "chocoladefabrikant", "ʃoːkoːˈlaːdəfɑbrikɑnt"),
    ("nl-BE", "legendes", "ləˈɣɛndəs"),
    ("nl-BE", "filmlegende", "ˈfɪlmləɣɛndə"),
    ("nl-NL-x-limburg", "wezenpensioen", "ˈʋeizəpɛnʃun"),
])
def test_fabriek_and_legende_keep_their_first_vowel_in_all_words(code, word, reading):
    assert engine(code).transcribe_word(word) == reading

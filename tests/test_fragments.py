"""The packaged IR fragments: which codes they serve and what they change."""
import functools
import json
import re
import tomllib
from pathlib import Path

import pytest
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon
from orthography2ipa.ir.cache import interpreter

import o2i_lexicons

ROOT = Path(__file__).parent.parent
ENTRY_POINTS = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))[
    "project"]["entry-points"]["orthography2ipa.fragments"]
SIDECARS = sorted((o2i_lexicons.DATA_DIR / o2i_lexicons.FRAGMENT_DIR).glob("*.meta.json"))


@pytest.mark.parametrize("sidecar", SIDECARS, ids=lambda p: p.name)
def test_the_sidecar_describes_the_fragment(sidecar):
    meta = json.loads(sidecar.read_text(encoding="utf-8"))
    fragment = json.loads(o2i_lexicons.fragment_path(meta["langs"][0]).read_text(encoding="utf-8"))
    assert meta["langs"] == fragment["langs"]
    counts = {key: len(value) for key, value in fragment["stress"].items()}
    counts["allophony"] = len(fragment.get("allophony", ()))
    counts["last_parts"] = len(fragment.get("compounds", {}).get("last_parts", ()))
    counts["joins"] = len(fragment.get("compounds", {}).get("joins", ()))
    counts["composition"] = len(fragment.get("composition", {}).get("first", ()))
    counts["respell"] = len(fragment.get("respell", {}).get("rewrite", ()))
    counts["sandhi"] = len(fragment.get("sandhi", ()))
    counts["stem_cuts"] = len(fragment.get("syllable", {}).get("stem_cuts", ()))
    assert meta["entries"] == {key: count for key, count in counts.items() if count}
    assert (ROOT / meta["source_notes"]).is_file()


def test_each_code_of_a_fragment_has_an_entry_point():
    langs = [c for s in SIDECARS for c in json.loads(s.read_text(encoding="utf-8"))["langs"]]
    assert sorted(langs) == sorted(ENTRY_POINTS)
    assert set(ENTRY_POINTS.values()) == {"o2i_lexicons:fragment_path"}


def test_a_code_with_no_fragment_is_an_error():
    with pytest.raises(LookupError, match="fi"):
        o2i_lexicons.fragment_path("fi")


# zithoogte: ANS §1.6.1, a compound keeps the stress of its first part, and its
# second part keeps the [h] of hoogte. domenica: DìPIn, the stress is on the third
# syllable from the end, and the regional spec keeps it.
@pytest.mark.parametrize("code, word, start", [
    ("nl-NL", "zithoogte", "ˈz"),
    ("nl-BE", "zithoogte", "ˈz"),
    ("it-IT-x-roma", "domenica", "doˈm"),
])
def test_the_fragment_places_the_stress(code, word, start):
    fragment = json.loads(o2i_lexicons.fragment_path(code).read_text(encoding="utf-8"))
    assert G2P(code, pipeline=Pipeline(fragments=(fragment,))).transcribe_word(word).startswith(start)


@pytest.fixture(scope="module")
def engine():
    return functools.lru_cache(lambda code: G2P(code, pipeline=Pipeline(
        lexicon=packaged_lexicon(code), fragments=packaged_fragments(code))))


# Compounds and derived forms that no dictionary lists. The part that a dictionary lists gives the sound:
# INT for nl-NL (functie [ˈfʏŋksi], machine [maːˈʃinə], garage [χaːˈraːʒə], slag [slɑχ], geld [χɛlt]),
# Infopédia for pt-PT (auto- [awtɔ], tele- [tɛlɛ], micro- [mikɾɔ]).
@pytest.mark.parametrize("code, word, sound", [
    ("nl-NL", "functiegroep", "ksi"),
    ("nl-NL", "informatieavond", "tsi"),
    ("nl-NL", "vakantiegevoel", "nsi"),
    ("nl-BE", "functiegroep", "ksi"),
    ("nl-NL", "machinebouw", "ʃin"),
    ("nl-NL", "garagebox", "ʒə"),
    ("nl-NL", "slagroomtaart", "slɑχ"),
    ("nl-NL", "collegegeldavond", "χɛld"),
    ("pt-PT", "autovila", "awtɔ"),
    ("pt-PT", "teletrabalho", "tɛlɛ"),
    ("pt-PT", "microempresa", "mikɾɔ"),
])
def test_a_compound_that_no_lexicon_lists_keeps_the_sounds_of_its_parts(engine, code, word, sound):
    assert word not in packaged_lexicon(code)
    assert sound in engine(code).transcribe_word(word)


# The stress of the first part in INT: machine mɑ.ˈʃiː.nə, communicatie -ˈkaː.tsiː, garage xaː.ˈraː.ʒə, college
# kɔ.ˈleː.ʒə, manege maː.ˈneː.ʒə. A derivation has its own: ANS §1.6.4.2 gives -eren the stress (kanonneren INT
# kaː.nɔ.ˈneː.rə), and an inflected form has the stress of its base: INT interesseren, effectief, diplomatiek.
@pytest.mark.parametrize("word, reading", [
    ("machinebouw", "mɑˈʃinəbɑu"),
    ("communicatieplan", "kɔmyniˈkaːtsiplɑn"),
    ("garagebouw", "χaːˈraːʒəbɑu"),
    ("collegebanken", "kɔˈleiʒəbɑŋkən"),
    ("collegejaren", "kɔˈleiʒəjaːrən"),
    ("collegegelden", "kɔˈleiʒəχɛldən"),
    ("manegegebouw", "maːˈneiʒəχəbɑu"),
    ("kanonneren", "kaːnɔˈneᵊrən"),
    ("interesseert", "ɪntərɛˈseᵊɹt"),
    ("accepteer", "ɑksɛpˈteᵊɹ"),
    ("controleerde", "kɔntrouˈleᵊɹdə"),
    ("effectieve", "ɛfɛkˈtivə"),
    ("diplomatieke", "diploumaːˈtikə"),
    ("secundaire", "seikʏnˈdɛːrə"),
    ("natuurkundige", "naːtyːɹˈkʏndəχə"),
    ("familieleden", "faːˈmilileidən"),
    ("conventionele", "kɔnvɛnʃouˈneilə"),
    ("gestandaardiseerd", "χəstɑndaːɹdiˈzeᵊɹt"),
    ("assistent-manager", "ɑsistɛntˈmɛnədʒəɹ"),
])
def test_a_dutch_compound_has_the_stress_of_its_first_part(engine, word, reading):
    assert engine("nl-NL").transcribe_word(word) == reading


# INT: procureur-generaal /proː.kyː.ˈrøːr.ɣeː.nə.ˈraːl/, executeur-testamentair /…tɛs.taː.mɛn.ˈtɛːr/, Romeins-katholiek /…kɑ.toː.ˈliːk/.
@pytest.mark.parametrize("code, word, ending", [
    ("nl-NL", "procureur-generaal", "χeinəˈraːl"),
    ("nl-NL", "procureurs-generaal", "χeinəˈraːl"),
    ("nl-NL", "secretarissen-generaal", "χeinəˈraːl"),
    ("nl-NL", "thesaurier-generaal", "χeinəˈraːl"),
    ("nl-BE", "procureur-generaal", "ɣeːnəˈraːl"),
    ("nl-NL", "executeur-testamentair", "taːmɛnˈtɛːɹ"),
    ("nl-NL", "romeins-katholiek", "kaːtouˈlik"),
])
def test_a_title_keeps_the_stress_and_the_vowels_of_its_last_part(engine, code, word, ending):
    reading = engine(code).transcribe_word(word)
    assert reading.endswith(ending) and reading.count("ˈ") == 1


def test_an_unlisted_compound_of_computer_has_its_vowel(engine):
    """INT computer kɔm.ˈpjuː.tər."""
    assert engine("nl-NL").transcribe_word("computertaal") == "kɔmˈpjutəɹtaːl"


# Britfone: haven't [hˈævənt]. CMUdict: amicable [AE1 M IH0], colander [K AA1 L], photometer [T AA1 M].
@pytest.mark.parametrize("code, word, sound", [
    ("en-GB", "haven't", "ˈhæv"),
    ("en-GB", "haven’t", "ˈhæv"),
    ("en-US", "haven't", "ˈhæv"),
    ("en-CA", "haven't", "ˈhæv"),
    ("en-US", "amicable", "ˈæmɪ"),
    ("en-US", "colander", "ˈkɑl"),
    ("en-GB", "photometer", "ˈtɒm"),
])
def test_a_word_that_only_looks_like_a_stem_keeps_its_own_sound(engine, code, word, sound):
    assert sound in engine(code).transcribe(word)


# Martinon (1913), Comment on prononce le français: p. 269 village, million; p. 266 note 3 the names in -ville;
# p. 267 cheville, recroqueville, Séville; p. 275 damner;
# p. 283 baptême, sculpter, exemption; pp. 239, 242 aiguille, linguiste; p. 74 solennel; p. 336 initier.
# cheville, famille, septembre and anguille only look like a stem.
@pytest.mark.parametrize("code, word, reading", [
    ("fr-FR", "village", "vilaʒ"),
    ("fr-FR", "bidonvilles", "bidɔ̃vil"),
    ("fr-FR", "million", "miljɔ̃"),
    ("fr-FR", "milligramme", "miliɡʁam"),
    ("fr-FR", "millilitre", "mililitʁ"),
    ("fr-FR", "millefeuille", "miləfœj"),
    ("fr-FR", "fourmillions", "fuʁmijjɔ̃"),
    ("fr-FR", "tranquillité", "tʁɑ̃kilite"),
    ("fr-FR", "cheville", "ʃəvij"),
    ("fr-FR", "chevillard", "ʃəvijaʁ"),
    ("fr-FR", "recroqueville", "ʁəkʁɔkəvij"),
    ("fr-FR", "recroquevillé", "ʁəkʁɔkəvije"),
    ("fr-FR", "Tocqueville", "tɔkəvil"),
    ("fr-FR", "Rocheville", "ʁɔʃəvil"),
    ("fr-FR", "Francheville", "fʁɑ̃ʃəvil"),
    ("fr-FR", "novillada", "nɔvijada"),
    ("fr-FR", "Novillard", "nɔvilaʁ"),
    ("fr-FR", "Séville", "sevij"),
    ("fr-FR", "sévillane", "sevijan"),
    ("fr-FR", "Housséville", "usevil"),
    ("fr-FR", "vermillions", "vɛʁmijjɔ̃"),
    ("fr-FR", "famille", "famij"),
    ("fr-FR", "condamner", "kɔ̃dane"),
    ("fr-FR", "baptiser", "batize"),
    ("fr-FR", "sculpture", "skyltyʁ"),
    ("fr-FR", "exempter", "ɛɡzɑ̃te"),
    ("fr-FR", "exemptiez", "ɛɡzɑ̃tje"),
    ("fr-FR", "exemption", "ɛɡzɑ̃psjɔ̃"),
    ("fr-FR", "septième", "sɛtjɛm"),
    ("fr-FR", "septembre", "sɛptɑ̃bʁ"),
    ("fr-FR", "aiguille", "ɛɡɥij"),
    ("fr-FR", "linguistique", "lɛ̃ɡɥistik"),
    ("fr-FR", "anguille", "ɑ̃ɡij"),
    ("fr-FR", "solennité", "sɔlanite"),
    ("fr-FR", "solenniser", "sɔlanize"),
    # the final -enn of the Breton first names is [ɛn]; -en keeps the rules (Martinon, p. 138 note 2)
    ("fr-FR", "Rozenn", "ʁozɛn"),
    ("fr-FR", "Tifenn", "tifɛn"),
    ("fr-CA", "Solenn", "sɔlɛn"),
    ("fr-FR", "Rosporden", "ʁɔspɔʁdɑ̃"),
    ("fr-FR", "initiative", "inisjativ"),
    ("fr-FR", "initiâmes", "inisjɑm"),
    ("fr-FR", "initiions", "inisjjɔ̃"),
    ("fr-FR", "initions", "inisjɔ̃"),
    ("fr-FR", "définitif", "definitif"),
    ("fr-BE", "village", "vilaʒ"),
    ("fr-FR-x-midi", "village", "vilaʒə"),
])
def test_a_french_stem_keeps_its_sound(code, word, reading):
    # The fragment alone: the lexicon already lists some of the words.
    assert G2P(code, pipeline=Pipeline(fragments=packaged_fragments(code))).transcribe_word(word) == reading


# The rules read the ending of these forms wrong, so only the sound of the stem is checked. TLFi, s.v. novillero
# [nɔvijeʀo]; Martinon (1913), p. 336 note 1: initier has the [s] in every form.
@pytest.mark.parametrize("word, sound, wrong", [
    ("novilleros", "nɔvij", "il"), ("initièrent", "inisj", "t"), ("initient", "inis", "t")])
def test_a_french_stem_keeps_its_sound_before_an_ending_that_the_rules_miss(word, sound, wrong):
    said = G2P("fr-FR", pipeline=Pipeline(fragments=packaged_fragments("fr-FR"))).transcribe_word(word)
    assert said.startswith(sound) and wrong not in said


@pytest.mark.parametrize("sidecar", SIDECARS, ids=lambda p: p.name)
def test_no_fragment_cites_a_source_at_second_hand(sidecar):
    fragment = json.loads(sidecar.with_name(sidecar.name.replace(".meta", "")).read_text(encoding="utf-8"))
    assert [r["id"] for r in fragment.get("allophony", ()) if re.search(r"\bas the o2i .* cites\b", r.get("notes", ""))] == []


@pytest.mark.parametrize("sidecar", SIDECARS, ids=lambda p: p.name)
def test_each_sound_rule_and_first_part_has_a_source_or_says_that_it_has_none(sidecar):
    fragment = json.loads(sidecar.with_name(sidecar.name.replace(".meta", "")).read_text(encoding="utf-8"))
    rows = [*fragment.get("allophony", ()), *fragment.get("composition", {}).get("first", ())]
    assert [r for r in rows if not (r.get("source_id") or r.get("notes"))] == []


# ANS §1.7.1.3: "functiewoorden krijgen normaal gesproken geen zinsaccent".
def test_dutch_function_words_have_no_mark_and_a_full_vowel(engine):
    text = "Er was een man en hij had het met de hond van zijn vrouw."
    assert engine("nl-NL").transcribe(text) == "ɛɹ ʋɑs ən ˈmɑn ɛn ɦɛi ɦɑt ət mɛt də ˈɦɔnt vɑn zɛin ˈvrɑu"
    assert engine("nl-NL").transcribe("dát") == "ˈdɑt"
    assert engine("nl-NL").transcribe("Ik ben, jij bent, wij en hen.") == "ɪk bɛn jɛi bɛnt ʋɛi ɛn ɦɛn"


# ANS §1.7.1.3 prints the accent on the particle: "De diRECtie geeft DIEven AAN".
@pytest.mark.parametrize("text, ipa", [
    ("Het licht aan.", "ət ˈlɪχt ˈaːn"), ("Hij gaat aan het werk.", "ɦɛi ˈχaːt aːn ət ˈʋɛɹk"), ("Ik heb het.", "ɪk ɦɛp ət")])
def test_a_dutch_particle_has_its_mark_before_a_pause(engine, text, ipa):
    assert engine("nl-NL").transcribe(text) == ipa


# INT prints the division of the loans: workshop ˈʋʉrk.ʃɔp, talkshow ˈtɒːk.ʃoːʋ, milkshake ˈmɪlk.ʃeːk.
@pytest.mark.parametrize("word, division", [
    ("workshop", "work-shop"), ("webshop", "web-shop"), ("molshopen", "mols-ho-pen"), ("talkshow", "talk-show"), ("slaapshirt", "slaap-shirt"),
    ("damesshirt", "da-mes-shirt"), ("huishouden", "huis-hou-den"), ("bondshotel", "bonds-ho-tel"),
    ("loshaken", "los-ha-ken"), ("vleeshaken", "vlees-ha-ken")])
def test_the_written_division_keeps_the_sh_of_a_loan(word, division):
    assert "-".join(interpreter("nl-NL", fragments=packaged_fragments("nl-NL")).syllables(word)) == division


# INT: seksshop /ˈsɛk.ʃɔp/, shirt /ˈʃʉrt/; one [ʃ] at the boundary.
@pytest.mark.parametrize("word, ipa", [("kaasshop", "ˈkaːʃɔp"), ("huisshirt", "ˈɦœyʃʏɹt"), ("vleeshaken", "ˈvleisɦaːkən"),
                                        ("kaasshopshuis", "ˈkaːʃɔpsɦœys")])
def test_the_ssh_of_a_shop_compound_is_one_sound(engine, word, ipa):
    assert engine("nl-NL").transcribe(word) == ipa


def _liaison_engine(code):
    """The engine of *code* with the rules and the French fragment, and no lexicon."""
    fragment = json.loads(o2i_lexicons.fragment_path(code).read_text(encoding="utf-8"))
    return G2P(code, pipeline=Pipeline(fragments=(fragment,)))


# OQLF, Contextes de liaisons obligatoires (2024): de bons amis, le gros arbre. Martinon (1913): p. 373 bas
# zétage; p. 387 en plei-nair, le moye-nâge, un ancie-nami. The controls: a function word, an aspirate h, a
# verb after a plural subject (OQLF, Contextes de liaisons facultatives) and the noun moyen.
@pytest.mark.parametrize("text, expected", [
    ("petits enfants", "pətiz‿ɑ̃fɑ̃"),
    ("de bons amis", "də bɔ̃z‿ami"),
    ("vieux amis", "vjøz‿ami"),
    ("belles années", "bɛlz‿ane"),
    ("gros arbre", "ɡʁoz‿aʁbʁ"),
    ("bas étage", "baz‿etaʒ"),
    ("plein air", "plɛn‿ɛʁ"),
    ("un ancien ami", "œ̃n‿ɑ̃sjɛn‿ami"),
    ("l'ancien appartement", "lɑ̃sjɛn‿apaʁtəmɑ̃"),
    ("petits et grands", "pəti e ɡʁɑ̃"),
    ("gros et laid", "ɡʁo e lɛ"),
    ("petits héros", "pəti eʁo"),
    ("les petits arrivent", "le pəti aʁivɑ̃"),
    ("les petits après", "le pəti apʁɛ"),
    ("en bas il dort", "ɑ̃ ba il dɔʁ"),
    ("certain et sûr", "sɛʁtɛ̃ e syʁ"),
    ("plein hiver", "plɛn‿ivɛʁ"),
])
def test_a_french_adjective_links_with_its_noun(text, expected):
    assert _liaison_engine("fr-FR").transcribe(text) == expected


# The same adjectives with no noun after them: a noun and its verb, an adverb, a preposition, a participle.
@pytest.mark.parametrize("text", [
    "le gros arrive",
    "il était gros autrefois",
    "le plein effectué",
    "les gros et les petits",
    "il est mauvais en maths",
    "il est mauvais hier",
    "le mauvais essaie",
    "l'ancien arrive",
    "l'ancien était là",
    "il est certain aujourd'hui",
    "c'est vain après tout",
    "le vilain attaque",
    "le mois prochain arrive",
    "le vieux arrive",
    "le vieux assis",
    "il est vieux autrefois",
    "les petits autrefois",
    "nous les petits avons",
    "vous les grands êtes",
    "vous les petits arrivez",
    "ils sont beaux ensemble",
    "il parle bas aussi",
    "le moyen arrive",
    "un moyen entre deux",
    "un gros hareng",
])
def test_a_french_adjective_with_no_noun_after_it_has_no_link(text):
    spoken = _liaison_engine("fr-FR").transcribe(text)
    assert not re.search("(?:z|ɛn)‿", spoken), spoken


@pytest.mark.parametrize("text, link", [
    ("un mauvais avis", "movɛz‿avi"),
    ("un mauvais élève", "movɛz‿elɛv"),
    ("un gros œuf", "ɡʁoz‿œf"),
    ("de gros ennuis", "ɡʁoz‿"),
    ("de vieux habits", "vjøz‿abi"),
    ("un ancien élève", "ɑ̃sjɛn‿elɛv"),
    ("un certain âge", "sɛʁtɛn‿ɑʒ"),
    ("en plein été", "plɛn‿ete"),
    ("un vilain oiseau", "vilɛn‿wazo"),
    ("les petits avions", "pətiz‿avjɔ̃"),
    ("en bas étage", "baz‿etaʒ"),
])
def test_a_french_adjective_links_with_the_nouns_of_the_list(text, link):
    assert link in _liaison_engine("fr-FR").transcribe(text)


def test_the_two_french_rules_with_a_list_of_nouns_have_the_same_list():
    fragment = json.loads(o2i_lexicons.fragment_path("fr-FR").read_text(encoding="utf-8"))
    rules = {rule["left_joined_spelling"]: rule.get("right_joined_spelling") for rule in fragment["sandhi"]}
    nouns = rules["^(?:gros|mauvais|vieux)$"]
    assert nouns == rules["^(?:(?:[dl]['’])?ancien|certain|lointain|plein|prochain|vain|vilain)$"]
    words = nouns.removeprefix("^(?:").removesuffix(")$").split("|")
    assert words == sorted(set(words))
    assert {"œuf", "oeuf", "yeux", "arc-en-ciel"} <= set(words)


def test_moyen_links_only_before_age():
    engine = _liaison_engine("fr-FR")
    assert engine.transcribe("le Moyen Âge") == "lə mwajɛn‿ɑʒ"
    assert "‿" not in engine.transcribe("moyen efficace")


# The nasal vowel of certain is [ẽ] in fr-CA and [ɛŋ] in the Midi; the link gives each the oral vowel and [n].
@pytest.mark.parametrize("code", ["fr-BE", "fr-CA", "fr-CH", "fr-CI", "fr-FR-x-midi"])
def test_the_varieties_link_the_adjectives_too(code):
    engine = _liaison_engine(code)
    assert engine.transcribe("certain ami") == "sɛʁtɛn‿ami"
    assert "z‿a" in engine.transcribe("petits amis")
    assert "z‿a" in engine.transcribe("gros arbre")
    for text in ("le gros arrive", "le plein effectué", "il était gros autrefois"):
        assert not re.search("[zn]‿", engine.transcribe(text)), text


def test_each_plural_adjective_of_the_fragment_has_an_effect():
    fragment = json.loads(o2i_lexicons.fragment_path("fr-FR").read_text(encoding="utf-8"))
    listed = fragment["sandhi"][0]["left_joined_spelling"]
    words = []
    for stem in listed.removeprefix("^(?:").removesuffix(")$").split("|"):
        words += [stem.replace("e?", "").replace("(?:le)?", ""), stem.replace("?", "").replace("(:le)", "le")]
    engine = _liaison_engine("fr-FR")
    assert all(re.search(listed, word) for word in words), words
    assert [word for word in words if not engine.transcribe(f"{word} amis").endswith("z‿ami")] == []

"""The fr-FR lexicon: the selection from Lexique, and the cited word rows."""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon  # noqa: E402

import build_french_lexicon as build  # noqa: E402
import french_liaison_nouns as liaison  # noqa: E402
import o2i_lexicons  # noqa: E402
import word_rows  # noqa: E402

COLUMNS = ["ortho", "phon", "cgram", "freqfilms2", "freqlivres"]
ROWS = [
    ("viennent", "vjEn", "VER", "1", "1"),
    ("vent", "v@", "NOM", "1", "1"),
    ("couvent", "kuv@", "NOM", "2", "2"),
    ("couvent", "kuv", "VER", "1", "1"),
    ("livrent", "livR", "VER", "1", "1"),
    ("tous", "tus", "PRO:ind", "9", "9"),
    ("jean", "dZin", "NOM", "9", "9"),
    ("mme", "madam", "NOM", "5", "5"),
    ("petite", "p°tit", "ADJ", "5", "5"),
    ("ignorent", "iNoR", "VER", "1", "1"),
    ("village", "vilaZ", "NOM", "1", "1"),
]
DICTIONARY = "\n".join("\t".join(row) for row in [COLUMNS, *ROWS])


def entries(kind):
    path = {"exception": o2i_lexicons.tsv_path, "patch": o2i_lexicons.patch_tsv_path}[kind]("fr-FR")
    return dict(line.split("\t") for line in path.read_text(encoding="utf-8").splitlines())


@pytest.fixture(scope="module")
def engine():
    return G2P("fr-FR", pipeline=Pipeline(lexicon={**entries("patch"), **entries("exception")}))


@pytest.fixture(scope="module")
def selection():
    dictionary, verbs = build.read_dictionary(DICTIONARY)
    gold = {"tous": ["tu", "tus"], "jean": ["ʒɑ̃", "dʒin"], "livrent": ["livʁɑ̃"], "petite": ["pətit"]}
    return build.select(dictionary, verbs, gold)


def test_a_verb_form_with_a_mute_ending_gets_an_entry(selection):
    assert selection[0]["viennent"] == "vjɛn"


def test_wikipron_does_not_refute_a_verb_form(selection):
    assert selection[0]["livrent"] == "livʁ"


def test_a_word_that_only_the_fragment_reads_right_keeps_its_entry(selection):
    assert selection[0]["village"] == "vilaʒ"


def test_the_last_vowel_before_r_is_open(selection):
    assert selection[0]["ignorent"].endswith("ɔʁ")


def test_a_homograph_an_abbreviation_and_a_word_of_the_rules_get_no_entry(selection):
    assert selection[0].keys() & {"couvent", "mme", "vent", "petite", "tous", "jean"} == set()
    assert "couvent" in selection[1]["homographs"]
    assert "jean" in selection[1]["refuted"]


@pytest.mark.parametrize("left, right, same", [
    ("pʁəmje", "pʁømje", True),
    ("lijɔ̃", "ljɔ̃", True),
    ("ilegal", "illegal", True),
    ("kuvɑ̃", "kuv", False),
    ("ʃaos", "kao", False),
])
def test_only_free_variants_are_alike(left, right, same):
    assert build.alike(left, right) is same


def test_an_entry_has_the_variants_of_the_rules_before_the_last_vowel():
    assert build.to_spec("komɑ̃s", "kɔmɑ̃sɑ̃") == "kɔmɑ̃s"
    assert build.to_spec("pœv", "pøvɑ̃") == "pœv"


@pytest.mark.parametrize("reading, rules, entry", [
    ("ptit", "pətit", "pətit"),
    ("ʁəʒtɛʁ", "ʁəʒətɛʁɑ̃", "ʁəʒətɛʁ"),
    # next to a vowel: interviewé, briefings, initiera, lieder
    ("ɛ̃tɛʁvjuve", "ɛ̃tɛʁvjəwe", "ɛ̃tɛʁvjuve"),
    ("bʁifiŋ", "bʁjəfɛ̃", "bʁifiŋ"),
    ("inisiʁa", "initjəʁa", "inisiʁa"),
    ("lidœʁ", "ljəde", "lidœʁ"),
    # after a vowel that the rules misread: baseball
    ("bɛzbol", "bazəbal", "bɛzbol"),
])
def test_an_entry_takes_a_schwa_of_the_rules_only_between_two_consonants(reading, rules, entry):
    assert build.to_spec(reading, rules) == entry


# TLFi: interviewer [ɛ̃tɛʀvjuve], briefing [bʀifiŋ], speakerine [spikʀin], retriever [ʀətʀivœ:ʀ]. Wiktionary: ennuiera [ɑ̃.nɥi.ʁa].
@pytest.mark.parametrize("word, reading", [
    ("interviewé", "ɛ̃tɛʁvjuve"), ("briefings", "bʁifiŋ"), ("lieder", "lidœʁ"), ("retriever", "ʁitʁivœʁ"),
    ("ennuiera", "ɑ̃nɥiʁa"), ("speakerine", "spikʁin"), ("rejetèrent", "ʁəʒətɛʁ")])
def test_a_shipped_patch_has_no_schwa_from_a_misread_spelling(word, reading):
    assert entries("patch")[word] == reading


def test_the_singular_checks_its_plural():
    dictionary = {"cookie": ["kuki"], "cookies": ["kukiz"], "poster": ["pɔstɛʁ"], "posters": ["pɔstɛʁ"],
                  "airbag": ["ɛʁbaɡ"], "airbags": ["ɛʁba"], "looks": ["luks"]}
    singulars = {word: word[:-1] for word in ("cookies", "posters", "airbags", "looks")}
    # WikiPron reads the verb poster and lacks look.
    gold = {"cookie": ["kuki"], "poster": ["pɔste"], "airbag": ["ɛʁbaɡ"]}
    entries_, report = build.select(dictionary, frozenset(), gold, singulars)
    assert entries_["cookies"] == "kuki"
    assert entries_["posters"] == "pɔstɛʁ"
    assert entries_["looks"] == "luks"
    assert "airbags" not in entries_
    assert report["corrected"] == ["airbags", "cookies"]


def test_a_word_in_oe_gets_the_ligature_that_french_writes():
    assert build.spellings("soeurs") == {"soeurs", "sœurs"}
    assert build.spellings("phoenix") == {"phoenix", "phœnix"}
    assert build.spellings("coefficient") == {"coefficient"}
    assert build.spellings("oedème") == {"oedème"}


@pytest.mark.parametrize("word, reading", [
    ("belle-sœur", "bɛlsœʁ"), ("chef-d'œuvre", "ʃɛdœvʁ"), ("phœnix", "feniks"),
    ("fœtus", "fetys"), ("manœuvrent", "manœvʁ"), ("cœur", "kœʁ"), ("œdème", "edɛm")])
def test_the_ligature_reads_as_the_two_letters(engine, word, reading):
    assert engine.transcribe_word(word) == reading


def test_only_a_regular_plural_has_a_singular():
    rows = [["ortho", "phon", "nombre"], ["bienfaisants", "x", "p"], ["bienfaisant", "x", "s"], ["boeufs", "b2", "p"],
            ["boeuf", "b9f", "s"], ["souris", "x", ""], ["souri", "x", "s"], ["gens", "x", "p"]]
    assert build.read_singulars("\n".join("\t".join(row) for row in rows)) == {"bienfaisants": "bienfaisant"}


@pytest.mark.parametrize("word, reading", [
    ("démangeaisons", "demɑ̃ʒɛzɔ̃"), ("bienfaisants", "bjɛ̃fəzɑ̃"), ("bienfaisantes", "bjɛ̃fəzɑ̃t"),
    ("footballeurs", "futbolœʁ"), ("ambitieuses", "ɑ̃bisjøz"), ("airbags", "ɛʁbaɡ"), ("cookies", "kuki"),
    ("designer", "dizajnœʁ"), ("bœufs", "bø"), ("œufs", "ø")])
def test_a_plural_sounds_as_its_singular(engine, word, reading):
    assert engine.transcribe_word(word) == reading


def test_a_wrong_reading_of_lexique_is_not_shipped():
    assert entries("exception")["agrovilles"] == "aɡʁɔvil"
    assert entries("exception")["exemptiez"] == "ɛɡzɑ̃tje"
    assert not {"agrovilles", "exemptiez", "sévillan", "sévillane"} & entries("patch").keys()


@pytest.mark.parametrize("sentence, reading", [
    ("ils viennent", "il vjɛn"),
    ("les enfants jouent", "le.z‿ɑ̃fɑ̃ ʒu"),
    ("les parents aiment", "ɛm"),
    ("l'orchestre", "lɔʁkɛstʁ"),
    ("un écho", "eko"),
    ("un fusil", "fyzi"),
    ("le week-end", "wik ɛnd"),
])
def test_the_lexicon_reads_words_in_a_sentence(engine, sentence, reading):
    said = engine.transcribe(sentence)
    assert said.replace("‿", "").replace(".", "").endswith(reading.replace("‿", "").replace(".", "")), said


# French Wiktionary: peut-être [pø.t‿ɛtʁ], guet-apens [ɡɛ.t‿a.pɑ̃], États-Unis [e.ta.z‿y.ni], Champs-Élysées
# [ʃɑ̃.z‿e.li.ze], Moyen-Orient [mwa.jɛ.n‿ɔ.ʁjɑ̃]; TLFi: vis-à-vis [vizavi]. Martinon (1913, p. 379): des gue(ts)-tapens.
@pytest.mark.parametrize("sentence, reading", [
    ("peut-être", "pøtɛtʁ"), ("avant-hier", "avɑ̃tjɛʁ"), ("un guet-apens", "œ̃ ɡɛtapɑ̃"),
    ("des guets-apens", "de ɡɛtapɑ̃"), ("vis-à-vis", "vizavi"), ("les États-Unis", "lez‿etazyni"),
    ("aux Champs-Élysées", "o ʃɑ̃zelize"), ("le Moyen-Orient", "lə mwajɛnɔʁjɑ̃"), ("le Moyen-Âge", "lə mwajɛnɑʒ")])
def test_a_compound_with_an_inner_liaison(engine, sentence, reading):
    assert engine.transcribe(sentence) == reading


# WikiPron: Solenn, Solenne [sɔlɛn], Nolwenn [nɔlwɛn]. Wiktionary: Rozenn [ʁo.zɛn], Maïwenn [maj.wɛn]. The stem of solennel must not read the first names.
@pytest.mark.parametrize("sentence, reading", [
    ("Solenn", "sɔlɛn"), ("Solenne", "sɔlɛn"), ("Nolwenn", "nɔlwɛn"), ("Rozenn", "ʁozɛn"),
    ("Maïwenn", "majwɛn"), ("Tifenn", "tifɛn"), ("Solenn arrive", "sɔlɛnaʁiv"),
    ("solennel", "sɔlanɛl"), ("solennité", "sɔlanite")])
def test_a_breton_first_name_ends_in_a_sounded_n(sentence, reading):
    said = G2P("fr-FR", pipeline=Pipeline(lexicon=packaged_lexicon("fr-FR", patches=True),
                                          fragments=packaged_fragments("fr-FR"))).transcribe(sentence)
    assert said.replace("‿", "").replace(".", "") == reading


# TLFi, s.v. hors-d'œuvre: [ɔʀdœːvʀ̥] init. asp.; s.v. porc-épic: [pɔʀkepik], plur. [pɔʀkepik].
@pytest.mark.parametrize("sentence, reading", [
    ("les hors-d'œuvre", "leɔʁdœvʁ"), ("un hors-d'œuvre", "œ̃ɔʁdœvʁ"), ("un haut-le-cœur", "œ̃oləkœʁ"),
    ("un porc-épic", "œ̃pɔʁkepik"), ("les porcs-épics", "lepɔʁkepik"), ("un porc", "œ̃pɔʁ")])
@pytest.mark.parametrize("patches", [False, True])
def test_a_row_keeps_the_aspirated_h_and_the_sounds_of_a_hyphenated_word(sentence, reading, patches):
    said = G2P("fr-FR", pipeline=Pipeline(lexicon=packaged_lexicon("fr-FR", patches=patches))).transcribe(sentence)
    assert said.replace(" ", "").replace("‿", "").replace(".", "") == reading


# Lexique reads each of these words wrong. TLFi: summum [sɔm(m)ɔm], quadrupler [kwadʀyple], gringo [gʀiŋgo],
# squatter, verb [skwate]. French Wiktionary: country [kun.tʁi], chum [tʃɔm], booster, noun [bus.tœʁ],
# computers [kɔ̃.pju.tœʁ], fielleuses [fjɛ.løz]. insights sounds as insight, which Lexique reads [insajt].
@pytest.mark.parametrize("word, reading", [
    ("summum", "sɔmɔm"), ("quadrupla", "kwadʁypla"), ("quadruplait", "kwadʁyplɛ"), ("gringos", "ɡʁiŋɡo"),
    ("squatter", "skwate"), ("squatters", "skwatœʁ"), ("booster", "bustœʁ"), ("boosters", "bustœʁ"),
    ("country", "kuntʁi"), ("chum", "tʃɔm"), ("chums", "tʃɔm"), ("computers", "kɔ̃pjutœʁ"),
    ("fielleuses", "fjɛløz"), ("insights", "insajt")])
def test_a_misreading_of_lexique_is_repaired(engine, word, reading):
    assert build.alike(engine.transcribe_word(word), reading)


def test_a_listed_homograph_gets_no_entry():
    # logos: the noun of philosophy [lɔgɔs] in the TLFi, and the plural of logo. pub: the bar [pœb] and publicité [pyb].
    dictionary = {"logos": ["lɔɡɔs"], "pub": ["pœb"], "viennent": ["vjɛn"]}
    entries_, report = build.select(dictionary, frozenset(), {})
    assert set(entries_) == {"viennent"}
    assert report["homographs"] == ["logos", "pub"]


@pytest.mark.parametrize("word", ["logos", "pub", "pubs", "jean", "marc", "tous", "couvent", "excellent", "président"])
def test_a_word_with_a_second_common_reading_has_no_entry(word):
    assert word not in entries("patch")
    assert word not in entries("exception")


def plain(ipa):
    """*ipa* in the symbols of the spec: the TLFi writes [ʀ], length and a mute mark."""
    ipa = unicodedata.normalize("NFD", ipa)
    ipa = re.sub("[ː\u0325]", "", ipa).replace("ʀ", "ʁ").replace("g", "ɡ")
    return unicodedata.normalize("NFC", re.sub("ɑ(?!\u0303)", "a", ipa))


def test_a_row_has_the_reading_that_its_citation_quotes():
    rows = word_rows.read_rows(ROOT / "sources" / "fr-FR" / "word_rows.tsv")
    wrong = []
    for word, (ipa, _, source) in rows.items():
        quoted = re.search(r"^TLFi, s\.v\. ([^,]+), Prononciation \[(.+?)\]", source)
        if quoted is None:
            assert re.match(r"(Martinon \(1913\), .*p\. \d+|WikiPron fra_latn_broad\.tsv, commit \w+, entry \w+|French Wiktionary, entry [\w-]+, revision \d+, \[.+\])",
                            source), word
        elif plural := re.search(r"\], plur\. \[(.+?)\]$", source):
            if not build.alike(ipa, plain(plural[1])):
                wrong.append((word, ipa, source))
        elif quoted[1] not in ("week-end", "vraisemblable") or word == quoted[1]:
            readings = {plain(quoted[2]), plain(re.sub(r"\(.*?\)", "", quoted[2])), plain(re.sub("[()]", "", quoted[2]))}
            if not any(build.alike(ipa, reading) for reading in readings):
                wrong.append((word, ipa, source))
    assert wrong == []


def test_the_verb_forms_are_in_the_patches_only():
    assert {"viennent", "parlent", "aiment"} <= entries("patch").keys()
    assert not {"viennent", "parlent", "aiment"} & entries("exception").keys()


LIAISON_COLUMNS = ["ortho", "cgram", "genre", "nombre", "freqfilms2", "freqlivres"]


@pytest.mark.parametrize("rows, expected", [
    ([("arbre", "NOM", "m", "s", "30", "50")], ["arbre"]),
    ([("yeux", "NOM", "m", "p", "30", "50")], ["yeux"]),
    ([("oeuf", "NOM", "m", "s", "9", "9")], ["oeuf", "œuf"]),
    ([("idée", "NOM", "f", "s", "90", "90")], []),
    ([("chat", "NOM", "m", "s", "90", "90")], []),
    ([("hareng", "NOM", "m", "s", "9", "9")], []),
    ([("aréopage", "NOM", "m", "s", "1", "2")], []),
    ([("aide", "NOM", "m", "s", "60", "60"), ("aide", "VER", "", "s", "40", "40")], []),
    ([("humain", "NOM", "m", "s", "8", "8"), ("humain", "ADJ", "m", "s", "40", "40")], []),
    ([("élève", "NOM", "m", "s", "20", "20"), ("élève", "VER", "", "s", "13", "13")], ["élève"]),
], ids=["noun", "plural", "ligature", "feminine", "consonant", "aspirate-h", "rare", "verb", "adjective", "named"])
def test_the_list_of_nouns_for_the_liaison_takes_a_form_that_is_mostly_a_noun(rows, expected):
    assert liaison.liaison_nouns("\n".join("\t".join(row) for row in [LIAISON_COLUMNS, *rows])) == expected


def test_the_script_writes_the_same_list_into_both_rules(tmp_path, monkeypatch):
    table, fragment = tmp_path / "Lexique383.tsv", tmp_path / "fr.json"
    rows = [LIAISON_COLUMNS, ("arbre", "NOM", "m", "s", "30", "50")]
    table.write_text("\n".join("\t".join(row) for row in rows), encoding="utf-8")
    fragment.write_text(liaison.FRAGMENT.read_text(encoding="utf-8"), encoding="utf-8")
    with pytest.raises(SystemExit, match="is not the file"):
        liaison.main(["--dictionary", str(table), "--fragment", str(fragment)])
    monkeypatch.setitem(build.SOURCE, "source_sha256", hashlib.sha256(table.read_bytes()).hexdigest())
    assert liaison.main(["--dictionary", str(table), "--fragment", str(fragment)]) == 0
    before, after = (json.loads(path.read_text(encoding="utf-8")) for path in (liaison.FRAGMENT, fragment))
    changed = [new for old, new in zip(before["sandhi"], after["sandhi"], strict=True) if old != new]
    assert [rule["right_joined_spelling"] for rule in changed] == ["^(?:arbre)$"] * 2
    assert before["allophony"] == after["allophony"]

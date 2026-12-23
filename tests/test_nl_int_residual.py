"""The nl-NL build: the notation of the rows, the selection and the packaged files."""
import json
import sys
from pathlib import Path

import pytest
from orthography2ipa import G2P, Pipeline, packaged_lexicon

import o2i_lexicons

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_nl_int_residual as build  # noqa: E402
import entry_kinds as ek  # noqa: E402
import nl_notation as nl  # noqa: E402


@pytest.mark.parametrize("word, reading, expected", [
    # g and ch are [χ], h is [ɦ], coda r is [ɹ]
    ("hergeven", "ˈhɛr.ɣeː.və", "ˈɦɛɹχeivən"),
    # the final n of ⟨en⟩ comes back; a tense mid vowel before r
    ("proberen", "proː.ˈbeː.rə", "prouˈbeᵊrən"),
    # a high vowel is short except before r
    ("idee", "iː.ˈdeː", "iˈdei"),
    ("manier", "maː.ˈniːr", "maːˈniːɹ"),
    # the glide that INT writes in a hiatus
    ("via", "ˈviː.jaː", "ˈviaː"),
    # a coda glide is the second part of a diphthong
    ("nieuw", "ˈniːʋ", "ˈniu"),
    ("draai", "ˈdraːj", "ˈdraːi"),
    # ⟨sj⟩ over a syllable break
    ("huisje", "ˈhœys.jə", "ˈɦœyʃə"),
    # the stress mark stands before the onset
    ("waarom", "ʋaːr.ˈɔm", "ʋaːˈrɔm"),
    ("ontslaan", "ɔnt.ˈslaːn", "ɔntˈslaːn"),
    # the voicing and nasal place that INT writes stay
    ("onbekend", "ɔm.bə.ˈkɛnt", "ɔmbəˈkɛnt"),
    ("zakdoek", "ˈzɑɡ.duːk", "ˈzɑɡduk"),
    ("voetbal", "ˈvuːd.bɑl", "ˈvudbɑl"),
    ("synchroon", "sɪŋ.ˈxroːn", "sɪŋˈχroun"),
    # a restored ⟨n⟩ takes the place of ⟨k⟩ and not of ⟨b⟩ or ⟨c⟩
    ("tegenkomen", "ˈteː.ɣə.koː.mə", "ˈteiχəŋkoumən"),
    ("openbaar", "oː.pə.ˈbaːr", "oupənˈbaːɹ"),
    ("tegengif", "ˈteː.ɣə.ɣɪf", "ˈteiχəŋχɪf"),
    ("havengeld", "ˈhaː.vəŋ.ɣɛlt", "ˈɦaːvəŋχɛlt"),
    ("boekenclub", "ˈbuː.kə.klʉp", "ˈbukənklʏp"),
    # [oː] before [j] stays only for ⟨ooi⟩
    ("project", "proː.ˈjɛkt", "prouˈjɛkt"),
    ("jojo", "ˈjoː.joː", "ˈjoujou"),
])
def test_an_int_reading_in_spec_notation(word, reading, expected):
    assert nl.to_spec(f"/{reading}/", word) == expected


def test_no_n_is_added_before_a_nasal():
    assert nl.to_spec("/ˈʋoːn.ʋaː.ɣəŋ.kɑmp/", "woonwagenkamp") == "ˈʋounʋaːχəŋkɑmp"


def test_an_n_that_cannot_be_placed_gives_no_reading():
    # two nuclei for three spelled vowels, and the ⟨en⟩ is inside the word
    assert nl.to_spec("/ˈaː.bə/", "abendo") == ""


def test_a_wikipron_reading_in_spec_notation():
    assert nl.to_spec(nl.wikipron_string("v r ɑ u̯ ə"), "vrouwen") == "vrɑuən"


@pytest.mark.parametrize("word, ipa, expected", [
    ("onbekend", "ɔmbəˈkɛnt", "ɔnbəˈkɛnt"),
    ("zakdoek", "ˈzɑɡduk", "ˈzɑkduk"),
    ("dankbaar", "ˈdɑŋɡbaːɹ", "ˈdɑnkbaːɹ"),
])
def test_the_form_that_is_compared_with_wikipron(word, ipa, expected):
    assert nl.underlying(ipa, word) == expected


@pytest.mark.parametrize("row, rules, reading, against", [
    # the row undoes an assimilation that INT writes and the rules make
    ("ˈvutbɑl", "ˈvudbɑl", "/ˈvuːd.bɑl/", True),
    ("ˈaːnbidən", "ˈaːmbidən", "/ˈaːm.biː.də/", True),
    # INT itself writes the difference
    ("sɪŋˈχroun", "sɪnˈχroun", "/sɪŋ.ˈxroːn/", False),
    # another sound differs too
    ("ˈvutbal", "ˈvudbɑl", "/ˈvuːd.bɑl/", False),
])
def test_the_gate_for_voicing_and_nasal_place(row, rules, reading, against):
    assert nl.against_source(row, rules, reading) is against


@pytest.mark.parametrize("word, int_reading", [
    ("ongeveer", "ɔŋχəˈveᵊɹ"), ("aanbieden", "ˈaːmbidə"), ("voetbal", "ˈvudbɑl"),
    ("misdaad", "ˈmɪzdaːt"), ("liefde", "ˈlivdə"),
])
def test_an_assimilated_word_has_no_row_or_the_int_reading(word, int_reading):
    # aanbieden: the row would add the ⟨n⟩ of ⟨en⟩ to the INT reading
    row = packaged_lexicon("nl-NL", patches=True).get(word)
    assert row in (None, int_reading, int_reading + "n" * (word == "aanbieden"))


@pytest.mark.parametrize("word, expected", [
    ("collega's", "kɔˈleiχaːs"), ("radio's", "ˈraːdious"), ("paraplu's", "paːraːˈplys"),
    ("pizza's", "ˈpitsaːs"), ("baby's", "ˈbeibis"),
])
def test_a_plural_with_an_apostrophe(word, expected):
    engine = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL", patches=True)))
    assert engine.transcribe_word(word) == expected
    assert engine.transcribe_word(word.replace("'", "’")) == expected


def test_the_comparison_of_two_sources_leaves_out_stress_r_and_high_length():
    assert nl.segments("maːˈniːɹ") == nl.segments("maːnir")
    assert nl.segments("maːˈniːɹ") != nl.segments("mɑniːr")


@pytest.mark.parametrize("word", ["appel", "regent", "voorkomt", "ondergaat", "doorloop",
                                  "overkom", "doorloopt"])
def test_a_homograph_gets_no_row(word):
    assert word in build.homographs({})


def test_two_int_readings_of_a_prefixed_verb_cover_its_forms():
    found = build.homographs({"omgeven": ["/ˈɔm.ɣeː.və/", "/ɔm.ˈɣeː.və/"]})
    assert {"omgeven", "omgeef", "omgeeft"} <= found
    assert "omgeving" not in found


@pytest.mark.parametrize("word, ipa, refused", [
    ("team", "ˈtim", False),
    ("cake", "ˈkeik", True),       # a loan spelling
    ("jury", "ˈʒyːri", True),
    ("opzien", "ˈɔpsin", False),
    ("omzien", "ˈɔmzin", True),    # a prefix that can be separable or not
    ("eh", "ˈə", True),
    ("onderweg", "ɔndəɹˈʋɛχ", False),
])
def test_the_screen_of_a_single_reading(word, ipa, refused):
    assert (build.single_reading_screen(word, ipa, "") is not None) is refused


def test_one_source_does_not_give_an_english_a():
    assert build.single_reading_screen("plannetje", "ˈplɛnətjə", "ˈplɑnətjə") == (
        "one source only: ⟨a⟩ read [ɛ]")


def test_an_int_a_that_its_base_word_contradicts():
    readings = {"plan": ["/ˈplɑn/"], "tank": ["/ˈtɛŋk/"]}
    assert build.base_reads_a("plannen", "ˈplɛnən", "ˈplɑnən", readings)
    assert not build.base_reads_a("tanks", "ˈtɛŋks", "ˈtɑŋks", readings)


def test_the_kinds():
    assert ek.nl_nl_kind("chef", "ˈχɛf", "ˈʃɛf")[0::2] == ("exception", "loanword")
    assert ek.nl_nl_kind("bureau", "ˈbyːrou", "byːˈrou")[0::2] == ("exception", "lexical_stress")
    assert ek.nl_nl_kind("heldin", "ˈɦɛldɪn", "ɦɛlˈdɪn")[0] == "patch"
    assert ek.nl_nl_kind("manier", "ˈmaːniːɹ", "maːˈniːɹ")[:2] == (
        "patch", "docs/leads.md § nl-NL stress")


def test_the_build_applies_the_agreement_rule(tmp_path, monkeypatch):
    ipadict = tmp_path / "nl.txt"
    ipadict.write_text(
        "hotel\t/hoː.ˈtɛl/\n"          # both sources agree
        "machine\t/mɑ.ˈʃiː.nə/\n"      # both sources agree
        "kapitein\t/kɑ.piː.ˈtɛin/\n"   # WikiPron has aː
        "appel\t/ˈɑ.pəl/\nappel\t/ɑ.ˈpɛl/\n"
        "levensecht\t/ˈleː.vəs.ˈɛxt/\n",   # two stress marks
        encoding="utf-8")
    wikipron = tmp_path / "wikipron.tsv"
    wikipron.write_text("hotel\tɦ oː t ɛ l\nmachine\tm ɑ ʃ i n ə\nkapitein\tk aː p i t ɛ i̯ n\n",
                        encoding="utf-8")
    frequencies = tmp_path / "freq.txt"
    frequencies.write_text("hotel 4\nmachine 3\nkapitein 2\nappel 1\nlevensecht 1\n", encoding="utf-8")
    excluded = tmp_path / "excluded.tsv"
    plurals = tmp_path / "plurals.txt"
    plurals.write_text("hotel\nkapitein\n", encoding="utf-8")
    assert build.main(["--ipadict", str(ipadict), "--wikipron", str(wikipron),
                       "--frequencies", str(frequencies), "--out", str(tmp_path / "out"),
                       "--excluded", str(excluded), "--plurals", str(plurals)]) == 0

    exception = (tmp_path / "out" / "nl-NL" / "ipadict.tsv").read_text(encoding="utf-8")
    assert exception == "fraîche\tˈfrɛʃ\njørgen\tˈjœrən\nmachine\tmɑˈʃinə\n"
    patch = tmp_path / "out" / "patches" / "nl-NL" / "ipadict.tsv"
    assert patch.read_text(encoding="utf-8") == "hotel\tɦouˈtɛl\nhotel's\tɦouˈtɛls\n"
    meta = json.loads((tmp_path / "out" / "nl-NL" / "ipadict.meta.json").read_text(encoding="utf-8"))
    assert meta["confirmation"] == {"machine": "second_source"}
    reasons = dict(line.split("\t")[:2] for line in excluded.read_text(encoding="utf-8").splitlines()[1:])
    assert reasons == {"appel": "INT gives several readings",
                       "kapitein": "INT disagrees with WikiPron",
                       "levensecht": "INT does not give one stressed syllable",
                       "kapitein's": "a plural in ⟨'s⟩: INT does not confirm the reading of the singular"}


@pytest.mark.parametrize("word, expected", [
    ("proberen", "prouˈbeᵊrən"), ("manier", "maːˈniːɹ"), ("idee", "iˈdei"),
    ("hotel", "ɦouˈtɛl"), ("bureau", "byːˈrou"), ("garage", "χaːˈraːʒə"),
    ("machine", "mɑˈʃinə"), ("chef", "ˈʃɛf"), ("persoon", "pəɹˈsoun"),
    ("fraîche", "ˈfrɛʃ"), ("jørgen", "ˈjœrən"),
])
def test_the_packaged_rows(word, expected):
    engine = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL", patches=True)))
    assert engine.transcribe_word(word) == expected


@pytest.mark.parametrize("word", ["appel", "regent", "voorkomen", "kapitein", "station"])
def test_a_word_with_no_agreed_reading_has_no_row(word):
    assert word not in packaged_lexicon("nl-NL", patches=True)


@pytest.mark.parametrize("word, expected", [
    ("abstract", "ɑpˈstrɑkt"),      # ⟨str⟩ is one Dutch onset
    ("aanschouwen", "aːnˈsχɑuən"),  # and so is ⟨sch⟩
])
def test_the_mark_stands_before_a_dutch_onset(word, expected):
    assert packaged_lexicon("nl-NL", patches=True)[word] == expected


def test_the_packaged_sidecar_names_both_sources():
    meta = o2i_lexicons.load_meta("nl-NL")
    assert (meta["source"], meta["tier"], meta["stress"]) == ("ipadict", "machine-generated", "source")
    assert meta["agreement_source"]["name"] == "wikipron"
    assert meta["licence"] == "CC-BY-SA-4.0"
    assert o2i_lexicons.load_patch_meta("nl-NL")["licence"] == "CC-BY-4.0"

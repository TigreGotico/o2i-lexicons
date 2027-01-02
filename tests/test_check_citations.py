"""The checker of the word rows: what counts as support, and what does not."""
import re
import sys
import unicodedata
from pathlib import Path

import pytest

import o2i_lexicons

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_citations as cc  # noqa: E402
import word_rows as wr  # noqa: E402

NATIONAL = {"nl": "nl-NL", "it": "it-IT", "fr": "fr-FR", "en": "en-GB", "pt": "pt-PT"}
SYLLABLE = re.compile("ɪə|ɛə|ʊə|eɪ|aɪ|aʊ|ɔɪ|əʊ|ɛi|œy|ɑu|øy|ei|ou|eᵊ|oᵊ|øᵊ|aːi|aːu|ɑy|[aeiouyøæɐɑɒɔəɛɜɪʊʌɨʏœ]")
REGIONAL = sorted(p.parent.name for p in ROOT.glob("sources/*/word_rows.tsv")
                  if p.parent.name not in {*NATIONAL.values(), "en-US", "pt-BR"})


@pytest.mark.parametrize(("row", "source", "language", "supported"), [
    ("ˈbeɪsbɔl", "ˈbeɪsˈbɔl", "en", True),
    ("ˈhɑmeɪd", "ˈhoʊmˈmeɪd", "en", False),
    ("ʌnˈfɪt", "ɐnfˈɪt", "en", True),
    ("əˈbiːz", "əʊˈbeɪz", "en", False),
    ("risuˈkːino", "riˈsukkino", "it", False),
    ("riˈsukːino", "riˈsukkino", "it", True),
    ("ˈpɔsta", "ˈposta", "it", False),
    ("ˈplaːtɦɔl", "ˈplɑtɦɔl", "nl", False),
    ("ɪˈlɛktɹuːd", "ɪlɛktɹəʊd", "en", False),
    ("ɪˈlɛktɹəd", "ɪlɛktɹəʊd", "en", False),
    ("ˈməʊtəkɑːd", "məʊtəkeɪd", "en", False),
    ("fluːɪdɪˈtiː", "fluːˈɪdətiː", "en", False),
    ("ˈsæksəfən", "sæksəfəʊn", "en", False),
])
def test_a_source_supports_a_row_with_its_consonants_stressed_vowel_and_stress(row, source, language, supported):
    assert cc.agree(row, source, language) is supported


@pytest.mark.parametrize(("word", "bases"), [("obeys", {"obey"}), ("scaring", {"scar", "scare"}), ("tidies", {"tidy"})])
def test_the_bases_of_an_english_form(word, bases):
    assert bases <= {base for base, _ in cc.english_bases(word)}


@pytest.mark.parametrize(("related", "word", "base", "expected"), [
    (cc.related_dutch, "tomaten", "tomaat", True),
    (cc.related_dutch, "overleefd", "overleven", True),
    (cc.related_dutch, "herkende", "herkennen", True),
    (cc.related_dutch, "regenten", "regentesk", False),
    (cc.related_dutch, "aspecten", "asperge", False),
    (cc.related_italian, "accorgersene", "accorgere", True),
    (cc.related_italian, "abbinala", "abbinano", True),
    (cc.related_italian, "zodiache", "zodiaca", True),
    (cc.related_italian, "spongia", "spore", False),
    (cc.related_italian, "cenosi", "cenobi", False),
])
def test_a_base_and_its_form_differ_only_in_an_ending(related, word, base, expected):
    assert related(word, base) is expected


@pytest.fixture
def checker(tmp_path, monkeypatch):
    """A checker of an Italian and an English dictionary with a few words."""
    def make(code, **files):
        monkeypatch.setitem(cc.FILES, code, tuple((name, f"{name}.tsv") for name in files))
        for name, words in files.items():
            (tmp_path / f"{name}.tsv").write_text("".join(f"{w}\t{r}\n" for w, r in words.items()), encoding="utf-8")
        return cc.Checker(code, tmp_path, {})
    return make


def test_a_form_keeps_the_sounds_of_the_letters_that_it_shares_with_its_base(checker):
    clips = checker("it-IT", CLIPS={"autorizzano": "autoˈriddzano"})
    assert clips.citation("autorizzalo", "awtoˈridːzalo") == "form of autorizzano: CLIPS"
    assert clips.citation("autorizzalo", "awtoˈritːsalo") is None
    assert clips.citation("autorizzalo", "awtoˈripːemu") is None


def test_a_word_that_a_dictionary_reads_another_way_is_no_compound(checker):
    words = checker("en-US", CMUdict={"foot": "ˈfʊt", "ball": "ˈbɔl", "football": "ˈfut"})
    assert words.citation("football", "ˈfʊtbɔl") is None


def test_the_citation_says_that_another_dictionary_has_another_stress(checker):
    words = checker("it-IT", **{"CLIPS": {"battere": "batˈtere"}, "WikiPron, no stress marks": {"battere": "battere"}})
    assert words.citation("battere", "ˈbatːere") == "WikiPron, no stress marks: battere; CLIPS has another stress"


@pytest.mark.parametrize(("code", "word"), [("nl-NL", "regenten"), ("pt-BR", "bordo"), ("pt-BR-x-sul", "externo")])
def test_a_homograph_of_any_list_is_refused(code, word):
    assert word in wr.homographs(code)


@pytest.mark.parametrize("code", REGIONAL)
def test_a_regional_row_keeps_the_stressed_syllable_of_the_national_entry(code):
    national = "pt-BR" if code.startswith(("pt-BR", "pt-UY")) else NATIONAL[code[:2]]
    entries = wr.read_entries(o2i_lexicons.tsv_path(national))

    def stressed(ipa):
        """The count of syllables before the stress and from it: a variety can have one glide more or less."""
        before, _, after = unicodedata.normalize("NFD", ipa).rpartition("ˈ")
        return len(SYLLABLE.findall(before)), len(SYLLABLE.findall(after))

    def moved(ipa, entry):
        return "ˈ" in entry and not any(a == b for a, b in zip(stressed(ipa), stressed(entry)))

    rows = wr.read_rows(ROOT / "sources" / code / "word_rows.tsv")
    assert not {w: ipa for w, (ipa, _, source) in rows.items() if "by orthography2ipa" in source
                and (w not in entries or moved(ipa, entries[w]))}

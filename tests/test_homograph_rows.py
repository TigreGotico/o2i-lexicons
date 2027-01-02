"""A word that has a homograph gets no row: bifonia decides its reading in context.

The lexicon key is the spelling before the mark stage, so a row beats a bifonia mark.
"""
import csv
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import orthography2ipa

import lexicon_build as lb  # noqa: E402

SOURCES = ROOT / "sources"
DATA = ROOT / "o2i_lexicons" / "data"
PT_PT_INPUT = SOURCES / "pt-PT" / "infopedia_rows.tsv"
PT_BR_INPUT = SOURCES / "pt-BR" / "open_vowels.tsv"
ALLOWLIST = SOURCES / "homograph_rows_shipped.txt"

# A plural row is false when its singular is a form of a verb (temos is not the plural of temo).
NOT_A_NOUN_SINGULAR = frozenset({"temo", "demo", "ver", "for", "perder"})
# The owner of the lexicon withdrew these nouns: lobo and molho have two senses with two heights.
WITHDRAWN = frozenset({"lobo", "lobos", "molho", "molhos"})


def lines(path):
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


BIFONIA = frozenset(lines(SOURCES / "bifonia_homographs.txt"))
#: The Infopédia headwords with two readings that differ in the height of the stressed e or o.
TWO_HEIGHTS = frozenset(lines(SOURCES / "pt-PT" / "infopedia_two_heights.txt"))
NOT_A_VERB = {line.split("\t")[0] for line in lines(SOURCES / "pt-PT" / "not_a_verb.tsv")}
INFINITIVES = frozenset(lines(SOURCES / "pt-PT" / "verb_infinitives.txt")) - NOT_A_VERB


def reason(word, ipa):
    found = lb.homograph_reason(word, ipa, BIFONIA, INFINITIVES)
    return found[0] if found else None


def input_problem(word, ipa, source):
    if word in WITHDRAWN:
        return "withdrawn"
    plural = lb.PT_PT_PLURAL.fullmatch(source)
    if (plural.group(1) if plural else word) in TWO_HEIGHTS:
        return "two heights in the source"
    if plural and plural.group(1) in NOT_A_NOUN_SINGULAR:
        return "plural of a verb form"
    return reason(word, ipa)


def pt_pt_rows():
    return [(r["word"], r["ipa"], r["source"]) for r in
            csv.DictReader(PT_PT_INPUT.open(encoding="utf-8"), delimiter="\t")]


def test_the_pt_pt_input_has_no_word_with_a_homograph():
    rows = pt_pt_rows()
    assert len(rows) == 1612
    assert {w: p for w, ipa, source in rows if (p := input_problem(w, ipa, source))} == {}


@pytest.mark.parametrize("word, ipa, source, expected", [
    ("gosto", "ˈɡoʃtu", "stressed mid vowel: Infopédia", "in the bifonia list"),
    ("controlo", "kõˈtɾolu", "stressed mid vowel: Infopédia", "verb form with another height"),
    ("etiqueta", "itiˈketɐ", "stressed mid vowel: Infopédia", "verb form with another height"),
    ("etiquetas", "itiˈketɐʃ", "regular plural of etiqueta: Infopédia; rule pending in orthography2ipa",
     "verb form with another height"),
    ("priora", "pɾiˈoɾɐ", "stressed mid vowel: Infopédia", "verb form with another height"),
    ("testo", "ˈteʃtu", "stressed mid vowel: Infopédia", "verb form with another height"),
    ("coma", "ˈkomɐ", "stressed mid vowel: Infopédia", "verb form that the pages do not decide"),
    ("tomo", "ˈtomu", "stressed mid vowel: Infopédia", "verb form that the pages do not decide"),
    ("sono", "ˈsonu", "stressed mid vowel: Infopédia", "verb form that the pages do not decide"),
    ("exegeta", "izɨˈʒɛtɐ", "initial ex: Infopédia; rule pending in orthography2ipa", "two heights in the source"),
    ("termidores", "tɨɾmiˈdoɾɨʃ", "regular plural of termidor: Infopédia; rule pending in orthography2ipa",
     "two heights in the source"),
    ("temos", "ˈtemuʃ", "regular plural of temo: Infopédia; rule pending in orthography2ipa",
     "plural of a verb form"),
    ("lobo", "ˈlobu", lb.PT_PT_CLOSE_O_SOURCE, "withdrawn"),
    ("sopremos", "suˈpɾemuʃ", "regular plural of sopremo: Infopédia; rule pending in orthography2ipa",
     "first person plural of a first-conjugation verb"),
])
def test_the_guard_refuses_a_row_with_a_homograph(word, ipa, source, expected):
    assert input_problem(word, ipa, source) == expected


@pytest.mark.parametrize("word, infinitive, height", [
    ("levo", "levar", "open"), ("leva", "levar", "open"),
    ("remo", "remar", None), ("toma", "tomar", None), ("fecho", "fechar", "close"), ("desejo", "desejar", "close"),
    ("chega", "chegar", "close"), ("devo", "dever", "close"), ("deva", "dever", "close"),
    ("deve", "dever", "open"), ("deves", "dever", "open"),
    ("temo", "temer", None), ("pego", "pegar", "open"), ("sonho", "sonhar", None),
    ("toque", "tocar", "open"), ("entregue", "entregar", "open"), ("afetam", "afetar", "open"),
    ("devem", "dever", "open"), ("devam", "dever", "close"), ("anexo", "anexar", None),
    ("voa", "voar", "close"), ("perdoa", "perdoar", "close"), ("inveja", "invejar", "open"),
    ("vexa", "vexar", "open"), ("serve", "servir", "open"), ("dormem", "dormir", "open"),
    ("sirvo", "servir", None), ("agride", "agredir", None), ("gemem", "gemir", None),
])
def test_verb_form_height_follows_cunha_and_cintra(word, infinitive, height):
    assert lb.verb_form_height(word, infinitive) == height


def test_a_verb_form_with_the_height_of_its_verb_has_no_homograph():
    assert lb.homograph_reason("levo", "ˈlɛvu", BIFONIA, INFINITIVES) is None
    assert lb.homograph_reason("levo", "ˈlevu", BIFONIA, INFINITIVES) == (
        "verb form with another height", "levar")
    assert lb.homograph_reason("boca", "ˈbokɐ", BIFONIA, INFINITIVES) == (
        "verb form with another height", "bocar")


UNDECIDED = "verb form that the pages do not decide"


def as_the_rules_stress(code, word, ipa):
    """Whether the row and the rules give one stressed vowel: such a row (seleciona, with the open
    pretonic vowel of selecionar) decides no height that the pages leave open."""
    rules = orthography2ipa.G2P(code).transcribe_word(word)
    return [re.search("ˈ[^aeiouɐɛɔ]*(.)", x).group(1) for x in (rules, ipa)] in [[v, v] for v in "aeiouɐɛɔ"]


def shipped_rows():
    """``(lect, kind, word, ipa)`` of each row that the packaged files hold, less the rows of the pt-PT input."""
    own = {r[0] for r in pt_pt_rows()}
    rows = []
    for code, source in (("pt-PT", "infopedia"), ("pt-BR", "nilc")):
        for kind, base in (("exception", DATA / code), ("patch", DATA / "patches" / code)):
            for line in (base / f"{source}.tsv").read_text(encoding="utf-8").splitlines():
                word, ipa = line.split("\t")
                if not (code == "pt-PT" and kind == "exception" and word in own):
                    rows.append((code, kind, word, ipa))
    return rows


def test_a_shipped_row_with_a_homograph_is_on_the_allowlist_and_the_list_only_shrinks():
    failing = {f"{code}\t{kind}\t{word}" for code, kind, word, ipa in shipped_rows()
               if reason(word, ipa) and not (reason(word, ipa) == UNDECIDED and as_the_rules_stress(code, word, ipa))}
    allowed = set(lines(ALLOWLIST))
    assert failing - allowed == set()
    assert allowed - failing == set()

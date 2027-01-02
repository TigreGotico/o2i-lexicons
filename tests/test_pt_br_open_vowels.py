"""The pt-BR exception file gives an open stressed vowel to words whose sources agree on it."""
import json
import difflib
import re
import sys
from pathlib import Path

import pytest

import orthography2ipa as o2i

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402
import pt_br_open_forms as pof  # noqa: E402
import word_rows  # noqa: E402

INPUT = ROOT / "sources" / "pt-BR" / "open_vowels.tsv"
VERB_FORMS = ROOT / "sources" / "pt-BR" / "verb_forms.tsv"
PACKAGED = ROOT / "o2i_lexicons" / "data" / "pt-BR"
PATCHES = ROOT / "o2i_lexicons" / "data" / "patches" / "pt-BR"

# Height from Michaelis, confirmed by NILC or pt.wiktionary. The IPA is the rules
# output (hora ˈoɾɐ, nova ˈnovɐ, ...) with only the stressed vowel opened.
OPEN = {
    "hora": "ˈɔɾɐ",
    "nova": "ˈnɔvɐ",
    "festa": "ˈfɛstɐ",
    "porta": "ˈpɔɾtɐ",
    "escola": "isˈkɔlɐ",
}
# An inflected form: every Brazil reading of its en.wiktionary entry and NILC print the
# open vowel. The rules read pode ˈpod͡ʒi, quero ˈkeɾu, novos ˈnovus, olhos ˈoʎus.
FORMS = {
    "pode": "ˈpɔd͡ʒi",
    "quero": "ˈkɛɾu",
    "posso": "ˈpɔsu",
    "novos": "ˈnɔvus",
    "olhos": "ˈɔʎus",
    # a final r keeps its tap: the rules read tiver t͡ʃiˈveɾ, redor ʁeˈdoɾ
    "tiver": "t͡ʃiˈvɛɾ",
    "quiser": "kiˈzɛɾ",
    "estiver": "ist͡ʃiˈvɛɾ",
    "redor": "ʁeˈdɔɾ",
}
# The regular plural of an open row and the feminine of an open adjective in -o come from
# scripts/pt_br_open_forms.py; the counts are the lines of the input with that source.
N_FORMS = 3
# A headword that NILC and pt.wiktionary lack: Michaelis and every Brazil reading of its
# en.wiktionary entry print the open vowel. The rules read correto koˈʁetu, direto d͡ʒiˈɾetu.
N_HEADWORDS = 8
HEADWORDS = {
    "correto": "koˈʁɛtu",
    "direto": "d͡ʒiˈɾɛtu",
    "dialeto": "d͡ʒiaˈlɛtu",
    "trajeto": "tɾaˈʒɛtu",
    "arquiteto": "aɾkiˈtɛtu",
}
# A row that waits for a rule of orthography2ipa has one of these sources. The file holds
# none: the rules read the value of a written x and the open vowel before ct and pt.
X_SOURCE = "value of x: WikiPron pt-BR; rule pending in orthography2ipa"
CT_PT_SOURCE = "height before ct/pt: WikiPron pt-BR; rule pending in orthography2ipa"
N_X = 0
N_CT_PT = 0
PENDING = {
    "próximo": "ˈpɾɔsimu",
    "máximo": "ˈmasimu",
    "fixo": "ˈfiksu",
    "tóxico": "ˈtɔksiku",
    "conexão": "konekˈsɐ̃w̃",
    "oxigênio": "oksiˈʒẽniu",
    "auxiliar": "awsiliˈaɾ",
    "aproximou": "apɾosiˈmow",
    "sexo": "ˈsɛksu",
    "complexos": "kõˈplɛksus",
    "intelecto": "ĩteˈlɛkitu",
}
PLURALS = {
    "portas": "ˈpɔɾtɐs",
    "festas": "ˈfɛstɐs",
    "horas": "ˈɔɾɐs",
    "abertos": "aˈbɛɾtus",
}
# A rhizotonic present form of a first-conjugation verb with a written e in the stem:
# Cunha & Cintra p. 429 «levo, levas, leva e levam, com e semiaberto [ɛ]», p. 431
# «Seguem o modelo de levar os verbos da 1.ª conjugação que têm e gráfico no radical».
# The rules read injete ĩˈʒet͡ʃi and afeta aˈfetɐ.
N_RHIZOTONIC = 20
RHIZOTONIC = {
    "injete": "ĩˈʒɛt͡ʃi",
    "afeta": "aˈfɛtɐ",
    "objetas": "obiˈʒɛtɐs",
    "coleta": "koˈlɛtɐ",
}
# bolo and medo read close in the rules; medo has two VOLP entries with two heights.
# meta, logo, jogo and percebe are not rows; pertos has no row (perto is an adverb, with no source for a noun or an adjective).
CLOSE_CONTROLS = ("bolo", "medo", "pertos", "meta", "logo", "jogo", "percebe", "ceratose",
                  "morno", "senhor", "fosse", "fora", "for", "foram", "espessa", "espessas")
# The headwords with no row before, each with Michaelis and en.wiktionary (senhora: Aulete Digital too).
GROUP_ONE = {
    "senhora": "sẽˈɲɔɾɐ", "dezenove": "dezeˈnɔvi", "dezessete": "dezeˈsɛt͡ʃi", "meteoro": "meteˈɔɾu",
    "delta": "ˈdɛwtɐ", "embora": "ĩˈbɔɾɐ", "calote": "kaˈlɔt͡ʃi", "haltere": "awˈtɛɾi", "sincero": "sĩˈsɛɾu",
    "submerso": "subiˈmɛɾsu", "estresse": "isˈtɾɛsi", "persa": "ˈpɛɾsɐ", "pote": "ˈpɔt͡ʃi", "erva": "ˈɛɾvɐ",
    "sequer": "seˈkɛɾ", "exposta": "esˈpɔstɐ", "expostas": "esˈpɔstɐs", "compostos": "kõˈpɔstus",
    "esforços": "isˈfɔɾsus",
    # peça is also the present subjunctive of pedir, which has the open [ɛ] too (WikiPron pt-BR, Cunha & Cintra p. 434)
    "peça": "ˈpɛsɐ", "peças": "ˈpɛsɐs",
}


def generated(prefix):
    return [line for line in INPUT.read_text(encoding="utf-8").splitlines()[1:] if line.split("\t")[2].startswith(prefix)]


def patched():
    return o2i.packaged_lexicon("pt-BR", patches=True)


def reads(words):
    """The reading of each word with the packaged lexicon and the rules: a word has a row only while the rules
    read it wrong."""
    engine = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon=patched()))
    return {w: engine.transcribe(w) for w in words}


def test_open_vowel_words_get_the_sourced_reading():
    assert reads(OPEN) == OPEN


def test_the_rows_are_exceptions_with_the_class_citation_and_their_own_evidence():
    exceptions = o2i.packaged_lexicon("pt-BR")
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    assert exceptions.get("carioca") == "kaɾiˈɔkɐ"
    assert meta["citations"]["carioca"] == "Cunha & Cintra p. 40; orthography2ipa#1824"
    assert meta["reasons"]["carioca"] == "irregular"
    assert meta["open_vowel_rows"]["rows"]["carioca"] == "Michaelis, pt.wiktionary, VOLP unmarked"
    assert not set(bl.read_open_vowels(INPUT)) & set(packaged_rows(PATCHES))


def test_inflected_forms_and_regular_plurals_get_the_open_vowel():
    assert reads(FORMS | PLURALS) == FORMS | PLURALS


def test_a_form_row_names_the_revision_of_its_en_wiktionary_page():
    rows = bl.read_open_vowels(INPUT)
    for word in ("angola", "diversa", "externo"):
        assert bl.OPEN_VOWEL_REVISION.fullmatch(rows[word][1].removesuffix(", NILC")), word


def test_headwords_with_michaelis_and_en_wiktionary_get_the_open_vowel():
    assert reads(HEADWORDS) == HEADWORDS
    rows = bl.read_open_vowels(INPUT)
    assert sum(re.fullmatch(r"Michaelis, en\.wiktionary revision \d+", src) is not None
               for _, src in rows.values()) == N_HEADWORDS


def test_the_rules_read_the_words_of_the_two_pending_classes():
    rules = o2i.G2P("pt-BR")
    exceptions = o2i.packaged_lexicon("pt-BR")
    assert {w: rules.transcribe(w) for w in PENDING} == PENDING
    assert [w for w in PENDING if w in exceptions] == []


X_CHANGES = {("ʃ", "ks"), ("ʃ", "s"), ("ʃ", "z"), ("z", "ks"), ("s", "ks")}
VOWELS = frozenset("aeiouɛɔɐ")


def fold(ipa):
    """The reading without its stress marks and mid-vowel heights."""
    return ipa.replace("ɛ", "e").replace("ɔ", "o").replace("ˈ", "").replace("ˌ", "")


def vowels_before_stress(ipa):
    return sum(c in VOWELS for c in ipa[:ipa.index("ˈ")])


def x_changes(rules, row):
    """The ``(rules phones, row phones)`` pairs where the folded readings differ."""
    a, b = fold(rules), fold(row)
    changes = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "insert" and b[j1:j2] == "k" and a[i1:i1 + 1] == "s":
            changes.append(("s", "ks"))
        elif tag != "equal":
            changes.append((a[i1:i2], b[j1:j2]))
    return changes


def test_a_pending_row_differs_from_the_rules_only_where_its_rule_acts():
    rules = o2i.G2P("pt-BR")
    rows = bl.read_open_vowels(INPUT)
    x_rows = {w: ipa for w, (ipa, src) in rows.items() if src == X_SOURCE}
    ct_pt_rows = {w: ipa for w, (ipa, src) in rows.items() if src == CT_PT_SOURCE}
    assert (len(x_rows), len(ct_pt_rows)) == (N_X, N_CT_PT)
    assert [w for w in x_rows if "x" not in w] == []
    bad = []
    for word, ipa in x_rows.items():
        read = rules.transcribe(word)
        changes = x_changes(read, ipa)
        if (not changes or not set(changes) <= X_CHANGES
                or vowels_before_stress(read) != vowels_before_stress(ipa)):
            bad.append((word, read, ipa))
    assert bad == []
    assert [w for w, ipa in ct_pt_rows.items()
            if fold(rules.transcribe(w)) != fold(ipa) or rules.transcribe(w) == ipa
            or vowels_before_stress(rules.transcribe(w)) != vowels_before_stress(ipa)] == []


@pytest.mark.parametrize("word, wrong", [
    ("fixo", "ˈfiʃu"),          # the x keeps the value of the rules
    ("próximo", "ˈpɾɔʒimu"),    # a value that no x has
    ("anexar", "aˈneksaɾ"),     # the stress on another vowel
    ("anexar", "anekisˈaɾ"),    # a vowel that the rules do not have
])
def test_the_guard_refuses_a_row_with_a_wrong_value_or_stress(word, wrong):
    read = o2i.G2P("pt-BR").transcribe(word)
    changes = x_changes(read, wrong)
    assert (not changes or not set(changes) <= X_CHANGES
            or vowels_before_stress(read) != vowels_before_stress(wrong))


def test_rhizotonic_forms_get_the_open_vowel():
    assert reads(RHIZOTONIC) == RHIZOTONIC
    lexicon = patched()
    # colete is also the noun, with the close vowel, so the verb form has no row
    assert lexicon.get("colete") is None and lexicon.get("coletes") is None


def test_a_rhizotonic_row_is_a_form_of_its_verb_with_only_the_height_changed():
    rows = bl.read_open_vowels(INPUT)
    forms = {w: row for w, row in rows.items() if row[1].startswith("rhizotonic")}
    assert len(forms) == N_RHIZOTONIC
    for word, (ipa, sources) in forms.items():
        stem = bl.OPEN_VOWEL_RHIZOTONIC.fullmatch(sources).group(1)
        assert word in {stem + ending for ending in bl.RHIZOTONIC_ENDINGS}
        assert ipa.replace("ɛ", "e") == bl.pt_br_rules().transcribe(word) and ipa.count("ɛ") == 1


@pytest.mark.parametrize("row", [
    "chego\tˈʃɛɡu\trhizotonic form of chegar; Cunha & Cintra p. 431",        # p. 431, Observações 2
    "aconchego\takõˈʃɛɡu\trhizotonic form of aconchegar; Cunha & Cintra p. 431",
    "fecho\tˈfɛʃu\trhizotonic form of fechar; Cunha & Cintra p. 431",        # a palatal follows
    "desejo\tdeˈzɛʒu\trhizotonic form of desejar; Cunha & Cintra p. 431",
    "remo\tˈʁɛmu\trhizotonic form of remar; Cunha & Cintra p. 431",          # a nasal follows
    "tento\tˈtɛ̃tu\trhizotonic form of tentar; Cunha & Cintra p. 431",
    "cheiro\tˈʃɛjɾu\trhizotonic form of cheirar; Cunha & Cintra p. 431",     # the diphthong ei
    "seco\tˈsɛku\trhizotonic form of secar; Cunha & Cintra p. 431",          # seque: the stem changes its spelling
    "levamos\tleˈvɐ̃mus\trhizotonic form of levar; Cunha & Cintra p. 431",   # not a rhizotonic form
    "levo\tˈlɛvo\trhizotonic form of levar; Cunha & Cintra p. 431",          # another reading
    "logo\tˈlɔɡu\trhizotonic form of logar; Cunha & Cintra p. 431",          # the stem vowel is o
    "bebo\tˈbɛbu\trhizotonic form of beber; Cunha & Cintra p. 431",          # not the first conjugation
    "levo\tˈlɛvu\trhizotonic form of levar",                                # no page
])
def test_a_row_that_is_not_a_rhizotonic_form_with_the_open_vowel_stops_the_read(tmp_path, row):
    path = tmp_path / "open_vowels.tsv"
    path.write_text("word\tipa\tsources\n" + row + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="not a rhizotonic form"):
        bl.read_open_vowels(path)


def test_a_rhizotonic_row_of_a_verb_like_levar_reads(tmp_path):
    path = tmp_path / "open_vowels.tsv"
    path.write_text("word\tipa\tsources\nafeta\taˈfɛtɐ\trhizotonic form of afetar; Cunha & Cintra p. 431\n", encoding="utf-8")
    assert bl.read_open_vowels(path) == {"afeta": ("aˈfɛtɐ", "rhizotonic form of afetar; Cunha & Cintra p. 431")}


def test_the_form_rows_are_the_output_of_the_script():
    """Every open row has its regular plural, and every open adjective in -o its feminine, unless the guard refuses it."""
    rows = bl.read_open_vowels(INPUT)
    kept = {w for w, (_, src) in rows.items() if not pof.is_generated(src)}
    bases = pof.base_rows()
    evidence = {w: (parts, fem) for w, parts, fem in pof.orows.read_rows(pof.BASES)}
    bifonia = frozenset(pof.orows.read_list(pof.orows.SOURCES / "bifonia_homographs.txt"))
    infinitives = frozenset(pof.orows.read_list(pof.SOURCES / "verb_infinitives.txt")
                            + pof.orows.read_list(pof.orows.SOURCES / "pt-PT" / "verb_infinitives.txt"))
    shipped = frozenset(line.split("\t")[2] for line in pof.orows.read_list(pof.orows.SOURCES / "homograph_rows_shipped.txt")
                        if line.startswith("pt-BR\texception"))
    held = pof.held_words() | kept
    made, left = pof.generate(bases, evidence, {r[0] for r in pof.orows.read_rows(pof.HOMOGRAPHS)}, bifonia,
                              infinitives, held, shipped)
    assert made == [(w, rows[w][0], rows[w][1]) for w in sorted(rows) if pof.is_generated(rows[w][1])]
    assert len(made) == len(generated(bl.OPEN_VOWEL_PLURAL)) + len(generated(bl.OPEN_VOWEL_FEMININE))
    assert {w for ws in left.values() for w in ws} >= {"vogas"}
    # the plural of a verb form is a verb-form row, not an open-vowel row
    assert "arquitetas" in pof.held_words() and "arquitetas" not in rows
    assert reads(["arquitetas"]) == {"arquitetas": "aɾkiˈtɛtɐs"}


FORM_ROWS = {
    # Group 2 of the brief: the plural of a row that the exception file already held
    "fotos": ("ˈfɔtus", "regular plural of foto"),
    "atletas": ("aˈtlɛtɐs", "regular plural of atleta"),
    "maiores": ("maˈjɔɾis", "regular plural of maior"),
    "rochas": ("ˈʁɔʃɐs", "regular plural of rocha"),
    "nessas": ("ˈnɛsɐs", "regular plural of nessa"),
    "modernas": ("moˈdɛɾnɐs", "regular plural of moderna"),
    # the feminine of an open adjective in -o
    "moderna": ("moˈdɛɾnɐ", "feminine of moderno"),
    "sincera": ("sĩˈsɛɾɐ", "feminine of sincero"),
    "sinceras": ("sĩˈsɛɾɐs", "regular plural of sincera"),
}


def test_a_form_of_an_open_row_keeps_the_open_vowel():
    assert reads(FORM_ROWS) == {w: ipa for w, (ipa, _) in FORM_ROWS.items()}
    rows = bl.read_open_vowels(INPUT)
    assert {w: rows[w][1] for w in FORM_ROWS if w in rows} == {w: src for w, (_, src) in FORM_ROWS.items()
                                                              if w in rows}


WIKIPRON = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Languages" / "Portuguese" / "Orthography and Dictionaries" / "wikipron_por_latn_bz_broad.tsv"
GRAMMAR = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Languages" / "Portuguese" / "number-words" / "cunha_cintra_nova_gramatica_portugues_contemporaneo_djvu.txt"


def test_peca_has_the_wikipron_reading_of_the_noun_and_the_subjunctive_of_pedir():
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    assert {w: rules.transcribe(w) for w in ("peça", "peças")} == {"peça": "ˈpɛsɐ", "peças": "ˈpɛsɐs"}
    assert not {"peça", "peças"} & set(bl.read_open_vowels(INPUT))
    if not (WIKIPRON.exists() and GRAMMAR.exists()):
        pytest.skip("the saved WikiPron list or Cunha & Cintra is not on this machine")
    lines = {tuple(line.split("\t")) for line in WIKIPRON.read_text(encoding="utf-8").splitlines()}
    assert {("peça", "p ɛ s a"), ("peça", "p ɛ s ɐ"), ("peço", "p ɛ s o"), ("peço", "p ɛ s u")} <= lines
    book = GRAMMAR.read_text(encoding="utf-8")
    assert "peça, peças, peça, peçam, etc." in book and "peço , pedes, pede, pedem," in book
    assert "Presente do subjuntivo. Forma-se do radical da l. a pessoa do presente" in book


AULETE = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Languages" / "Portuguese" / "Orthography and Dictionaries" / "aulete_exceto.html"


def test_excetos_has_its_row_because_aulete_gives_exceto_as_an_adjective_and_a_noun():
    assert patched().get("excetos") == "eˈsɛtus"
    assert o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={})).transcribe("excetos") == "eˈsetus"
    assert word_rows.read_rows(INPUT.with_name("word_rows.tsv"))["excetos"][0] == "eˈsɛtus"
    assert "excetos" not in bl.read_open_vowels(INPUT)
    override = pof.orows.read_rows(pof.OVERRIDES)
    assert override == [
        ["diego", "-", "en.wiktionary revision 94588628, entry Diego: «Proper noun»; a proper name has no plural row"],
        ["exceto", "adj,noun", "Aulete Digital, entry exceto: «adj. excetuado», «s. m. (jur.)»"],
        ["morna", "adj,noun", "Aulete Digital, entry morno: «[Fem.: ó.Pl.: ó.]»; en.wiktionary, entry morna: noun (music) and adjective feminine of morno"],
        ["mornos", "-", "Aulete Digital, entry morno: «[Pl.: ó.]»; mornos is the plural of morno, so it has no plural row"],
    ]
    assert "excetos" in bl.OPEN_VOWEL_SOURCES["Aulete Digital"]


def test_without_the_override_exceto_is_no_base_and_has_no_plural(tmp_path, monkeypatch):
    path = tmp_path / "overrides.tsv"
    path.write_text("word\tparts\tsource\n", encoding="utf-8")
    monkeypatch.setattr(pof, "OVERRIDES", path)
    lexicon = next(Path.home().glob(".cache/huggingface/hub/datasets--TigreGotico--portuguese-unified-pronunciation-lexicon/snapshots/*/portuguese_pronunciation_lexicon.jsonl"), None)
    nilc = Path.home() / "tmp" / "ptbr-nouns-data" / "unitex.txt"
    if lexicon is None or not nilc.exists():
        pytest.skip("the unified lexicon or the NILC file is not on this machine")
    infinitives = frozenset(pof.orows.read_list(pof.SOURCES / "verb_infinitives.txt"))
    assert pof.parts_of_speech(lexicon, nilc, infinitives, {"exceto", "perto"})["exceto"][0] == "-"


def test_the_saved_aulete_page_holds_the_three_strings_of_the_exceto_entry():
    if not AULETE.exists():
        pytest.skip("the saved Aulete page is not on this machine")
    import html
    text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", AULETE.read_bytes().decode("utf-8", errors="replace"))).split())
    assert "exceto (ex.ce.to)[é]" in text
    assert "|| -, adj. excetuado." in text
    assert "|| -, s. m. (jur.) aquele contra quem se opôs uma exceção jurídica." in text


def test_a_form_of_a_close_masculine_has_no_row():
    """Never the reverse: the close feminine espessa of espesso, the plural of the close bolo, and the close morno
    that has an open feminine."""
    lexicon = patched()
    assert {w: lexicon.get(w) for w in ("espessa", "espessas", "bolos", "morno")} == {
        "espessa": None, "espessas": None, "bolos": None, "morno": None}


@pytest.mark.parametrize("row, message", [
    ("cariocas\tkaɾiˈokɐs\tregular plural of carioca", "is not the regular plural of carioca"),  # another reading
    ("cariocass\tkaɾiˈɔkɐss\tregular plural of cariocas", "is not the regular plural of cariocas"),  # a plural of a plural
    ("mesas\tˈmɛzɐs\tregular plural of mesa", "is not the regular plural of mesa"),        # no singular row
    ("papéis\tpaˈpɛjs\tregular plural of papel", "is not the regular plural of papel"),     # not the plural
    ("bolo\tˈbɔlu\tfeminine of bolu", "is not the feminine of bolu"),                       # no masculine row
    ("festa\tˈfɛstɐ\tfeminine of festo", "is not the feminine of festo"),
])
def test_a_form_row_that_is_not_a_form_of_its_open_row_stops_the_read(tmp_path, row, message):
    lines = [line for line in INPUT.read_text(encoding="utf-8").splitlines()
             if not line.split("\t")[0] in (row.split("\t")[0], "cariocas", "festa")]
    if not row.startswith("cariocas\t"):
        lines.append("cariocas\tkaɾiˈɔkɐs\tregular plural of carioca")
    path = tmp_path / "open_vowels.tsv"
    path.write_text("\n".join(lines + [row]) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        bl.read_open_vowels(path)


def test_the_sidecar_counts_each_source_by_its_name():
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    agreed = meta["open_vowel_rows"]["rows_agreed_by"]
    assert agreed["regular plural"] == len(generated(bl.OPEN_VOWEL_PLURAL))
    assert agreed["feminine"] == len(generated(bl.OPEN_VOWEL_FEMININE))
    assert agreed["en.wiktionary"] == N_FORMS + N_HEADWORDS
    assert agreed["Aulete Digital"] == 1  # mornos
    assert agreed.get(X_SOURCE, 0) == N_X and agreed.get(CT_PT_SOURCE, 0) == N_CT_PT
    assert agreed["rhizotonic form"] == N_RHIZOTONIC
    assert not [name for name in agreed if "revision" in name or name.startswith("regular plural of")]


def test_words_with_a_close_or_mixed_height_have_no_open_row():
    lexicon = patched()
    assert {w: lexicon.get(w) for w in CLOSE_CONTROLS} == dict.fromkeys(CLOSE_CONTROLS)


def test_the_headwords_of_the_brief_and_the_metaphony_forms_have_their_row():
    assert reads(GROUP_ONE) == GROUP_ONE
    lexicon = patched()
    # the singulars of the metaphony forms stay close
    assert {w: lexicon.get(w) for w in ("esforço", "posto", "composto", "porto")} == dict.fromkeys(
        ("esforço", "posto", "composto", "porto"))


def packaged_rows(directory=PACKAGED):
    text = (directory / "nilc.tsv").read_text(encoding="utf-8")
    return dict(line.split("\t") for line in text.splitlines())


def test_packaged_exceptions_are_the_build_rows_plus_the_input(tmp_path):
    entries = packaged_rows()
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    n_rows = len(INPUT.read_text(encoding="utf-8").splitlines()) - 1
    rows = bl.read_open_vowels(INPUT)
    assert len(rows) == n_rows
    assert {w: entries[w] for w in rows} == {w: ipa for w, (ipa, _) in rows.items()}
    word_rows.remove(entries, meta)
    for name in reversed(list(bl.ROW_CLASSES)):
        bl.ROW_CLASSES[name][2](entries, meta)
    assert len(entries) == 8  # the rows that the build makes by itself
    patched_words = frozenset(packaged_rows(PATCHES))
    for name in bl.ROW_CLASSES:
        bl.ROW_CLASSES[name][1](entries, meta, ROOT / "sources" / "pt-BR" / bl.ROW_FILES[name], patched_words)
    word_rows.add(entries, meta, "pt-BR", word_rows.read_rows(INPUT.with_name("word_rows.tsv")))
    bl.lb.write_lexicon(tmp_path, "nilc", entries, meta)
    for name in ("nilc.tsv", "nilc.meta.json"):
        assert (tmp_path / name).read_bytes() == (PACKAGED / name).read_bytes()
    assert meta["open_vowel_rows"]["count"] == n_rows
    assert "--open-vowels open_vowels.tsv" in meta["build_command"]


def build_rows():
    """The exception entries that no open-vowel row makes: the bases of the form rows."""
    own = {line.split("\t")[0] for line in INPUT.read_text(encoding="utf-8").splitlines()[1:]}
    return {w: ipa for w, ipa in packaged_rows().items() if w not in own}


def test_merge_refuses_a_word_that_the_build_emits():
    with pytest.raises(SystemExit, match="already emits 1"):
        bl.merge_open_vowels({**build_rows(), "carioca": "kaɾiˈokɐ"}, {"citations": {}, "reasons": {}}, INPUT)


def test_input_refuses_a_duplicate_word(tmp_path):
    path = tmp_path / "open_vowels.tsv"
    path.write_text("word\tipa\tsources\nhora\tˈɔɾɐ\tMichaelis, NILC\nhora\tˈɔɾɐ\tMichaelis, NILC\n",
                    encoding="utf-8")
    with pytest.raises(SystemExit, match="lists a word twice"):
        bl.read_open_vowels(path)


def test_merge_only_drops_a_row_that_left_the_input(tmp_path):
    lines = INPUT.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("voga\t")]
    assert len(kept) == len(lines) - 1
    (tmp_path / "open_vowels.tsv").write_text("".join(kept), encoding="utf-8")
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / name).write_bytes((PACKAGED / name).read_bytes())
    (tmp_path / "patch").mkdir()
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / "patch" / name).write_bytes((PATCHES / name).read_bytes())
    bl.rewrite_pt_br_rows(tmp_path, tmp_path / "patch", {"open_vowels": tmp_path / "open_vowels.tsv"})
    entries = dict(line.split("\t") for line in (tmp_path / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((tmp_path / "nilc.meta.json").read_text(encoding="utf-8"))
    assert len(entries) == 8 + len(kept) - 1 + sum(
        meta[key]["count"] for key in ("verb_form_rows", "strong_preterite_rows", "infopedia_assumed_rows",
                                         "word_rows"))
    assert "voga" not in entries and "voga" not in meta["citations"] and "voga" not in meta["reasons"]
    assert meta["open_vowel_rows"]["count"] == len(kept) - 1 and "voga" not in meta["open_vowel_rows"]["rows"]


def test_merge_refuses_a_word_that_the_patch_file_holds():
    with pytest.raises(SystemExit, match="already emits 1"):
        bl.merge_open_vowels(build_rows(), {"citations": {}, "reasons": {}}, INPUT, frozenset({"carioca"}))


#: word: packaged reading. Aulete Digital or WikiPron pt-BR gives the open stressed vowel.
OPEN_BY_BRAZILIAN_DICTIONARY = {
    "morna": "ˈmɔɾnɐ",
    "mornos": "ˈmɔɾnus",
    "mornas": "ˈmɔɾnɐs",
    "enquete": "ĩˈkɛt͡ʃi",
    "enquetes": "ĩˈkɛt͡ʃis",
    "Diego": "d͡ʒiˈɛɡu",
}


@pytest.mark.parametrize("word", OPEN_BY_BRAZILIAN_DICTIONARY)
def test_morna_mornos_mornas_enquete_enquetes_and_diego_read_open(word):
    packaged = OPEN_BY_BRAZILIAN_DICTIONARY[word]
    rules_only = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    engine = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon=patched()))
    # the rules alone give the same reading with the stressed vowel close
    assert rules_only.transcribe(word) == packaged.replace("ɛ", "e").replace("ɔ", "o")
    assert engine.transcribe(word) == packaged
    own = word_rows.read_rows(INPUT.with_name("word_rows.tsv")) | bl.read_open_vowels(INPUT)
    assert own[word.lower()][0] == packaged


def test_morno_stays_close():
    engine = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon=patched()))
    assert engine.transcribe("morno") == "ˈmoɾnu"
    assert "morno" not in patched()

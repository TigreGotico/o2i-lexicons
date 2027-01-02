"""The pt-BR exception file opens the stressed vowel of stem-stressed verb forms (Cunha & Cintra pp. 430-434)."""
import functools
import json
import sys
from pathlib import Path

import pytest

import orthography2ipa as o2i

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402
import lexicon_build as lb  # noqa: E402
import pt_br_verb_forms as pvf  # noqa: E402
import word_rows  # noqa: E402

INPUT = ROOT / "sources" / "pt-BR" / "verb_forms.tsv"
PACKAGED = ROOT / "o2i_lexicons" / "data" / "pt-BR"
PATCHES = ROOT / "o2i_lexicons" / "data" / "patches" / "pt-BR"
LEXICON = (Path.home() / ".cache/huggingface/hub/datasets--TigreGotico--portuguese-unified-pronunciation-lexicon"
           / "snapshots" / pvf.REVISION / "portuguese_pronunciation_lexicon.jsonl")

#: The rules read these close. Each reading is the rules output with only the stressed vowel open.
OPENED = {
    "pesam": "ˈpɛzɐ̃w̃", "reza": "ˈʁɛzɐ", "nega": "ˈnɛɡɐ", "conserta": "kõˈsɛɾtɐ",
    "jogam": "ˈʒɔɡɐ̃w̃", "voltam": "ˈvɔwtɐ̃w̃", "toca": "ˈtɔkɐ", "move": "ˈmɔvi",
    "serve": "ˈsɛɾvi", "dorme": "ˈdɔɾmi", "pede": "ˈpɛd͡ʒi", "esquece": "isˈkɛsi",
    "resolve": "ʁeˈzɔwvi", "envolve": "ĩˈvɔwvi", "molha": "ˈmɔʎɐ", "corta": "ˈkɔɾtɐ",
    "soletra": "soˈlɛtɾɐ", "soletram": "soˈlɛtɾɐ̃w̃", "informa": "ĩˈfɔɾmɐ", "informe": "ĩˈfɔɾmi",
    "importa": "ĩˈpɔɾtɐ", "concordo": "kõˈkɔɾdu", "moro": "ˈmɔɾu", "superam": "suˈpɛɾɐ̃w̃",
    "considere": "kõsiˈdɛɾi", "desconsidere": "deskõsiˈdɛɾi", "reserve": "ʁeˈzɛɾvi", "decore": "deˈkɔɾi",
    "sugerem": "suˈʒɛɾẽj̃", "divergem": "d͡ʒiˈvɛɾʒẽj̃", "ingere": "ĩˈʒɛɾi", "sofrem": "ˈsɔfɾẽj̃",
    "fortalece": "foɾtaˈlɛsi", "enfraquecem": "ĩfɾaˈkɛsẽj̃", "levam": "ˈlɛvɐ̃w̃", "levo": "ˈlɛvu",
    "foge": "ˈfɔʒi", "fogem": "ˈfɔʒẽj̃", "sacode": "saˈkɔd͡ʒi", "cospe": "ˈkɔspi", "acodem": "aˈkɔdẽj̃",
    "choca": "ˈʃɔkɐ",
}
#: The words of the lists above that the rules alone read open, so the file holds no row of them.
RULES_READ = ["pede"]
#: A word of the defect list with no verb-form row, whose reading a word row gives.
WORD_ROWS = {"pesa": "ˈpɛzɐ"}
#: A word of the defect list with no row, and why.
NO_ROW = {
    "olha": "a pt-PT headword of the unified lexicon reads it close",
    "solta": "a pt-PT headword of the unified lexicon reads it close",
}
#: Forms of the first, second and third conjugations that the pages leave close or do not decide.
CLOSE_CONTROLS = ("fecha fecho chega deseja espelha toma rema ordena funciona come teme passeia voa perdoa "
                  "encontra tenta conta devo deva bebo movo corro roubo cheira").split()
#: Words with a homograph of another height.
HOMOGRAPH_CONTROLS = ("gosto peso seca secas cerca gelo troco jogo almoço começo acordo apoio colher forma "
                      "assessora assessoras monitora monitoras "
                      "espessa espessas lesa lesas enferma enfermas transbordo desforro").split()
#: The feminine of an adjective whose row in the lexicon is open keeps its row (choco, choca).
FEMININE_ROWS = "chocas externa externas".split()

RULES = pvf.rules_engine()
FORMS_OF = lambda word: [r for r in INPUT.read_text(encoding="utf-8").splitlines()[1:] if r.startswith(word + "\t")]  # noqa: E731


def packaged():
    return o2i.packaged_lexicon("pt-BR", patches=True)


@functools.cache
def with_lexicon():
    return o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon=packaged()))


@functools.cache
def input_rows():
    return bl.read_verb_forms(INPUT)


def read(word):
    """The reading of *word* with the packaged lexicon and the rules."""
    return with_lexicon().transcribe(word)


def test_the_defect_words_read_open():
    assert {w: read(w) for w in OPENED} == OPENED


@pytest.mark.parametrize("word", [w for w in OPENED if w not in RULES_READ])
def test_the_rules_alone_read_the_defect_words_close(word):
    assert RULES.transcribe(word) != OPENED[word]


def test_the_words_that_the_rules_read_have_no_row():
    opened = {w: OPENED[w] for w in RULES_READ}
    assert {w: RULES.transcribe(w) for w in opened} == opened
    assert [w for w in opened if FORMS_OF(w)] == []


def test_a_defect_word_with_a_word_row_reads_open():
    rows = word_rows.read_rows(INPUT.with_name("word_rows.tsv"))
    assert {w: rows[w][0] for w in WORD_ROWS} == WORD_ROWS
    assert {w: read(w) for w in WORD_ROWS} == WORD_ROWS
    assert [w for w in WORD_ROWS if FORMS_OF(w)] == []


@pytest.mark.parametrize("word, reason", NO_ROW.items())
def test_a_defect_word_without_a_row_keeps_the_rules_reading(word, reason):
    assert FORMS_OF(word) == [] and word not in packaged()
    assert read(word) == RULES.transcribe(word)


@pytest.mark.parametrize("word", CLOSE_CONTROLS + HOMOGRAPH_CONTROLS)
def test_a_control_word_has_no_verb_form_row(word):
    assert FORMS_OF(word) == []
    assert word not in input_rows()


@pytest.mark.parametrize("word", CLOSE_CONTROLS)
def test_a_close_control_keeps_the_close_reading(word):
    assert read(word) == RULES.transcribe(word)


def test_the_input_is_the_generator_output(tmp_path):
    verbs = frozenset(pvf.read_list(pvf.VERBS))
    own = {line.split("\t")[0] for line in INPUT.read_text(encoding="utf-8").splitlines()[1:]}
    held = pvf.held_words()
    assert not own & held
    rows, left = pvf.generate(verbs, pvf.known_verbs(verbs), {r[0] for r in pvf.read_homographs(pvf.HOMOGRAPHS)},
                           frozenset(pvf.read_list(pvf.SOURCES / "bifonia_homographs.txt")), held,
                           frozenset(pvf.read_list(pvf.WITHHELD)))
    pvf.write_tsv(tmp_path / "verb_forms.tsv", pvf.HEADER, rows)
    assert (tmp_path / "verb_forms.tsv").read_text(encoding="utf-8") == INPUT.read_text(encoding="utf-8")
    pvf.write_tsv(tmp_path / "excluded.tsv", pvf.EXCLUDED_HEADER, pvf.excluded_rows(left, pvf.read_homographs(pvf.HOMOGRAPHS)))
    assert (tmp_path / "excluded.tsv").read_text(encoding="utf-8") == pvf.EXCLUDED.read_text(encoding="utf-8")


def test_a_verb_that_leaves_the_list_takes_its_rows_with_it():
    verbs = frozenset(pvf.read_list(pvf.VERBS))
    others = frozenset(pvf.read_list(pvf.WITHHELD))
    held = pvf.held_words()
    args = ({r[0] for r in pvf.read_homographs(pvf.HOMOGRAPHS)}, frozenset(pvf.read_list(pvf.SOURCES / "bifonia_homographs.txt")),
            held, others)
    rows, _ = pvf.generate(verbs, pvf.known_verbs(verbs), *args)
    fewer, _ = pvf.generate(verbs - {"dormir"}, pvf.known_verbs(verbs - {"dormir"}), *args)
    gone = {r[0] for r in rows} - {r[0] for r in fewer}
    assert {"dorme", "dormem", "dormes"} <= gone
    assert gone == {r[0] for r in rows if r[3] == "dormir"}


@pytest.mark.skipif(not LEXICON.exists(), reason="the unified lexicon is not in the cache")
def test_the_verb_list_and_the_homograph_file_are_the_lexicon_output(tmp_path):
    verbs = pvf.lexicon_verbs(LEXICON)
    assert verbs == pvf.read_list(pvf.VERBS)
    known = pvf.known_verbs(frozenset(verbs))
    assert pvf.dictionary_homographs(LEXICON, frozenset(verbs), known) == pvf.read_homographs(pvf.HOMOGRAPHS)


def test_the_verb_list_names_its_dataset_revision_and_holds_only_infinitives():
    header = pvf.VERBS.read_text(encoding="utf-8").splitlines()[0]
    assert pvf.REVISION in header
    verbs = pvf.read_list(pvf.VERBS)
    assert verbs == sorted(verbs) and all(v[-2:] in ("ar", "er", "ir") for v in verbs)


@pytest.mark.parametrize("verb, forms", [
    ("tocar", {"toco", "tocas", "toca", "tocam", "toque", "toques", "toquem"}),
    ("começar", {"começo", "começas", "começa", "começam", "comece", "comeces", "comecem"}),
    ("conhecer", {"conheço", "conheces", "conhece", "conhecem", "conheça", "conheças", "conheçam"}),
    ("proteger", {"protejo", "proteges", "protege", "protegem", "proteja", "protejas", "protejam"}),
    ("seguir", {"segues", "segue", "seguem"}),
    ("fugir", {"foges", "foge", "fogem"}),
    ("sacudir", {"sacodes", "sacode", "sacodem"}),
    ("passear", {"passeio", "passeias", "passeia", "passeiam", "passeie", "passeies", "passeiem"}),
])
def test_the_forms_of_a_verb_are_spelled_like_its_stem(verb, forms):
    assert pvf.spelled_forms(verb) == forms


@pytest.mark.parametrize("word, verbs, height", [
    ("serve", "servir", "open"), ("serves", "servir", "open"), ("servem", "servir", "open"),
    ("dorme", "dormir", "open"), ("sugere", "sugerir", "open"), ("segue", "seguir", "open"),
    ("gemem", "gemir", None), ("agride", "agredir", None), ("sirvo", "servir", None),
    ("voa", "voar", "close"), ("perdoa", "perdoar", "close"), ("inveja", "invejar", "open"),
    ("vexa", "vexar", "open"), ("fecha", "fechar", "close"), ("move", "mover", "open"),
    ("foge", "fugir", "open"), ("sobem", "subir", "open"), ("consome", "consumir", None), ("some", "sumir", None),
])
def test_the_height_of_a_third_conjugation_form_and_the_exceptions_of_the_first(word, verbs, height):
    assert lb.verb_form_height(word, verbs) == height


def test_every_row_is_the_rules_reading_with_only_the_stressed_vowel_open():
    rows = input_rows()
    assert len(rows) > 4000
    for word, (ipa, _, _) in rows.items():
        plain = RULES.transcribe(word)
        assert len(plain) == len(ipa) and [(a, b) for a, b in zip(plain, ipa) if a != b] in (
            [("e", "ɛ")], [("o", "ɔ")]), word


def test_no_row_has_a_homograph():
    rows = input_rows()
    bifonia = frozenset(pvf.read_list(pvf.SOURCES / "bifonia_homographs.txt"))
    homographs = {r[0] for r in pvf.read_homographs(pvf.HOMOGRAPHS)}
    assert set(rows) & (bifonia | homographs | set(pvf.read_list(pvf.WITHHELD))) == set()
    infinitives = pvf.known_verbs(frozenset(pvf.read_list(pvf.VERBS)))
    assert {w for w, (ipa, _, _) in rows.items() if lb.homograph_reason(w, ipa, bifonia, infinitives)} == set()


@pytest.mark.parametrize("word, verbs", [
    ("foge", ["fugir"]), ("sobem", ["sobar", "subir"]), ("sacodes", ["sacudir"]),
    ("come", ["comer"]),       # cumir is no verb of the class
    ("resume", []),            # resumir keeps its u (p. 436, Observações 3): the form has no o
    ("fuja", []),              # not a form in -es, -e or -em
])
def test_a_form_of_a_verb_like_acudir_names_the_verb_with_u(word, verbs):
    known = frozenset({"fugir", "subir", "sobar", "sacudir", "comer", "resumir"})
    assert lb.rhizotonic_verb_forms(word, known) == verbs


@pytest.mark.parametrize("word, verbs", [
    ("pole", ["polar"]), ("polem", ["polar"]),    # polir has pule, pulem (p. 434)
    ("sortes", []), ("sortem", []),               # sortir has surtes, surtem (p. 434)
    ("dorme", ["dormir"]),
])
def test_a_form_in_o_is_no_form_of_polir_or_sortir(word, verbs):
    known = frozenset({"polar", "polir", "sortir", "dormir"})
    assert lb.rhizotonic_verb_forms(word, known) == verbs


def test_no_row_names_polir_or_sortir():
    rows = [line.split("\t") for line in pvf.ROWS.read_text(encoding="utf-8").splitlines()[1:]]
    assert not {"polir", "sortir"} & {verb for row in rows for verb in row[3].split(",")}
    assert not [row[0] for row in rows if "form of polir:" in row[2] or "form of sortir:" in row[2]]


@pytest.mark.parametrize("word", FEMININE_ROWS)
def test_the_feminine_of_an_adjective_with_an_open_row_keeps_its_row(word):
    rows = {line.split("\t")[0] for line in pvf.ROWS.read_text(encoding="utf-8").splitlines()[1:]}
    assert word in rows


def test_the_rows_of_a_verb_like_acudir_cite_its_pages():
    rows = input_rows()
    assert rows["foge"][1] == SOURCE.format("fugir", "435-436")
    assert rows["sacode"][1] == SOURCE.format("sacudir", "435-436")
    assert "consome" not in rows and "some" not in rows    # a nasal follows: not decided


def test_the_sidecar_counts_the_rows_by_conjugation():
    rows = input_rows()
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    entries = dict(line.split("\t") for line in (PACKAGED / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    assert {w: entries[w] for w in rows} == {w: ipa for w, (ipa, _, _) in rows.items()}
    assert meta["verb_form_rows"]["count"] == len(rows) == sum(meta["verb_form_rows"]["classes"].values())
    assert set(meta["verb_form_rows"]["classes"]) == {"first", "second", "third"}
    assert all(meta["citations"][w] == source for w, (_, source, _) in rows.items())
    assert "--verb-forms verb_forms.tsv" in meta["build_command"]


def write(tmp_path, row):
    path = tmp_path / "verb_forms.tsv"
    path.write_text("word\tipa\tsource\tverbs\n" + row + "\n", encoding="utf-8")
    return path


SOURCE = "stem-stressed form of {}: Cunha & Cintra pp. {}; rule pending in orthography2ipa"


@pytest.mark.parametrize("row, message", [
    (f"fecha\tˈfɛʃɐ\t{SOURCE.format('fechar', '430-432')}\tfechar", "do not give fecha as open"),
    (f"devo\tˈdɛvu\t{SOURCE.format('dever', '432-433')}\tdever", "do not give devo as open"),
    (f"voa\tˈvɔɐ\t{SOURCE.format('voar', '430-432')}\tvoar", "do not give voa as open"),
    (f"leva\tˈlɛvɐ\t{SOURCE.format('levar', '432-433')}\tlevar", "does not fit the verbs"),
    (f"leva\tˈlɛvɐ\tCunha & Cintra p. 431\tlevar", "does not fit the verbs"),
    (f"leva\tˈlɛva\t{SOURCE.format('levar', '430-432')}\tlevar", "not the rules reading"),
    (f"leva\tˈlevɐ\t{SOURCE.format('levar', '430-432')}\tlevar", "not the rules reading"),
    (f"lava\tˈlɛvɐ\t{SOURCE.format('levar', '430-432')}\tlevar", "not a present form of levar"),
])
def test_the_reader_refuses_a_row_that_the_pages_do_not_give(tmp_path, row, message):
    with pytest.raises(SystemExit, match=message):
        bl.read_verb_forms(write(tmp_path, row))


def test_the_reader_refuses_a_word_twice(tmp_path):
    row = f"leva\tˈlɛvɐ\t{SOURCE.format('levar', '430-432')}\tlevar"
    with pytest.raises(SystemExit, match="lists a word twice"):
        bl.read_verb_forms(write(tmp_path, row + "\n" + row))


def test_the_merge_refuses_a_word_that_the_build_emits(tmp_path):
    row = f"abarrota\tabaˈʁɔtɐ\t{SOURCE.format('abarrotar', '430-432')}\tabarrotar"
    with pytest.raises(SystemExit, match="already emits 1"):
        bl.merge_verb_forms({"abarrota": "abaˈʁɔtɐ"}, {"citations": {}, "reasons": {}}, write(tmp_path, row))
    with pytest.raises(SystemExit, match="already emits 1"):
        bl.merge_verb_forms({}, {"citations": {}, "reasons": {}}, write(tmp_path, row), frozenset({"abarrota"}))


def test_merge_only_drops_a_row_that_left_the_input(tmp_path):
    lines = INPUT.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("dorme\t")]
    assert len(kept) == len(lines) - 1
    (tmp_path / "verb_forms.tsv").write_text("".join(kept), encoding="utf-8")
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / name).write_bytes((PACKAGED / name).read_bytes())
    (tmp_path / "patch").mkdir()
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / "patch" / name).write_bytes((PATCHES / name).read_bytes())
    bl.rewrite_pt_br_rows(tmp_path, tmp_path / "patch", {"verb_forms": tmp_path / "verb_forms.tsv"})
    entries = dict(line.split("\t") for line in (tmp_path / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((tmp_path / "nilc.meta.json").read_text(encoding="utf-8"))
    assert "dorme" not in entries and "dorme" not in meta["citations"] and "dorme" not in meta["reasons"]
    assert meta["verb_form_rows"]["count"] == len(lines) - 2 and "dorme" not in meta["verb_form_rows"]["rows"]
    assert "dormem" in entries


GRAMMAR = (Path.home() / "Vault" / "TigreGotico" / "Papers" / "Languages" / "Portuguese" / "number-words"
           / "cunha_cintra_nova_gramatica_portugues_contemporaneo_djvu.txt")

#: The forms of medir, pedir, despedir and impedir that Cunha & Cintra p. 434, exception a), give with [ɛ]:
#: the rules reading with only the stressed vowel open.
P434_FORMS = {
    "meço": "ˈmɛsu", "medes": "ˈmɛd͡ʒis", "mede": "ˈmɛd͡ʒi", "medem": "ˈmɛdẽj̃",
    "meça": "ˈmɛsɐ", "meças": "ˈmɛsɐs", "meçam": "ˈmɛsɐ̃w̃",
    "peço": "ˈpɛsu", "pedes": "ˈpɛd͡ʒis", "pede": "ˈpɛd͡ʒi", "pedem": "ˈpɛdẽj̃",
    "peça": "ˈpɛsɐ", "peças": "ˈpɛsɐs", "peçam": "ˈpɛsɐ̃w̃",
    "despeço": "desˈpɛsu", "despedes": "desˈpɛd͡ʒis", "despede": "desˈpɛd͡ʒi",
    "despedem": "desˈpɛdẽj̃", "despeça": "desˈpɛsɐ", "despeças": "desˈpɛsɐs",
    "despeçam": "desˈpɛsɐ̃w̃",
    "impeço": "ĩˈpɛsu", "impedes": "ĩˈpɛd͡ʒis", "impede": "ĩˈpɛd͡ʒi",
    "impedem": "ĩˈpɛdẽj̃", "impeça": "ĩˈpɛsɐ", "impeças": "ĩˈpɛsɐs",
    "impeçam": "ĩˈpɛsɐ̃w̃",
}
def test_the_28_forms_of_p434_read_open_with_the_packaged_lexicon():
    assert len(P434_FORMS) == 28
    assert {w: read(w) for w in P434_FORMS} == P434_FORMS


def test_the_rules_alone_read_the_forms_of_p434_open_so_they_have_no_row():
    assert {w: RULES.transcribe(w) for w in P434_FORMS} == P434_FORMS
    assert [w for w in P434_FORMS if FORMS_OF(w)] == []


#: The forms of the four verbs that p. 452 conjugates by medir and pedir: the rules reading with only
#: the stressed vowel open. desmedir has all seven forms new; the others have the forms in -ço and -ça new.
P452_FORMS = {
    "desmeço": "dezˈmɛsu", "desmedes": "dezˈmɛd͡ʒis", "desmede": "dezˈmɛd͡ʒi", "desmedem": "dezˈmɛdẽj̃",
    "desmeça": "dezˈmɛsɐ", "desmeças": "dezˈmɛsɐs", "desmeçam": "dezˈmɛsɐ̃w̃",
    "expeço": "esˈpɛsu", "expedes": "esˈpɛd͡ʒis", "expede": "esˈpɛd͡ʒi", "expedem": "esˈpɛdẽj̃",
    "expeça": "esˈpɛsɐ", "expeças": "esˈpɛsɐs", "expeçam": "esˈpɛsɐ̃w̃",
    "desimpeço": "dezĩˈpɛsu", "desimpedes": "dezĩˈpɛd͡ʒis", "desimpede": "dezĩˈpɛd͡ʒi",
    "desimpedem": "dezĩˈpɛdẽj̃", "desimpeça": "dezĩˈpɛsɐ", "desimpeças": "dezĩˈpɛsɐs",
    "desimpeçam": "dezĩˈpɛsɐ̃w̃",
    "reexpeço": "ʁeesˈpɛsu", "reexpedes": "ʁeesˈpɛd͡ʒis", "reexpede": "ʁeesˈpɛd͡ʒi",
    "reexpedem": "ʁeesˈpɛdẽj̃", "reexpeça": "ʁeesˈpɛsɐ", "reexpeças": "ʁeesˈpɛsɐs",
    "reexpeçam": "ʁeesˈpɛsɐ̃w̃",
}


def test_the_28_forms_of_the_verbs_of_p452_read_open_with_the_packaged_lexicon():
    assert len(P452_FORMS) == 28
    assert {w: read(w) for w in P452_FORMS} == P452_FORMS


@pytest.mark.parametrize("word", P452_FORMS)
def test_the_rules_alone_read_a_form_of_p452_close(word):
    assert RULES.transcribe(word) == P452_FORMS[word].replace("ɛ", "e")


def test_the_22_new_rows_of_p452_cite_pp_434_and_452():
    new = [w for w in P452_FORMS if w not in ("expedes", "expede", "expedem", "desimpedes", "desimpede", "desimpedem")]
    assert len(new) == 22
    assert all(len(FORMS_OF(w)) == 1 and "Cunha & Cintra pp. 434 and 452;" in FORMS_OF(w)[0] for w in P452_FORMS)


@pytest.mark.parametrize("word", ["sirvo", "sirva", "devo", "deva", "repeço"])
def test_a_form_of_a_verb_that_the_pages_do_not_name_has_no_row(word):
    assert FORMS_OF(word) == []
    assert read(word) == RULES.transcribe(word)


def test_the_exception_has_the_eight_verbs_of_the_pages_and_no_other_verb():
    assert lb.D_STEM_VERBS == {"medir", "pedir", "despedir", "impedir", "desmedir", "expedir", "desimpedir", "reexpedir"}
    heads = frozenset({"reimpedir", "desexpedir", "repedir", "pedir"})
    assert lb.rhizotonic_verb_forms("reimpeço", heads) == []
    assert lb.rhizotonic_verb_forms("repeço", heads) == []
    assert lb.rhizotonic_verb_forms("peço", heads) == ["pedir"]
    assert lb.verb_form_height("reimpeço", "reimpedir") is None
    assert lb.verb_form_height("desexpeço", "desexpedir") is None


def test_verb_form_height_gives_open_in_every_present_form_of_the_eight_verbs():
    for verb, stem in (("medir", "me"), ("pedir", "pe"), ("despedir", "despe"), ("impedir", "impe")):
        for ending in ("ço", "des", "de", "dem", "ça", "ças", "çam"):
            assert lb.verb_form_height(stem + ending, verb) == "open", stem + ending
    for verb, stem in (("desmedir", "desme"), ("expedir", "expe"), ("desimpedir", "desimpe"), ("reexpedir", "reexpe")):
        for ending in ("ço", "des", "de", "dem", "ça", "ças", "çam"):
            assert lb.verb_form_height(stem + ending, verb) == "open", stem + ending
    assert lb.verb_form_height("sirvo", "servir") is None
    assert lb.verb_form_height("sirva", "servir") is None


@pytest.mark.skipif(not GRAMMAR.exists(), reason="the saved text of the grammar is not on this machine")
def test_the_text_of_p434_gives_the_four_verbs_and_their_forms():
    text = " ".join(GRAMMAR.read_text(encoding="utf-8").split())
    assert "os verbos medir y pedir, despedir e impedir" in text
    assert "meço , medes, mede , medem ; meça, meças , meça, meçam" in text
    assert "peço , pedes, pede, pedem, peça, peças, peça, peçam" in text


@pytest.mark.skipif(not GRAMMAR.exists(), reason="the saved text of the grammar is not on this machine")
def test_the_text_of_p452_conjugates_desmedir_expedir_desimpedir_and_reexpedir_by_the_models():
    text = " ".join(GRAMMAR.read_text(encoding="utf-8").split())
    assert "Por medir conjuga-se desmedir." in text
    assert "Conjugam-se por pedir , embora dele não sejam derivados, os verbos despedi r, expedir e impedir" in text
    assert "desimpedir , reexpedir , etc." in text

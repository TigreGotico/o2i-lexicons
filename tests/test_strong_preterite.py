"""The strong-preterite forms get an open stressed ⟨e⟩ in pt-BR (Cunha & Cintra pp. 84 and 87)."""
import json
import sys
from pathlib import Path

import pytest

import orthography2ipa as o2i

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402
import strong_preterite_rows as spr  # noqa: E402

PACKAGED = ROOT / "o2i_lexicons" / "data" / "pt-BR"
INPUT = ROOT / "sources" / "pt-BR" / "strong_preterite.tsv"
PAPERS = Path.home() / "Vault" / "TigreGotico" / "Papers" / "Languages" / "Portuguese" / "number-words"
GRAMMAR = PAPERS / "cunha_cintra_nova_gramatica_portugues_contemporaneo_djvu.txt"

# Forms with an open ⟨e⟩. The file holds a row only for those that the rules read close (mantiveram mɐ̃t͡ʃiˈveɾɐ̃w̃).
ROWS = {
    "pudesse": "puˈdɛsi",
    "der": "ˈdɛɾ",
    "mantiveram": "mɐ̃t͡ʃiˈvɛɾɐ̃w̃",
    "fizeste": "fiˈzɛst͡ʃi",
    "disseram": "d͡ʒiˈsɛɾɐ̃w̃",
    "vieram": "viˈɛɾɐ̃w̃",
    "puseram": "puˈzɛɾɐ̃w̃",
    "propuserem": "pɾopuˈzɛɾẽj̃",
    "desfizesse": "desfiˈzɛsi",
    "trouxessem": "tɾowˈsɛsẽj̃",
    "soubermos": "sowˈbɛɾmus",
}
# ser and ir have no row. The rules read fora, which is also the adverb, with the open vowel.
CLOSE_CONTROLS = {"fosse": "ˈfosi", "fora": "ˈfɔɾɐ", "for": "ˈfoɾ", "foram": "ˈfoɾɐ̃w̃"}
# The forms in -emos stay close in Brazil (Cunha & Cintra p. 85, obs. 1.ª: the vowels before m and n are semifechadas): no row. A written accent needs no row.
NO_ROW = ("fizemos", "tivemos", "pudemos", "tivéssemos", "pusemos")
# A contraction or a dictionary headword with a close vowel keeps the form out.
HOMOGRAPHS = ("desse", "desses", "deste", "destes")


def packaged():
    return o2i.packaged_lexicon("pt-BR", patches=True)


def test_the_strong_preterite_forms_get_the_open_vowel():
    engine = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon=packaged()))
    assert {w: engine.transcribe(w) for w in ROWS} == ROWS


def test_a_row_is_the_rules_reading_with_only_the_stressed_e_open():
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    for word, ipa in bl.read_strong_preterite(INPUT).items():
        reading = rules.transcribe(word)
        assert ipa[0].replace("ɛ", "e") == reading and ipa[0].count("ɛ") == 1, word


def test_ser_and_ir_keep_the_close_vowel_and_the_other_forms_have_no_row():
    lexicon = packaged()
    rows = bl.read_strong_preterite(INPUT)
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    assert {w: lexicon.get(w) for w in CLOSE_CONTROLS} == {w: None for w in CLOSE_CONTROLS}
    assert {w: rules.transcribe(w) for w in CLOSE_CONTROLS} == CLOSE_CONTROLS
    assert [w for w in (*CLOSE_CONTROLS, *NO_ROW, *HOMOGRAPHS) if w in rows] == []
    assert not [w for w in rows if w.endswith("emos")]


def test_the_homograph_files_name_the_close_reading_that_keeps_a_form_out():
    rows = [line.split("\t") for line in
            (ROOT / "sources" / "pt-BR" / "strong_preterite_homographs.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    assert {(r[0], r[4]) for r in rows} == {("desse", "ˈdesi"), ("deste", "ˈdesti")}


def test_the_rows_are_the_output_of_the_generator():
    homographs = {r[0] for r in spr.orows.read_rows(spr.lect_dir("pt-BR") / "strong_preterite_homographs.tsv")}
    made, left = spr.generate("pt-BR", homographs, frozenset(spr.orows.read_list(spr.orows.SOURCES / "bifonia_homographs.txt")),
                              spr.infinitives_of("pt-BR"), spr.held_words("pt-BR"))
    assert [list(r) for r in made] == spr.orows.read_rows(INPUT)
    assert not {"der", "deres", "dermos", "derem"} & set(left.get("a form in -emos", ()))


def test_pt_pt_needs_no_row_because_its_rules_read_the_forms_open_already():
    """Only the contractions desse, desses, deste and destes reach a row without the homograph evidence."""
    rules = o2i.G2P("pt-PT", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    assert {w: rules.transcribe(w) for w in ("pudesse", "mantiveram", "fizeste", "disseram")} == {
        "pudesse": "puˈdɛsɨ", "mantiveram": "mɐ̃tiˈvɛɾɐ̃w̃", "fizeste": "fiˈzɛʃtɨ", "disseram": "diˈsɛɾɐ̃w̃"}
    made, _ = spr.generate("pt-PT", set(), frozenset(spr.orows.read_list(spr.orows.SOURCES / "bifonia_homographs.txt")),
                           spr.infinitives_of("pt-PT"), frozenset())
    assert sorted(r[0] for r in made) == ["desse", "desses", "deste", "destes"]
    stems = spr.verbs_of("pt-PT").values()
    assert [f for f in spr.candidate_forms("pt-PT") if any(f == stem + "er" for stem in stems)] == []


@pytest.mark.parametrize("row, message", [
    ("pudesse\tpuˈdesi\tSRC\tpoder", "is not the rules reading"),
    ("pudesse\tpuˈdɛsi\tSRC\tdar", "is not a form of dar"),
    ("pudemos\tpuˈdɛmus\tSRC\tpoder", "is not a form"),
    ("fosse\tˈfɔsi\tSRC\tser", "is not a form"),
    ("pudesse\tpuˈdɛsi\tCunha & Cintra\tpoder", "with the source"),
])
def test_the_reader_refuses_a_row_that_is_not_a_strong_preterite_form(tmp_path, row, message):
    path = tmp_path / "strong_preterite.tsv"
    path.write_text("word\tipa\tsource\tverbs\n" + row.replace("SRC", spr.SOURCE.format(verb="poder")) + "\n",
                    encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        bl.read_strong_preterite(path)


def test_the_sidecar_lists_the_rows_with_their_source():
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    rows = bl.read_strong_preterite(INPUT)
    assert meta["strong_preterite_rows"]["count"] == len(rows)
    assert set(meta["strong_preterite_rows"]["rows"]) == set(rows)
    assert meta["citations"]["mantiveram"] == ("strong preterite of manter: inferred from the accent of the same tense; "
                                               "Cunha & Cintra pp. 84 and 87")
    assert meta["reasons"]["mantiveram"] == "irregular"


def test_the_grammar_pages_print_the_accents_that_the_rows_infer():
    """The rule of p. 84 and the rule of p. 87 are in the saved text of the grammar (the file is outside the repo)."""
    if not GRAMMAR.exists():
        pytest.skip("the saved text of Cunha & Cintra is not on this machine")
    text = GRAMMAR.read_text(encoding="utf-8")
    assert "límpido, louvaríamos, público, úmbrico; lâmina, lâmpada, devêssemos, lêmures," in text
    assert "português-padrão do Brasil, sempre semifechadas (em geral nasalizadas)" in text
    assert "a forma demos pronuncia-se com e" in text
    assert "escrevêsseis, faríeis, férteis, fósseis, fôsseis, imóveis, jóquei, pênseis, pusésseis, \nquisésseis" in text

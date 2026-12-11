"""The pt-PT removal list: words that the Infopédia build emits and the lexicon must not hold."""
import json
import shutil
import sys
from pathlib import Path

import pytest

from orthography2ipa import G2P, Pipeline, packaged_lexicon

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402
import lexicon_build as lb  # noqa: E402

LIST = ROOT / "sources" / "pt-PT" / "removed_rows.tsv"
PACKAGED = ROOT / "o2i_lexicons" / "data" / "pt-PT"

# Priberam prints |güei| or |güê| for these words and the rows state [ɡw].
KEPT = {
    "fangueiro": "fɐ̃ˈɡwejɾu", "fangueirada": "fɐ̃ɡwejˈɾadɐ", "augueiro": "awˈɡwejɾu",
    "algueta": "aɫˈɡwetɐ", "guianense": "ɡwiɐˈnẽsɨ", "guianês": "ɡwiɐˈneʃ", "guelfo": "ˈɡwɛɫfu",
    "augueira": "awˈɡwejɾɐ", "bangué": "bɐ̃ˈɡwɛ",
    # three rows of the same class that stay
    "aquicultura": "ɐkwikuɫˈtuɾɐ", "consanguinidade": "kõsɐ̃ɡwiniˈdadɨ", "sequela": "sɨˈkwɛlɐ",
}
READINGS = {"enquete": "ẽˈkɛtɨ", "enquetes": "ẽˈkɛtɨʃ", "fragueiro": "fɾɐˈɡejɾu", "fangueiro": "fɐ̃ˈɡwejɾu"}


def packaged_entries():
    return dict(line.split("\t") for line in (PACKAGED / "infopedia.tsv").read_text(encoding="utf-8").splitlines())


def test_the_list_holds_enquete_and_fragueiro_with_a_reason_each():
    assert list(bl.read_pt_pt_removed(LIST)) == ["enquete", "fragueiro"]
    assert all("Priberam" in reason for reason in bl.read_pt_pt_removed(LIST).values())


def test_neither_word_has_a_pt_pt_row():
    entries = packaged_entries()
    meta = json.loads((PACKAGED / "infopedia.meta.json").read_text(encoding="utf-8"))
    assert {w: entries.get(w) for w in ("enquete", "fragueiro")} == {"enquete": None, "fragueiro": None}
    for field in ("citations", "reasons", "lexical_classes"):
        assert {"enquete", "fragueiro"} & meta[field].keys() == set()
    assert set(meta["removed_rows"]) == {"enquete", "fragueiro"}


def test_the_rows_of_the_same_class_that_Priberam_or_the_dataset_supports_stay():
    entries = packaged_entries()
    assert {w: entries.get(w) for w in KEPT} == KEPT


def test_the_packaged_lexicon_gives_the_rules_reading():
    engine = G2P("pt-PT", expose_ambiguous_endings=False,
                 pipeline=Pipeline(lexicon=packaged_lexicon("pt-PT", patches=True)))
    assert {w: engine.transcribe(w) for w in READINGS} == READINGS


def test_the_rules_alone_read_the_two_words_as_Priberam_implies():
    engine = G2P("pt-PT", expose_ambiguous_endings=False, pipeline=Pipeline(lexicon={}))
    assert engine.transcribe("enquete") == "ẽˈkɛtɨ"
    assert engine.transcribe("fragueiro") == "fɾɐˈɡejɾu"


def test_the_build_screens_name_the_two_words():
    assert "fragueiro" in lb.HOMOGRAPHS["pt-PT"]
    assert "enquete" in lb.KNOWN_SOURCE_DEFECTS["pt-PT"]


def test_the_merge_removes_the_words_and_a_second_run_changes_nothing(tmp_path):
    shutil.copytree(PACKAGED, tmp_path / "pt-PT")
    out = tmp_path / "pt-PT"
    # start from the file as it was before the removal
    entries = packaged_entries() | {"enquete": "ẽˈkwɛtɨ", "fragueiro": "fɾɐˈɡwejɾu"}
    meta = json.loads((out / "infopedia.meta.json").read_text(encoding="utf-8"))
    for field in ("citations", "reasons"):
        meta[field] |= {"enquete": "x", "fragueiro": "x"}
    meta["lexical_classes"] |= {"enquete": {}, "fragueiro": {}}
    lb.write_lexicon(out, "infopedia", entries, meta)
    bl.rewrite_pt_pt_removed(out, LIST)
    first = {p.name: p.read_bytes() for p in out.iterdir()}
    assert first["infopedia.tsv"] == (PACKAGED / "infopedia.tsv").read_bytes()
    bl.rewrite_pt_pt_removed(out, LIST)
    assert {p.name: p.read_bytes() for p in out.iterdir()} == first


def test_a_removal_list_may_not_name_a_row_of_the_input_file(tmp_path):
    clash = tmp_path / "removed.tsv"
    clash.write_text("word\treason\nabioto\tx\n", encoding="utf-8")
    meta = json.loads((PACKAGED / "infopedia.meta.json").read_text(encoding="utf-8"))
    with pytest.raises(SystemExit, match="abioto"):
        bl.remove_pt_pt_rows({}, meta, clash)

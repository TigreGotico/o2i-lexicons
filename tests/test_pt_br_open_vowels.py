"""The pt-BR exception file gives an open stressed vowel to words whose sources agree on it."""
import json
import sys
from pathlib import Path

import pytest

import orthography2ipa as o2i

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402

INPUT = ROOT / "sources" / "pt-BR" / "open_vowels.tsv"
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
# bolo and medo read close in the rules; medo has two VOLP entries with two heights.
CLOSE_CONTROLS = ("bolo", "medo")


def patched():
    return o2i.packaged_lexicon("pt-BR", patches=True)


def test_open_vowel_words_get_the_sourced_reading():
    lexicon = patched()
    assert {w: lexicon.get(w) for w in OPEN} == OPEN


def test_the_rows_are_exceptions_with_the_class_citation_and_their_own_evidence():
    exceptions = o2i.packaged_lexicon("pt-BR")
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    assert {w: exceptions.get(w) for w in OPEN} == OPEN
    assert meta["citations"]["hora"] == "Cunha & Cintra p. 40; orthography2ipa#1824"
    assert meta["reasons"]["hora"] == "irregular"
    assert meta["open_vowel_rows"]["rows"]["hora"] == "Michaelis, NILC, VOLP unmarked"
    assert not set(bl.read_open_vowels(INPUT)) & set(packaged_rows(PATCHES))


def test_words_with_a_close_or_mixed_height_have_no_open_row():
    lexicon = patched()
    assert {w: lexicon.get(w) for w in CLOSE_CONTROLS} == {"bolo": None, "medo": None}


def packaged_rows(directory=PACKAGED):
    text = (directory / "nilc.tsv").read_text(encoding="utf-8")
    return dict(line.split("\t") for line in text.splitlines())


def test_packaged_exceptions_are_the_build_rows_plus_the_input(tmp_path):
    entries = packaged_rows()
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    rows = bl.read_open_vowels(INPUT)
    assert len(rows) == 229
    assert {w: entries[w] for w in rows} == {w: ipa for w, (ipa, _) in rows.items()}
    assert {w: entries[w] for w in OPEN} == OPEN
    bl.without_open_vowels(entries, meta)
    assert len(entries) == 70  # the rows that the build makes by itself
    bl.merge_open_vowels(entries, meta, INPUT, frozenset(packaged_rows(PATCHES)))
    bl.lb.write_lexicon(tmp_path, "nilc", entries, meta)
    for name in ("nilc.tsv", "nilc.meta.json"):
        assert (tmp_path / name).read_bytes() == (PACKAGED / name).read_bytes()
    assert meta["open_vowel_rows"]["count"] == 229
    assert "--open-vowels open_vowels.tsv" in meta["build_command"]


def test_merge_refuses_a_word_that_the_build_emits():
    with pytest.raises(SystemExit, match="already emits 1"):
        bl.merge_open_vowels({"hora": "ˈoɾɐ"}, {"citations": {}, "reasons": {}}, INPUT)


def test_input_refuses_a_duplicate_word(tmp_path):
    path = tmp_path / "open_vowels.tsv"
    path.write_text("word\tipa\tsources\nhora\tˈɔɾɐ\tMichaelis, NILC\nhora\tˈɔɾɐ\tMichaelis, NILC\n",
                    encoding="utf-8")
    with pytest.raises(SystemExit, match="lists a word twice"):
        bl.read_open_vowels(path)


def test_merge_only_drops_a_row_that_left_the_input(tmp_path):
    lines = INPUT.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("hora\t")]
    assert len(kept) == len(lines) - 1
    (tmp_path / "open_vowels.tsv").write_text("".join(kept), encoding="utf-8")
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / name).write_bytes((PACKAGED / name).read_bytes())
    bl.rewrite_open_vowels(tmp_path, PATCHES, tmp_path / "open_vowels.tsv")
    entries = dict(line.split("\t") for line in (tmp_path / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((tmp_path / "nilc.meta.json").read_text(encoding="utf-8"))
    assert len(entries) == 70 + 228
    assert "hora" not in entries and "hora" not in meta["citations"] and "hora" not in meta["reasons"]
    assert meta["open_vowel_rows"]["count"] == 228 and "hora" not in meta["open_vowel_rows"]["rows"]


def test_merge_refuses_a_word_that_the_patch_file_holds():
    with pytest.raises(SystemExit, match="already emits 1"):
        bl.merge_open_vowels({}, {"citations": {}, "reasons": {}}, INPUT, frozenset({"hora"}))

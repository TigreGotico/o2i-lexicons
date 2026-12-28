"""The rows of ``sources/<code>/word_rows.tsv`` are in the packaged exception file."""
import json
import shutil
import sys
from pathlib import Path

import pytest

import o2i_lexicons
from o2i_lexicons.schema import EVERY_WORD

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import lexicon_build as lb  # noqa: E402
import word_rows as wr  # noqa: E402

CODES = sorted(p.parent.name for p in (ROOT / "sources").glob("*/word_rows.tsv"))


@pytest.mark.parametrize("code", CODES)
def test_each_row_is_packaged_with_its_source(code):
    rows = wr.read_rows(ROOT / "sources" / code / "word_rows.tsv")
    entries, meta = wr.read_entries(o2i_lexicons.tsv_path(code)), o2i_lexicons.load_meta(code)
    assert {w: entries.get(w) for w in rows} == {w: r[0] for w, r in rows.items()}
    citations = meta["citations"]
    assert {w: citations.get(w, citations.get(EVERY_WORD)) for w in rows} == {w: r[2] for w, r in rows.items()}
    assert not set(rows) & set(wr.read_entries(o2i_lexicons.patch_tsv_path(code)))


@pytest.mark.parametrize("code, word, ipa", [
    ("en-GB", "olivia", "əˈlɪviə"),
    ("it-IT", "america", "aˈmɛrika"),
    ("nl-NL", "minister-president", "ˈminɪstəɹpreizidɛnt"),
    ("pt-PT", "procuro", "pɾɔˈkuɾu"),
])
def test_a_reading_that_no_dictionary_build_gives(code, word, ipa):
    assert wr.read_entries(o2i_lexicons.tsv_path(code))[word] == ipa


@pytest.fixture
def package(tmp_path, monkeypatch):
    """A copy of the packaged nl-NL files that a test can write."""
    paths = {}
    for name in ("tsv_path", "patch_tsv_path"):
        source = getattr(o2i_lexicons, name)("nl-NL")
        paths[name] = tmp_path / name / source.name
        shutil.copytree(source.parent, paths[name].parent)
        monkeypatch.setattr(o2i_lexicons, name, lambda code, p=paths[name]: p)
    for name, tsv in (("load_meta", "tsv_path"), ("load_patch_meta", "patch_tsv_path")):
        path = paths[tsv].with_suffix(".meta.json")
        monkeypatch.setattr(o2i_lexicons, name, lambda code, p=path: json.loads(p.read_text(encoding="utf-8")))
    return tmp_path


def text(folder):
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_a_second_merge_changes_nothing_and_a_row_that_left_the_input_leaves_the_file(package):
    rows = wr.read_rows(ROOT / "sources" / "nl-NL" / "word_rows.tsv")
    wr.merge("nl-NL", rows)
    once = text(package)
    wr.merge("nl-NL", rows)
    assert text(package) == once
    gone = next(iter(rows))
    wr.merge("nl-NL", {w: r for w, r in rows.items() if w != gone})
    assert gone not in wr.read_entries(o2i_lexicons.tsv_path("nl-NL"))


def test_a_homograph_is_refused(package, monkeypatch):
    monkeypatch.setitem(lb.HOMOGRAPHS, "nl-NL", {"regent": "two senses"})
    with pytest.raises(SystemExit, match="homographs"):
        wr.merge("nl-NL", {"regent": ("ˈreiɣənt", "irregular", "a source")})


@pytest.mark.parametrize("line", ["b\tb\tirregular\t", "b\tb\tno_such_reason\tx", "a\ta\tirregular\tx\na\ta\tirregular\tx"])
def test_a_bad_row_file_is_refused(tmp_path, line):
    path = tmp_path / "word_rows.tsv"
    path.write_text("\t".join(wr.HEADER) + "\n" + line + "\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        wr.read_rows(path)


def test_a_word_that_is_also_a_field_name_leaves_the_field():
    meta = {"reasons": {"licence": "irregular"}, "wikipron_rows": {"licence": "CC-BY-SA-4.0", "words": ["licence"]}}
    wr.forget(meta, "licence")
    assert meta == {"reasons": {}, "wikipron_rows": {"licence": "CC-BY-SA-4.0", "words": []}}

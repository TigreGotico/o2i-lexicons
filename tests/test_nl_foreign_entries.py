"""The sourced Dutch foreign-word rows and their reproducible build."""
import json
import sys
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

EXPECTED = {"fraîche": "frɛʃ", "jørgen": "jœrən"}


@pytest.mark.xfail(strict=True, reason="TigreGotico/o2i-lexicons#153")
def test_the_build_writes_the_two_sourced_rows(tmp_path):
    script = ROOT / "scripts" / "build_nl_foreign_entries.py"
    assert script.is_file(), "the nl-NL build script is missing"

    import build_nl_foreign_entries as build

    build.build(tmp_path)
    exception = tmp_path / "nl-NL" / "wiktionary.tsv"
    patch = tmp_path / "patches" / "nl-NL" / "wiktionary.tsv"
    assert exception.read_text(encoding="utf-8") == (
        "fraîche\tfrɛʃ\njørgen\tjœrən\n"
    )
    assert patch.read_text(encoding="utf-8") == ""

    meta = json.loads((tmp_path / "nl-NL" / "wiktionary.meta.json").read_text(encoding="utf-8"))
    assert meta["kind"] == "exception"
    assert meta["code"] == "nl-NL"
    assert meta["source"] == "wiktionary"
    assert meta["tier"] == "crowd-scraped"
    assert meta["licence"] == "CC-BY-SA-4.0"
    assert meta["stress"] == "rules"
    assert meta["reasons"] == {"fraîche": "loanword", "jørgen": "proper_noun"}
    assert set(meta["citations"]) == set(EXPECTED)
    assert set(meta["reading_scope"]) == set(EXPECTED)
    assert "https://en.wiktionary.org/wiki/J%C3%B8rgen" in meta["citations"]["jørgen"]
    assert "https://nl.wiktionary.org/wiki/cr%C3%A8me_fra%C3%AEche" in meta["citations"]["fraîche"]


@pytest.mark.xfail(strict=True, reason="TigreGotico/o2i-lexicons#153")
def test_the_packaged_lexicon_reads_the_two_words_without_a_warning():
    from orthography2ipa import G2P, Pipeline, packaged_lexicon

    g2p = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL")))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert g2p.transcribe("Jørgen") == "ˈjœrən"
        assert g2p.transcribe("crème fraîche").endswith("ˈfrɛʃ")

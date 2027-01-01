"""The prune check finds the entries that the rules alone now get right."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import orthography2ipa  # noqa: E402
import orthography2ipa.version  # noqa: E402

import prune_check  # noqa: E402

STRESS = "ˈˌ"


def board_like_normalize(ipa, strip_stress, broad, extra_strip=""):
    return "".join(c for c in ipa if c not in STRESS) if strip_stress else ipa


BENCH = SimpleNamespace(normalize=board_like_normalize, _prosody_marks=lambda code: "")


def test_an_entry_the_rules_reach_is_stale():
    # English ⟨cat⟩ is /kæt/; ⟨mainwaring⟩ is /ˈmænəɹɪŋ/, which no letter-by-letter
    # reading gives.
    entries = {"cat": "kæt", "mainwaring": "ˈmænəɹɪŋ"}
    assert prune_check.stale_entries("en-GB", entries, BENCH, "rules") == ["cat"]


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_a_process_wide_lexicon_does_not_reach_the_check(tmp_path):
    # A plain engine reads mainwaring from this lexicon, so the entry would pass
    # as stale. The check reads the rules alone.
    entries = {"mainwaring": "ˈmænəɹɪŋ"}
    source = tmp_path / "en-GB.tsv"
    source.write_text("mainwaring\tˈmænəɹɪŋ\n", encoding="utf-8")
    orthography2ipa.register_lexicon("en-GB", str(source))
    try:
        assert orthography2ipa.G2P("en-GB").transcribe_word("mainwaring") == entries["mainwaring"]
        assert prune_check.stale_entries("en-GB", entries, BENCH, "rules") == []
    finally:
        orthography2ipa.clear_lexicons()


def test_a_pruned_word_leaves_every_record_of_the_sidecar():
    meta = {
        "reasons": {"gel": "open", "bege": "open", "hotel": "final"},
        "reason_basis": {"open": "a", "final": "b"},
        "wiktionary_readings": ["bege", "gel"],
        "gaps": {"gel": "o2i#1", "bege": "o2i#2", "hotel": "o2i#3"},
        "lexical_classes": {"gel": {"class": "x"}, "bege": {"class": "y"}},
    }
    prune_check.forget(meta, ["gel", "hotel"])
    assert meta == {
        "reasons": {"bege": "open"},
        "reason_basis": {"open": "a"},
        "wiktionary_readings": ["bege"],
        "gaps": {"bege": "o2i#2"},
        "lexical_classes": {"bege": {"class": "y"}},
    }


def test_a_sidecar_without_mined_words_needs_no_such_field():
    meta = {"reasons": {"sal": "x"}, "reason_basis": {}}
    prune_check.forget(meta, ["sal"])
    assert meta == {"reasons": {}, "reason_basis": {}}


def write_file(root, code, body, meta):
    root.mkdir(parents=True, exist_ok=True)
    (root / "wikipron.tsv").write_text(body, encoding="utf-8")
    (root / "wikipron.meta.json").write_text(json.dumps(meta), encoding="utf-8")


@pytest.fixture
def packaged(tmp_path, monkeypatch):
    """An en-GB exception file and patch file under a temporary data tree."""
    import o2i_lexicons
    monkeypatch.setattr(o2i_lexicons, "DATA_DIR", tmp_path)
    monkeypatch.setattr(prune_check.o2i_harness, "load_benchmark", lambda cache: BENCH)

    def make(exceptions, patches, code="en-GB", stress="rules", patch_meta=None, exception_meta=None):
        write_file(tmp_path / code, code, "".join(f"{w}\t{i}\n" for w, i in exceptions.items()),
                   {**SIDECAR, "kind": "exception", "code": code, "stress": stress,
                    "reasons": dict.fromkeys(exceptions, "unclassified"),
                    "citations": dict.fromkeys(exceptions, "a cited source"),
                    **(exception_meta or {})})
        write_file(tmp_path / "patches" / code, code,
                   "".join(f"{w}\t{i}\n" for w, i in patches.items()),
                   {**SIDECAR, "kind": "patch", "code": code, "stress": stress,
                    "reasons": dict.fromkeys(patches, "unclassified"),
                    "gaps": dict.fromkeys(patches, "lead: x"), **(patch_meta or {})})
        return tmp_path
    return make


#: The fields of a valid en-GB sidecar that a prune leaves as they are.
SIDECAR = {"code": "en-GB", "source": "wikipron", "source_url": "https://example.org/en.tsv",
           "tier": "crowd-scraped", "licence": "CC-BY-SA-4.0",
           "build_command": "python scripts/build_lexicon.py en-GB", "o2i_version": "1.0.0",
           "stress": "rules", "reason_basis": {}}


def test_write_prunes_a_stale_patch(packaged):
    # The rules read cat /kæt/; mainwaring stays wrong.
    root = packaged({"mainwaring": "mænəɹɪŋ"}, {"cat": "kæt", "mainwaring": "mænəɹɪŋ"})
    assert prune_check.main(["--cache", str(root)]) == 1
    assert prune_check.main(["--cache", str(root), "--write"]) == 0
    patches = root / "patches" / "en-GB"
    assert (patches / "wikipron.tsv").read_text(encoding="utf-8") == "mainwaring\tmænəɹɪŋ\n"
    meta = json.loads((patches / "wikipron.meta.json").read_text(encoding="utf-8"))
    assert (meta["gaps"], meta["reasons"]) == ({"mainwaring": "lead: x"}, {"mainwaring": "unclassified"})
    assert meta["o2i_version"] == orthography2ipa.version.VERSION_STR
    assert prune_check.main(["--cache", str(root)]) == 0


def test_a_stale_exception_fails_and_stays(packaged):
    # An exception that the rules read means that its class is wrong; a
    # person moves it.
    root = packaged({"cat": "kæt"}, {})
    before = (root / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8")
    assert prune_check.main(["--cache", str(root), "--write"]) == 1
    assert (root / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8") == before


def test_an_empty_patch_file_is_checked(packaged):
    root = packaged({"mainwaring": "mænəɹɪŋ"}, {})
    report = root / "report.json"
    assert prune_check.main(["--cache", str(root), "--write", "--report", str(report)]) == 0
    assert json.loads(report.read_text(encoding="utf-8"))["codes"] == {"en-GB": {
        "exception": {"entries": 1, "stale": [], "shadowed": []},
        "patch": {"entries": 0, "stale": [], "shadowed": []}}}
    assert (root / "patches" / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8") == ""


def test_write_stops_when_a_written_file_fails_the_schema(packaged):
    # The prune keeps mainwaring, whose reading holds a digit, which is not IPA.
    root = packaged({"mainwaring": "mænəɹɪŋ"}, {"cat": "kæt", "mainwaring": "mænəɹ3ŋ"})
    report = root / "report.json"
    with pytest.raises(SystemExit, match=r"wikipron.tsv line 1: IPA not NFC / not IPA-only: 'mænəɹ3ŋ'"):
        prune_check.main(["--cache", str(root), "--write", "--report", str(report)])
    assert not report.exists()


def test_write_stops_when_a_written_sidecar_fails_the_schema(packaged):
    root = packaged({"mainwaring": "mænəɹɪŋ"}, {"cat": "kæt", "mainwaring": "mænəɹɪŋ"},
                    patch_meta={"tier": "llm-generated"})
    report = root / "report.json"
    with pytest.raises(SystemExit, match="tier 'llm-generated' cannot supply entries"):
        prune_check.main(["--cache", str(root), "--write", "--report", str(report)])
    assert not report.exists()


def test_write_stops_when_a_written_file_leaves_the_inventory(packaged):
    # [q] is IPA, but the en-GB spec has no such sound.
    root = packaged({"mainwaring": "mænəɹɪŋ"}, {"cat": "kæt", "mainwaring": "mænəɹɪq"})
    report = root / "report.json"
    with pytest.raises(SystemExit, match="wikipron.tsv line 1: outside the en-GB inventory: q"):
        prune_check.main(["--cache", str(root), "--write", "--report", str(report)])
    assert not report.exists()


def rules_reading(code, word):
    engine = orthography2ipa.G2P(code, expose_ambiguous_endings=False,
                                 pipeline=orthography2ipa.Pipeline(lexicon={}))
    return engine.transcribe_word(word)


def first_syllable_stress(code, word):
    """The rules' reading of *word* with the stress moved to the first sound."""
    rules = rules_reading(code, word)
    assert rules.index("ˈ") > 0
    return "ˈ" + rules.replace("ˈ", "")


def test_a_source_entry_that_differs_only_in_stress_is_not_stale():
    # The rules stress taoismo on ⟨o⟩; this entry stresses ⟨a⟩. The rules would
    # read it with the wrong stress, so the entry stays.
    moved = first_syllable_stress("pt-PT", "taoismo")
    assert prune_check.stale_entries("pt-PT", {"taoismo": moved}, BENCH, "source") == []
    rules = rules_reading("pt-PT", "taoismo")
    assert prune_check.stale_entries("pt-PT", {"taoismo": rules}, BENCH, "source") == ["taoismo"]


def test_a_rules_entry_takes_its_stress_from_the_rules():
    # A rules file holds no stress mark: the rules place the stress on output.
    entry = rules_reading("pt-PT", "taoismo").replace("ˈ", "")
    assert prune_check.stale_entries("pt-PT", {"taoismo": entry}, BENCH, "rules") == ["taoismo"]


def test_a_mark_after_the_onset_stresses_the_same_vowel():
    # cavalo: the rules write the mark before [v], the entry after it. Both
    # stress the same [a].
    rules = rules_reading("pt-PT", "cavalo")
    mark = rules.index("ˈ")
    assert rules[mark + 1] not in "aɐeɛiɨoɔu"
    entry = rules[:mark] + rules[mark + 1] + "ˈ" + rules[mark + 2:]
    assert prune_check.stale_entries("pt-PT", {"cavalo": entry}, BENCH, "source") == ["cavalo"]


def test_write_keeps_a_patch_whose_stress_the_rules_miss(packaged):
    moved = first_syllable_stress("pt-PT", "taoismo")
    root = packaged({}, {"taoismo": moved}, code="pt-PT", stress="source")
    assert prune_check.main(["--cache", str(root), "--write"]) == 0
    patches = root / "patches" / "pt-PT" / "wikipron.tsv"
    assert patches.read_text(encoding="utf-8") == f"taoismo\t{moved}\n"


def test_an_exception_whose_stress_the_rules_miss_is_not_stale(packaged):
    moved = first_syllable_stress("pt-PT", "taoismo")
    root = packaged({"taoismo": moved}, {}, code="pt-PT", stress="source")
    assert prune_check.main(["--cache", str(root)]) == 0


def test_an_entry_that_the_spec_holds_is_shadowed():
    # The en-GB spec lists drawer in word_exceptions, so no entry may replace that row.
    entries = {"mainwaring": "mænəɹɪŋ", "drawer": "ˈdɹɔː"}
    assert prune_check.shadowed_entries("en-GB", entries) == ["drawer"]


def test_write_removes_a_shadowed_patch(packaged):
    root = packaged({"mainwaring": "mænəɹɪŋ"}, {"mainwaring": "mænəɹɪŋ", "drawer": "ˈdɹɔːə"})
    report = root / "report.json"
    assert prune_check.main(["--cache", str(root)]) == 1
    assert prune_check.main(["--cache", str(root), "--write", "--report", str(report)]) == 0
    patches = root / "patches" / "en-GB"
    assert (patches / "wikipron.tsv").read_text(encoding="utf-8") == "mainwaring\tmænəɹɪŋ\n"
    assert json.loads(report.read_text(encoding="utf-8"))["codes"]["en-GB"]["patch"] == {
        "entries": 2, "stale": [], "shadowed": ["drawer"]}


def test_a_shadowed_exception_fails_and_stays(packaged):
    root = packaged({"drawer": "ˈdɹɔː"}, {})
    assert prune_check.main(["--cache", str(root), "--write"]) == 1
    assert (root / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8") == "drawer\tˈdɹɔː\n"


WAITING = "value of x: Infopédia; rule pending in orthography2ipa"
PERMANENT = "stressed mid vowel: Infopédia"


def input_rows(path, rows):
    path.write_text("word\tipa\tsource\turl\n" + "".join(
        f"{w}\t{i}\t{s}\thttps://www.infopedia.pt/dicionarios/lingua-portuguesa/{w}\n"
        for w, i, s in rows), encoding="utf-8")


def test_a_row_that_waits_for_a_rule_leaves_like_a_patch(packaged, monkeypatch, tmp_path):
    # The rules read cat /kæt/. The row of cat waits for a rule; the row of mainwaring is permanent.
    rows = {"cat": WAITING, "mainwaring": PERMANENT}
    root = packaged({"cat": "kæt", "mainwaring": "mænəɹɪŋ"}, {}, exception_meta={
        "infopedia_rows": {"count": 2, "classes": {"value of x": 1, "stressed mid vowel": 1},
                           "rule": "r", "rows": rows}})
    path = tmp_path / "infopedia_rows.tsv"
    input_rows(path, [("cat", "kæt", WAITING), ("mainwaring", "mænəɹɪŋ", PERMANENT)])
    monkeypatch.setattr(prune_check, "INPUT_ROWS", path)
    assert prune_check.main(["--cache", str(root)]) == 1
    assert prune_check.main(["--cache", str(root), "--write"]) == 0
    assert (root / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8") == "mainwaring\tmænəɹɪŋ\n"
    meta = json.loads((root / "en-GB" / "wikipron.meta.json").read_text(encoding="utf-8"))
    assert meta["infopedia_rows"]["rows"] == {"mainwaring": PERMANENT}
    assert meta["infopedia_rows"]["count"] == 1
    assert meta["infopedia_rows"]["classes"] == {"stressed mid vowel": 1}
    assert [line.split("\t")[0] for line in path.read_text(encoding="utf-8").splitlines()] == ["word", "mainwaring"]


def test_a_permanent_row_that_the_rules_read_fails_and_stays(packaged, monkeypatch, tmp_path):
    root = packaged({"cat": "kæt"}, {}, exception_meta={
        "infopedia_rows": {"count": 1, "classes": {"stressed mid vowel": 1}, "rule": "r",
                           "rows": {"cat": PERMANENT}}})
    path = tmp_path / "infopedia_rows.tsv"
    input_rows(path, [("cat", "kæt", PERMANENT)])
    monkeypatch.setattr(prune_check, "INPUT_ROWS", path)
    assert prune_check.main(["--cache", str(root), "--write"]) == 1
    assert (root / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8") == "cat\tkæt\n"
    assert "cat" in path.read_text(encoding="utf-8")


VERB_FORM = "stem-stressed form of levar: Cunha & Cintra pp. 430-432; rule pending in orthography2ipa"


def test_a_verb_form_row_leaves_when_the_rules_read_the_word(packaged, monkeypatch, tmp_path):
    # The rules read cat /kæt/, so its verb-form row is stale; mainwaring stays wrong and its row stays.
    root = packaged({"cat": "kæt", "mainwaring": "mænəɹɪŋ"}, {}, exception_meta={
        "verb_form_rows": {"count": 2, "classes": {"first": 2}, "rule": "r",
                           "rows": {"cat": "levar", "mainwaring": "levar"}}})
    path = tmp_path / "verb_forms.tsv"
    path.write_text("word\tipa\tsource\tverbs\n" + "".join(
        f"{w}\t{i}\t{VERB_FORM}\tlevar\n" for w, i in (("cat", "kæt"), ("mainwaring", "mænəɹɪŋ"))), encoding="utf-8")
    monkeypatch.setattr(prune_check, "VERB_FORM_ROWS", path)
    monkeypatch.setattr(prune_check, "INPUT_ROWS", tmp_path / "none.tsv")
    (tmp_path / "none.tsv").write_text("word\tipa\tsource\turl\n", encoding="utf-8")
    assert prune_check.main(["--cache", str(root)]) == 1
    assert prune_check.main(["--cache", str(root), "--write"]) == 0
    assert (root / "en-GB" / "wikipron.tsv").read_text(encoding="utf-8") == "mainwaring\tmænəɹɪŋ\n"
    meta = json.loads((root / "en-GB" / "wikipron.meta.json").read_text(encoding="utf-8"))
    assert meta["verb_form_rows"] == {"count": 1, "classes": {"first": 1}, "rule": "r", "rows": {"mainwaring": "levar"}}
    assert [line.split("\t")[0] for line in path.read_text(encoding="utf-8").splitlines()] == ["word", "mainwaring"]


def test_a_pruned_verb_form_stays_in_the_input_of_the_other_lect(packaged, monkeypatch, tmp_path):
    # The two inputs hold the rows of two lects, and one word can have a row in each.
    root = packaged({"cat": "kæt"}, {}, exception_meta={
        "verb_form_rows": {"count": 1, "classes": {"first": 1}, "rule": "r", "rows": {"cat": "levar"}}})
    verb_forms = tmp_path / "verb_forms.tsv"
    verb_forms.write_text(f"word\tipa\tsource\tverbs\ncat\tkæt\t{VERB_FORM}\tlevar\n", encoding="utf-8")
    other = tmp_path / "infopedia_rows.tsv"
    input_rows(other, [("cat", "kæt", PERMANENT)])
    before = other.read_text(encoding="utf-8")
    monkeypatch.setattr(prune_check, "VERB_FORM_ROWS", verb_forms)
    monkeypatch.setattr(prune_check, "INPUT_ROWS", other)
    assert prune_check.main(["--cache", str(root), "--write"]) == 0
    assert verb_forms.read_text(encoding="utf-8") == "word\tipa\tsource\tverbs\n"
    assert other.read_text(encoding="utf-8") == before


def test_an_entry_with_a_hyphen_that_a_text_reads_wrong_stays():
    # As one word the rules read vis-à-vis [vizavi] and demi-tour [dəmituʁ]. A text cuts both at the hyphen,
    # and there the first loses the [z] of its liaison (TLFi, s.v. vis-à-vis, [vizavi]).
    entries = {"vis-à-vis": "vizavi", "demi-tour": "dəmituʁ"}
    assert prune_check.stale_entries("fr-FR", entries, BENCH, "rules") == ["demi-tour"]


def test_an_entry_that_only_the_fragments_make_wrong_stays():
    # ⟨haspel⟩ is not a compound of ⟨spel⟩ "game", which the Dutch fragments list with a full vowel.
    entries = {"haspel": "ˈɦɑspəl", "tafel": "ˈtaːfəl"}
    assert prune_check.stale_entries("nl-NL", entries, BENCH, "source") == ["tafel"]


def test_the_full_and_the_weak_r_coloured_vowel_are_two_sounds():
    # CMUdict: password P AE1 S W ER2 D, with secondary stress; the rules read [ɚ], the vowel of ER0.
    assert prune_check.stale_entries("en-US", {"password": "ˈpæswɝd"}, BENCH, "source") == []

"""The it-IT lexicon holds what Italian spelling does not show, and nothing else.

The source readings in these tests are lines of the CLIPS lexicon, as the file
writes them.
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from orthography2ipa import G2P, Pipeline, packaged_lexicon  # noqa: E402

import build_it_clips  # noqa: E402
import it_notation as it  # noqa: E402
import o2i_harness  # noqa: E402
import o2i_lexicons  # noqa: E402
import word_rows  # noqa: E402


def entries():
    text = o2i_lexicons.tsv_path("it-IT").read_text(encoding="utf-8")
    return dict(line.split("\t") for line in text.splitlines())


@pytest.mark.parametrize("word, expected", [
    # CLIPS ˈɛssere, ˈtɛmpo, ˈsɛmpre: the height of the stressed vowel.
    ("essere", "ˈɛsːere"),
    ("tempo", "ˈtɛmpo"),
    ("sempre", "ˈsɛmpre"),
    # CLIPS ˈtrɔppo.
    ("troppo", "ˈtrɔpːo"),
    # CLIPS ˈmakkina, ˈnumero, ˈultimo, ˈdjavolo: the stressed syllable.
    ("macchina", "ˈmakːina"),
    ("numero", "ˈnumero"),
    ("ultimo", "ˈultimo"),
    ("diavolo", "ˈdjavolo"),
    # CLIPS ˈprɛndere: both.
    ("prendere", "ˈprɛndere"),
    # CLIPS kwalˈkɔsa: the height only. The [z] is the sound of the spec.
    ("qualcosa", "kwalˈkɔza"),
    # CLIPS peˈriodo and riˈɛsko, as WikiPron writes them: a hiatus.
    ("periodo", "peˈriodo"),
    ("riesco", "riˈɛsko"),
    # WikiPron dz i o. CLIPS has ˈtsio, and WikiPron has that reading too.
    ("zio", "ˈdzio"),
    # CLIPS ˈpɔi: the glide of the spec for the vowel letter of CLIPS.
    ("poi", "ˈpɔj"),
])
def test_the_engine_reads_the_dictionary_line(word, expected):
    # A rule of the spec or an entry of the lexicon: the reading is the same.
    engine = G2P("it-IT", pipeline=Pipeline(lexicon=packaged_lexicon("it-IT")))
    assert engine.transcribe_word(word) == expected


def test_a_word_the_rules_read_right_has_no_entry():
    # CLIPS casa ˈkasa differs from the rules, ˈkaza, only in [s].
    assert "casa" not in entries()


@pytest.mark.parametrize("word", [
    # CLIPS gives two common words for each: botte [o ɔ], pesca [e ɛ],
    # venti [e ɛ], legge [e ɛ], accetta [e ɛ], subito and ancora (stress).
    "botte", "pesca", "venti", "legge", "accetta", "subito", "ancora",
])
def test_a_homograph_has_no_entry(word):
    assert word not in entries()


def test_no_entry_differs_from_the_rules_only_in_s_and_z():
    # A word row can hold the [z] of a word that the rules read with [s] (ucciso).
    rows = word_rows.read_rows(word_rows.ROOT / "sources" / "it-IT" / "word_rows.tsv")
    built = [(w, ipa) for w, ipa in entries().items() if w not in rows]
    rules = G2P("it-IT", expose_ambiguous_endings=False, pipeline=Pipeline(lexicon={}))

    def one_sibilant(ipa):
        # [z] as [s], outside the affricate [dz] that spells ⟨z⟩.
        return ipa.replace("dz", "D").replace("dːz", "Dː").replace("z", "s")

    # Every tenth entry: the engine needs minutes for the whole file.
    assert [w for w, ipa in built[::10]
            if one_sibilant(rules.transcribe_word(w)) == one_sibilant(ipa)] == []


@pytest.mark.parametrize("ipa, expected", [
    ("ˈmai", ["m", "a", "j"]),
    ("ˈauto", ["a", "w", "t", "o"]),
    ("paˈura", ["p", "a", "u", "r", "a"]),
    ("ˈmɛttso", ["m", "ɛ", "tts", "o"]),
    ("m e d d͡ʒ o", ["m", "e", "ddʒ", "o"]),
])
def test_the_sounds_of_a_reading(ipa, expected):
    assert [s.text for s in it.sounds(ipa)] == expected


@pytest.mark.parametrize("clips, wikipron", [
    ("paˈure", "p a u r e"), ("ˈmai", "m a i"), ("anˈnɔia", "a n n ɔ j a"),
])
def test_a_vowel_letter_of_wikipron_is_a_glide_or_a_vowel(clips, wikipron):
    assert it.agrees(it.sounds(clips), wikipron)


def test_a_mark_inside_a_long_affricate_keeps_the_affricate_whole():
    # CLIPS schiacciato skjattˈʃato.
    assert [s.text for s in it.sounds("skjattˈʃato")] == ["s", "k", "j", "a", "ttʃ", "a", "t", "o"]


def test_a_confirmed_z_keeps_the_length_of_the_rules():
    built = it.transfer(it.sounds("ˈmɛdːzo"), it.sounds("ˈmɛttso"), confirmed=True)
    assert "".join(s.text for s in built) == "mɛtːso"


def test_an_unconfirmed_reading_gives_no_glide_and_no_z():
    built = it.transfer(it.sounds("ˈdzio"), it.sounds("ˈtsio"), confirmed=False)
    assert "".join(s.text for s in built) == "dzio"


def test_a_reading_of_other_sounds_does_not_transfer():
    assert it.transfer(it.sounds("peˈrjodo"), it.sounds("viˈaddʒo"), confirmed=True) is None


CLIPS = """word\tipa\tsampa\tdmi\tsource_id
botte\tˈbotte\t\t\t
botte\tˈbɔtte\t\t\t
casa\tˈkasa\t\t\t
guardatelo\tˈɡwardatelo\t\t\t
metro\tmeˈtrɔ\t\t\t
metro\tˈmɛtro\t\t\t
perche'\tperˈke\t\t\t
tempo\tˈtɛmpo\t\t\t
signore\tsiɲˈɲore\t\t\t
zio\tˈtsio\t\t\t
"""
WIKIPRON = """botte\tb o t t e
botte\tb ɔ t t e
casa\tk a s a
metro\tm ɛ t r o
tempo\tt e m p o
"""


# signor is signore without the last vowel.
FREQUENCIES = "metro 9\nsignor 8\n"
# The stress of guardatelo is on the ending of guardate.
WITHHELD = "word\treason\nguardatelo\twrong stress\n"


def build(folder: Path):
    folder.mkdir()
    (folder / "clips.tsv").write_text(CLIPS, encoding="utf-8")
    (folder / "wikipron.tsv").write_text(WIKIPRON, encoding="utf-8")
    (folder / "words.txt").write_text(FREQUENCIES, encoding="utf-8")
    (folder / "withheld.tsv").write_text(WITHHELD, encoding="utf-8")
    assert build_it_clips.main([
        "--clips", str(folder / "clips.tsv"), "--wikipron", str(folder / "wikipron.tsv"),
        "--frequencies", str(folder / "words.txt"), "--out", str(folder / "data"),
        "--excluded", str(folder / "excluded.tsv"),
        "--withheld", str(folder / "withheld.tsv"),
        "--spec-conflicts", str(folder / "conflicts.tsv")]) == 0
    return {p.relative_to(folder).as_posix(): p.read_text(encoding="utf-8")
            for p in sorted(folder.rglob("*")) if p.is_file()}


@pytest.fixture
def offline_harness(monkeypatch):
    def normalize(ipa, strip_stress, broad, extra_strip=""):
        return ipa.replace("ˈ", "") if strip_stress else ipa

    bench = SimpleNamespace(normalize=normalize, _prosody_marks=lambda code: "",
                            provenance_for=lambda dataset, code: "expert-human",
                            CLIPS_IT_REVISION="0" * 40)
    monkeypatch.setattr(o2i_harness, "load_benchmark", lambda cache: bench)


def test_the_build_is_deterministic_and_selects_by_source(tmp_path, offline_harness):
    first = build(tmp_path / "a")
    second = build(tmp_path / "b")
    assert first == second
    # zio has one source: its ⟨z⟩ stays with the rules, so it needs no entry.
    # casa differs from the rules in [s] only.
    assert first["data/it-IT/clips.tsv"] == "metro\tˈmɛtro\nsignor\tsiɲˈɲor\n"
    excluded = {line.split("\t")[0]: line.split("\t")[1]
                for line in first["excluded.tsv"].splitlines()[1:]}
    assert excluded == {"botte": "several CLIPS readings",
                        "tempo": "CLIPS disagrees with WikiPron"}
    meta = json.loads(first["data/it-IT/clips.meta.json"])
    assert meta["confirmation"] == {"*": "second_source", "signor": "truncated"}

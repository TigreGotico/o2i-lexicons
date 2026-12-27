"""The English lexicons: the dictionary readings in the spec notation."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import orthography2ipa  # noqa: E402
from orthography2ipa import G2P, Pipeline  # noqa: E402
from orthography2ipa.inventory import phoneme_inventory, tokenize  # noqa: E402

import build_english_lexicon as build  # noqa: E402
import en_notation as en  # noqa: E402
import o2i_lexicons  # noqa: E402
from o2i_lexicons.schema import outside_inventory  # noqa: E402

#: The stress-free comparison of the board, without the board.
BENCH = SimpleNamespace(
    normalize=lambda ipa, strip_stress, broad, extra_strip="":
        ipa.replace("ˈ", "") if strip_stress else ipa,
    _prosody_marks=lambda code: "")


def packaged(code):
    """The entries of both files of *code* in this checkout."""
    rows = {}
    for path in (o2i_lexicons.patch_tsv_path(code), o2i_lexicons.tsv_path(code)):
        rows.update(line.split("\t") for line in path.read_text(encoding="utf-8").splitlines())
    return rows


# Each value is the dictionary line in the spec symbols. Britfone: KNOW n ˈəʊ,
# WOULD w ˈʊ d, COULD k ˈʊ d, PEOPLE p ˈiː p ə l, WATER w ˈɔː t ə,
# ABOUT ə b ˈaʊ t, ENOUGH ɪ n ˈɐ f, THROUGH θ ɹ ˈuː, DAUGHTER d ˈɔː t ə,
# THOUGHT θ ˈɔː t. CMUdict: N OW1, W UH1 D, K UH1 D, P IY1 P AH0 L,
# W AO1 T ER0, AH0 B AW1 T, IH0 N AH1 F, TH R UW1, D AO1 T ER0, TH AO1 T.
COMMON = {
    "en-GB": {"know": "ˈnəʊ", "would": "ˈwʊd", "could": "ˈkʊd", "people": "ˈpiːpəl",
              "water": "ˈwɔːtə", "about": "əˈbaʊt", "enough": "ɪˈnʌf", "through": "ˈθɹuː",
              "daughter": "ˈdɔːtə", "thought": "ˈθɔːt"},
    "en-US": {"know": "ˈnoʊ", "would": "ˈwʊd", "could": "ˈkʊd", "people": "ˈpipəl",
              "water": "ˈwɔtɚ", "about": "əˈbaʊt", "enough": "ɪˈnʌf", "through": "ˈθɹu",
              "daughter": "ˈdɔtɚ", "thought": "ˈθɔt"},
}


@pytest.mark.parametrize("code", COMMON)
def test_common_words_read_as_the_dictionary_gives_them(code):
    engine = G2P(code, pipeline=Pipeline(lexicon=packaged(code)))
    assert {w: engine.transcribe_word(w) for w in COMMON[code]} == COMMON[code]


@pytest.mark.parametrize("code", COMMON)
def test_a_homograph_has_no_entry(code):
    words = {"read", "lead", "wind", "tear", "bow", "row", "close", "use", "record",
             "present", "minute", "house",
             "contents", "subjects", "protests", "contrasts", "rows", "rowed", "sows", "leads"}
    assert packaged(code).keys() & words == set()


@pytest.mark.parametrize("code", COMMON)
def test_no_entry_holds_a_symbol_outside_the_spec_inventory(code):
    spec = orthography2ipa.get(code)
    inventory = phoneme_inventory(spec)
    entries = packaged(code)
    assert len(entries) > 1000
    assert [w for w, ipa in entries.items()
            if outside_inventory(tokenize(ipa, spec), inventory)] == []


@pytest.mark.parametrize("code", COMMON)
def test_no_entry_has_a_secondary_stress_from_a_dictionary(code):
    source = build.SOURCES[code]["source"]
    path = o2i_lexicons.patch_tsv_path(code)
    assert path.name == f"{source}.tsv"
    assert "ˌ" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize("reading, phones", [
    ("b ˈʌ t ə n", (["b", "ʌ", "t", "ə", "n"], 1)),
    ("ˌæ b ə d ˈiː n", (["æ", "b", "ə", "d", "iː", "n"], 4)),
    ("g ˈɛ t", (["ɡ", "ɛ", "t"], 1)),
    ("ð ə", None),
    ("ˈɔː d ɪə n s", (["ɔː", "d", "iə", "n", "s"], 0)),
])
def test_a_britfone_reading_takes_the_spec_symbols(reading, phones):
    assert en.britfone_phones(reading) == phones


@pytest.mark.parametrize("arpabet, ipa", [
    ("B AH1 T AH0 N", "ˈbʌtən"),
    ("B IH1 R", "ˈbɪɹ"),
    ("HH EH1 R", "ˈhɛɹ"),
    ("P UH1 R", "ˈpʊɹ"),
    ("V EH1 R IY0", "ˈvɛɹi"),
    ("B ER1 D", "ˈbɝd"),
    ("AH0 B S T R AE1 K T", "əbˈstɹækt"),
    ("S IH1 NG ER0", "ˈsɪŋɚ"),
    ("Y UW1 Z D", "ˈjuzd"),
])
def test_an_arpabet_reading_takes_the_spec_symbols_and_onset(arpabet, ipa):
    reading = en.arpabet_phones(arpabet.split())
    assert en.to_ipa(reading, orthography2ipa.get("en-US").stress) == ipa


def test_a_final_le_and_another_final_l_keep_the_schwa_of_the_dictionary():
    rules = orthography2ipa.get("en-US").stress
    for arpabet, ipa in (("L IH1 T AH0 L", "ˈlɪtəl"), ("M EH1 T AH0 L", "ˈmɛtəl")):
        assert en.to_ipa(en.arpabet_phones(arpabet.split()), rules) == ipa


def test_variants_in_a_weak_vowel_are_one_reading():
    taxes = [en.arpabet_phones(r.split()) for r in ("T AE1 K S AH0 Z", "T AE1 K S IH0 Z")]
    record = [en.arpabet_phones(r.split()) for r in ("R AH0 K AO1 R D", "R EH1 K ER0 D")]
    assert not build.differ_by_sense(taxes)
    assert build.differ_by_sense(record)


def test_the_other_word_of_a_spelling_does_not_hide_an_error(monkeypatch):
    monkeypatch.setattr(build, "NOT_BY_SENSE", frozenset({"lever"}))
    # CMUdict: L EH1 V ER0 and then L IY1 V ER0. The rules read the second one.
    dictionary = build.cmudict_dictionary("lever L EH1 V ER0\nlever(2) L IY1 V ER0\n")
    entries, _ = build.select("en-US", dictionary, frozenset({"lever"}), BENCH, {})
    assert entries == {"lever": "ˈlɛvɚ"}


def test_the_build_writes_the_same_bytes_from_any_order(tmp_path):
    lines = ["AUTHENTIC, ɔː θ ˈɛ n t ɪ k", "EXEC, ˌɛ g z ˈɛ k", "ABSCOND, ə b s k ˈɒ n d", "READ(1), ɹ ˈiː d",
             "READ(2), ɹ ˈɛ d", "CAT, k ˈæ t"]
    outputs = []
    for name, order in (("a", lines), ("b", lines[::-1])):
        out = tmp_path / name
        build.build("en-GB", build.britfone_dictionary("\n".join(order)), "command", BENCH,
                    frozenset({"read"}), {}, out)
        outputs.append({str(p.relative_to(out)): p.read_bytes() for p in sorted(out.rglob("*.*"))})
    assert outputs[0] == outputs[1]
    patch = outputs[0]["patches/en-GB/britfone.tsv"].decode("utf-8").splitlines()
    assert {"authentic\tɔːˈθɛntɪk", "exec\tɛɡˈzɛk", "abscond\təbˈskɒnd"} <= set(patch)
    assert not [row for row in patch if row.startswith(("read\t", "cat\t"))]


def test_a_near_vowel_at_the_end_of_a_word_stays():
    assert en.britfone_phones("ˈæ t m ə s f ɪə", "atmosphere")[0][-1] == "ɪə"


def test_wikipron_and_the_rules_together_refute_a_reading():
    # Britfone: DEFLECTION, ɹ ɪ f l ˈɛ k ʃ ə n. WikiPron gives d ɪ f l ɛ k ʃ ə n.
    dictionary = build.britfone_dictionary("DEFLECTION, ɹ ɪ f l ˈɛ k ʃ ə n\nEXEC, ˌɛ g z ˈɛ k")
    gold = {"deflection": ["dɪflɛkʃən"], "exec": ["ɛksɛk"]}
    entries, report = build.select("en-GB", dictionary, frozenset(), BENCH, gold)
    assert entries == {"exec": "ɛɡˈzɛk"}
    assert report["refuted"] == ["deflection"]


@pytest.mark.parametrize("code, words", [
    ("en-GB", {"deflection", "geese", "lantern", "lordship", "flask"}),
    ("en-US", {"pear", "beer", "houses"}),
])
def test_a_word_that_the_rules_read_right_has_no_entry(code, words):
    assert packaged(code).keys() & words == set()


@pytest.mark.parametrize("code, expected", [
    ("en-GB", {"reading": "ˈɹiːdɪŋ", "bibliography": "bɪbliˈɒɡɹəfi", "ratio": "ˈɹeɪʃiəʊ",
               "hampshire": "ˈhæmpʃɪə"}),
    ("en-US", {"reading": "ˈɹidɪŋ", "abusing": "əˈbjuzɪŋ", "stiletto": "stəˈlɛtoʊ", "untidy": "ənˈtaɪdi",
               "wounding": "ˈwundɪŋ"}),
])
def test_no_filter_removes_a_right_entry(code, expected):
    engine = G2P(code, pipeline=Pipeline(lexicon=packaged(code)))
    assert {w: engine.transcribe_word(w) for w in expected} == expected


def test_wikipron_refutes_nothing_where_the_stress_differs(monkeypatch):
    # The rules read stiletto [ˈstɪlɛtoʊ]; WikiPron has the same sounds and no stress.
    monkeypatch.setattr(build, "G2P", lambda *args, **kwargs: SimpleNamespace(transcribe_word=lambda w: "ˈstɪlɛtoʊ"))
    assert build.refuted("en-US", {"stiletto": "stɪˈlætoʊ"}, {"stiletto": ["stɪlɛtoʊ"]}, BENCH) == []


def test_a_verb_form_of_a_noun_and_verb_pair_is_no_homograph():
    dictionary = {"abuse": [(["ə", "b", "j", "u", "s"], 3), (["ə", "b", "j", "u", "z"], 3)],
                  "abusing": [(["ə", "b", "j", "u", "z", "ɪ", "ŋ"], 3)],
                  "abuses": [(["ə", "b", "j", "u", "z", "ɪ", "z"], 3)]}
    assert not build.inflection_of_homograph("abusing", dictionary, frozenset({"abuse"}))
    assert build.inflection_of_homograph("abuses", dictionary, frozenset({"abuse"}))


def test_wikipron_refutes_a_diphthong_in_the_stressed_syllable(monkeypatch):
    # CMUdict has scythe with [ɪ]. WikiPron and the rules have [aɪ] in the one syllable.
    monkeypatch.setattr(build, "G2P", lambda *args, **kwargs: SimpleNamespace(transcribe_word=lambda w: "ˈsaɪð"))
    assert build.refuted("en-US", {"scythe": "ˈsɪθ"}, {"scythe": ["saɪð"]}, BENCH) == ["scythe"]


def test_a_reading_that_wikipron_refutes_and_a_typing_error_have_no_entry():
    assert packaged("en-US").keys() & {"scythe", "writhe", "lipid", "privatize", "pigmented", "kilometre"} == set()

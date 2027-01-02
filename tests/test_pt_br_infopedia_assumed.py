"""The rows that assume the Infopédia pt-PT height for pt-BR: the class has its own file and a Brazilian source beats it."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest

import orthography2ipa as o2i

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402
import pt_br_infopedia_assumed as pia  # noqa: E402

PACKAGED = ROOT / "o2i_lexicons" / "data" / "pt-BR"
SOURCES = ROOT / "sources" / "pt-BR"
INPUT = SOURCES / "infopedia_assumed.tsv"
CONFLICTS = SOURCES / "infopedia_assumed_conflicts.tsv"
CLASSES = SOURCES / "infopedia_assumed_classes.tsv"
SAMPLE = SOURCES / "infopedia_assumed_sample.tsv"
SOURCE = "Infopédia pt-PT reading, assumed for pt-BR"
#: The rows of the run that left the file because the rules read them.
N_READ_BY_RULES = 191
USER_SENTENCE = ("if only find a citation to a pt lect, it may still be reasonable to assume it for the others "
                 "unless something contradicts it")
# The rows that the review of the first version asked to remove, and the single rows named with them.
REVIEWED_OUT = (
    "aigrette aikidoka allegro alpenstock antidoping blog body bodyboard bort bot boy camembert chebat chef cowboy "
    "coworker doping erg ethernet ferry fog fot foxtrot freezer funboard iceberg jammer jeggings job jogging kerma "
    "khmer khmers khoisan kilohertz kitchenette kota kwashiorkor leishmaniose lek lobby loft mobbing net netsplit oh "
    "outsourcing poh pop reg rock rocker rocket rollerderby self set short shorts shot skinhead slot smog snob "
    "snowboard soft step stock stokes stop strogonoff sweater toilette top uolof vodka workshop wrestling alcacer "
    "alquicer alquiler alter alvener camber ecler rater salter argironeta arreiteta muteta orcaneta septupleta "
    "setupleta tripleta vendeta isopleta recoleta maometa stereo remora djolas underscore facocero").split()


def rows():
    return bl.read_assumed(INPUT)


def tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]


def test_a_row_is_the_rules_reading_with_the_vowel_open_and_the_source_of_the_class():
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    found = rows()
    assert len(found) == 153
    unmarked = lambda ipa: ipa.replace("ɛ", "e").replace("ɔ", "o").replace("ˈ", "")
    bad = [w for w, ipa in found.items()
           if unmarked(ipa) != unmarked(rules.transcribe(w)) or ipa == rules.transcribe(w)]
    assert bad == []
    assert {line[2] for line in tsv(INPUT)} == {SOURCE}


def test_a_row_has_no_accent_no_nasal_consonant_no_metaphony_plural_and_no_emos():
    found = rows()
    assert [w for w in found if pia.WRITTEN_ACCENT.search(w)] == []
    assert [w for w in found if w.endswith("emos")] == []
    assert [w for w in found if w.endswith("os") and w[:-1] in pia.METAPHONY_NOUNS] == []
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    assert [w for w in found if pia.nasal_context(rules.transcribe(w))] == []


def test_the_metaphony_nouns_are_the_nouns_of_cunha_and_cintra_pp_197_to_198():
    assert {"olho", "esforço", "osso", "posto", "imposto", "povo", "tijolo"} <= pia.METAPHONY_NOUNS
    assert {"almoço", "bolso", "sogro"} <= pia.METAPHONY_NOUNS
    assert not pia.METAPHONY_NOUNS & {"bolo", "gosto", "rosto"}  # these keep the close vowel in the plural (p. 198)
    assert len(pia.METAPHONY_NOUNS) == 43


@pytest.mark.parametrize("word, native", [
    ("caverna", True), ("copa", True), ("enquete", True), ("morna", True), ("ceratose", True), ("freezer", True),
    ("chope", True), ("terra", True), ("passa", True), ("sinopse", True), ("amor", True), ("pote", True),
    ("job", False), ("top", False), ("shorts", False), ("stop", False), ("oh", False), ("blog", False),
    ("sweater", False), ("workshop", False), ("allegro", False), ("stereo", False),
    ("djolas", False), ("kerma", False), ("rock", False), ("chef", False), ("set", False), ("body", False),
    ("dsungaripteroide", False), ("psicose", False), ("gnomo", False), ("tlaloc", False), ("mnemonica", False),
    ("blastoide", True), ("cretino", True), ("drusenoide", True), ("flora", True), ("vrola", True), ("chacarola", True),
    ("lhama", True), ("nhoque", True), ("quilombola", True), ("xifoide", True), ("hipnoide", True),
])
def test_a_native_spelling_has_no_loan_letters_and_no_final_consonant_but_lmnrsz(word, native):
    assert pia.native_spelling(word) is native


@pytest.mark.parametrize("word, wikipron, verdict", [
    ("job", "d͡ʒɔbi", "mismatch"), ("top", "t͡ʃɔpi", "mismatch"), ("shorts", "ʃɔɾt͡ʃis", "mismatch"),
    ("stop", "isˈtɔpi", "mismatch"), ("freezer", "fɾizeʁ", "mismatch"),
    ("caverna", "kavɛɾnɐ", "open"), ("copa", "kɔpa", "open"), ("morna", "mɔɻnɐ", "open"),
    ("caverna", "kaveɾnɐ", "close"),          # the vowel in the stressed place is close
    ("iota", "jɔtɐ", "open"),                 # i before a vowel is a glide
    ("sinopse", "sinɔpsi", "open"),           # the epenthetic [i] of a cluster is not written
    ("abscesso", "absɛso", "open"),
    ("guelfo", "ɡwɛwfu", "mismatch"),         # a w that the rules do not write
])
def test_the_whole_reading_of_wikipron_is_compared_after_the_notation_folds(word, wikipron, verdict):
    # a word that the rules read open has no assumed reading; its row reading is the rules reading
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    assert pia.compare(pia.assumed_reading(word) or rules.transcribe(word), wikipron) == verdict


def test_the_folds_keep_the_consonants_and_the_number_of_vowels():
    assert pia.skeleton("ˈkɔpɐ") == pia.skeleton("kɔpa") == ("kVpV", ["ɔ", "a"])
    assert pia.skeleton("ɡaˈʁɔt͡ʃi")[0] == pia.skeleton("ɡaʁɔtʃi")[0] == "gVRVCV".replace("g", "ɡ")
    assert pia.skeleton("ˈdɛwtɐ") == pia.skeleton("dɛltɐ".replace("l", "w"))
    assert pia.skeleton("ˈvɛɾɡɐ")[0] != pia.skeleton("ˈvɛɾɡɐ".replace("ɡ", "k"))[0]


@pytest.mark.parametrize("word, rime", [
    ("caverna", "ern[ao]"), ("cavernas", "ern[ao]"), ("pote", "ote"), ("amor", "or"), ("enquete", "ete"),
    ("sinopse", "opse"), ("copa", "op[ao]"),
])
def test_the_class_of_a_word_is_its_stressed_rime_without_the_plural_s(word, rime):
    assert pia.rime_class(word) == rime


def test_the_class_table_is_the_one_ruling_of_the_session_applied_to_its_own_numbers():
    table = tsv(CLASSES)
    assert table and [r[0] for r in table][-1] == "other"
    for name, agree, conflict, share, uncovered, shipped in table:
        agree, conflict = int(agree), int(conflict)
        assert (agree + conflict >= pia.MIN_COVERED) or name == "other"
        assert float(share) == round(agree / ((agree + conflict) or 1), 3)
        reaches = agree and agree >= pia.THRESHOLD * (agree + conflict)
        assert shipped == ("yes" if reaches else "no")


def test_every_row_belongs_to_a_shipped_class_and_the_sample_is_a_seeded_draw_of_uncovered_rows():
    table = {r[0]: r for r in tsv(CLASSES)}
    shipped = {k for k, r in table.items() if r[5] == "yes"}
    pooled = lambda word: pia.rime_class(word) if pia.rime_class(word) in table else "other"
    found = rows()
    assert {pooled(w) for w in found} <= shipped
    # the rules read every word in ⟨-oide⟩, so that class has no row
    assert Counter(pooled(w) for w in found).keys() == shipped - {"oide"}
    sample = tsv(SAMPLE)
    assert len(sample) == pia.SAMPLE_SIZE and {r[0] for r in sample if r[2] != "oide"} <= set(found)
    assert all(found.get(w, ipa) == ipa and pia.rime_class(w) == cls for w, ipa, cls in sample)
    wikipron = pia.read_wikipron(Path.home() / ".cache" / "orthography2ipa" / "benchmark" / "por_latn_bz_broad.tsv") \
        if (Path.home() / ".cache" / "orthography2ipa" / "benchmark" / "por_latn_bz_broad.tsv").exists() else None
    if wikipron is not None:
        assert [w for w, _, _ in sample if w in wikipron] == []


def test_the_rows_that_the_review_asked_to_remove_have_no_row():
    found = rows()
    assert [w for w in REVIEWED_OUT if w in found] == []
    assert len(REVIEWED_OUT) == len(set(REVIEWED_OUT)) == 102


def test_a_row_of_the_source_file_is_in_the_packaged_file():
    lexicon = o2i.packaged_lexicon("pt-BR")
    missing = {w: ipa for w, ipa in rows().items() if lexicon.get(w) != ipa}
    assert missing == {}
    assert len(rows()) == json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))["infopedia_assumed_rows"]["count"]


REFUSED = {"baitolo": "sister", "gola": "sister", "aeroide": "regional row", "filoide": "regional row",
           "meniscoide": "regional row", "aiatola": "Brazilian spelling differs", "acola": "Brazilian spelling differs"}


def test_a_word_that_the_beyond_the_word_checks_refuse_has_no_row_and_its_type_in_the_conflict_file():
    found = rows()
    listed = {(row[0], row[1]) for row in tsv(CONFLICTS)}
    assert [w for w in REFUSED if w in found] == [] and "dsungaripteroide" not in found
    assert {(w, t) for w, t in REFUSED.items()} <= listed
    assert ("baitola", "WikiPron") in listed or any(w == "baitola" for w, _ in listed)


def test_the_wilson_interval_of_2_conflicts_in_87_covered_words_is_0_6_to_8_0_percent():
    low, high = pia.wilson(2, 87)
    assert (round(low * 100, 1), round(high * 100, 1)) == (0.6, 8.0)
    counts = {line[0]: int(line[1]) for line in tsv(SOURCES / "infopedia_assumed_counts.tsv")}
    covered = counts["covered words that agree, in the shipped classes"] + counts["covered words that conflict, in the shipped classes"]
    low, high = pia.wilson(counts["covered words that conflict, in the shipped classes"], covered)
    bounds = [v for k, v in counts.items() if k.startswith("Wilson 95 percent")]
    assert bounds == [round(low * 1e4), round(high * 1e4)]


def test_a_word_that_a_brazilian_source_reads_close_is_in_the_conflict_file_and_has_no_row():
    found = rows()
    listed = tsv(CONFLICTS)
    assert {row[1] for row in listed} == {"Michaelis", "NILC", "pt.wiktionary", "WikiPron", "WikiPron both heights",
                                          "WikiPron whole reading", "sister", "regional row",
                                          "Brazilian spelling differs"}
    assert [row[0] for row in listed if row[0] in found] == []
    assert {("seca", "NILC"), ("logo", "WikiPron both heights"), ("anguiforme", "WikiPron whole reading")} <= {
        (row[0], row[1]) for row in listed}


def test_the_counts_file_follows_the_rows_and_the_ruling():
    counts = {line[0]: int(line[1]) for line in tsv(SOURCES / "infopedia_assumed_counts.tsv")}
    # the counts are those of the run of the generator; a row leaves the file when the rules read it
    assert counts[pia.STEPS[7]] == len(rows()) + N_READ_BY_RULES
    assert counts["wikipron agrees"] + counts["no wikipron entry"] == len(rows()) + N_READ_BY_RULES
    steps = [counts[s] for s in pia.STEPS[:7]]
    assert steps == sorted(steps, reverse=True)
    agree, conflict = (counts[f"covered words that {w}, before the class step"] for w in ("agree", "conflict"))
    assert agree / (agree + conflict) < pia.THRESHOLD  # the pool fails, so only the classes that reach it ship
    assert counts["covered words that agree, in the shipped classes"] / (
        counts["covered words that agree, in the shipped classes"]
        + counts["covered words that conflict, in the shipped classes"]) >= pia.THRESHOLD


def test_the_build_merges_the_class_with_its_own_source_and_citation():
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    block = meta["infopedia_assumed_rows"]
    found = rows()
    assert block["source"] == SOURCE and block["count"] + block["superseded"] == len(found)
    assert set(block["rows"]) == {w for w in found if w in meta["citations"] and
                                  meta["citations"][w] == "Cunha & Cintra p. 40; " + SOURCE}
    assert block["superseded"] == 0
    lexicon = o2i.packaged_lexicon("pt-BR")
    first = dict(list(found.items())[:5])
    assert {w: lexicon.get(w) for w in first} == first
    assert {w: lexicon.get(w) for w in ("carioca", "voga")} == {"carioca": "kaɾiˈɔkɐ", "voga": "ˈvɔɡɐ"}


def test_a_cited_row_beats_an_assumed_row(tmp_path):
    """A word that another row holds, or the patch file, keeps its row, and the sidecar counts the assumption as superseded."""
    path = tmp_path / "infopedia_assumed.tsv"
    path.write_text(f"word\tipa\tsource\nbitola\tbiˈtɔlɐ\t{SOURCE}\ncachola\tkaˈʃɔlɐ\t{SOURCE}\ngode\tˈɡɔd͡ʒi\t{SOURCE}\n",
                    encoding="utf-8")
    entries = {"bitola": "biˈtolɐ"}   # a Brazilian source gives the close vowel
    meta = {"citations": {}, "reasons": {}}
    bl.merge_assumed(entries, meta, path, frozenset({"gode"}))
    assert entries == {"bitola": "biˈtolɐ", "cachola": "kaˈʃɔlɐ"}
    assert meta["infopedia_assumed_rows"]["superseded"] == 2 and meta["infopedia_assumed_rows"]["count"] == 1
    assert list(meta["citations"]) == ["cachola"]
    bl.without_assumed(entries, meta)
    assert entries == {"bitola": "biˈtolɐ"} and "infopedia_assumed_rows" not in meta and meta["citations"] == {}


@pytest.mark.parametrize("row", [
    f"chote\tˈʃot͡ʃi\t{SOURCE}",                # the rules reading
    f"chote\tˈʃɔt͡ʃi\tInfopédia pt-PT reading",   # another source
    f"chote\tˈʃɔt͡ʃe\t{SOURCE}",                # not the rules reading with one vowel open
])
def test_the_reader_refuses_a_row_that_is_not_the_open_rules_reading(tmp_path, row):
    path = tmp_path / "infopedia_assumed.tsv"
    path.write_text("word\tipa\tsource\n" + row + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="is not the rules reading with the open vowel"):
        bl.read_assumed(path)


def words(infopedia, nilc=(), wikipron=(), michaelis=(), wiktionary=(), volp=None, held=frozenset(), bifonia=frozenset(),
          regional=()):
    as_dict = lambda found: {w: list(r) for w, r in dict(found).items()}
    return pia.candidate_words(infopedia, frozenset(), bifonia, frozenset(), held, Counter(volp or {}),
                               as_dict(wikipron), as_dict(nilc), as_dict(michaelis), as_dict(wiktionary),
                               as_dict(regional))


def test_a_sister_word_that_is_a_conflict_or_reads_close_removes_the_row():
    found, conflict, counts = words({"baitolo": ["bajˈtɔlu"], "baitola": ["bajˈtɔlɐ"]}, wikipron={"baitola": ["bajtola"]})
    assert [c["word"] for c in found if not c["drop"]] == []
    assert ("baitolo", "sister", "baitola: conflict") in conflict and ("baitola", "WikiPron", "bajtola") in conflict
    # the sister is no Infopédia headword: a Brazilian reading with the close vowel is enough
    found, conflict, _ = words({"rola": ["ˈʁɔlɐ"]}, wikipron={"rolo": ["ʁolu"]})
    assert found == [] and [(c[0], c[1]) for c in conflict] == [("rola", "sister")]
    found, conflict, _ = words({"rola": ["ˈʁɔlɐ"]}, wikipron={"rolo": ["ʁɔlu"]})
    assert [c["word"] for c in found] == ["rola"] and conflict == []


def test_a_regional_row_with_another_height_or_another_stress_removes_the_row():
    found, conflict, _ = words({"cachola": ["kɐˈʃɔlɐ"]}, regional={"cachola": ["kaʃɔˈla"]})
    assert found == [] and conflict == [("cachola", "regional row", "kaʃɔˈla")]
    found, conflict, _ = words({"cachola": ["kɐˈʃɔlɐ"]}, regional={"cachola": ["kaˈʃolɐ"]})
    assert found == [] and conflict[0][:2] == ("cachola", "regional row")
    found, conflict, _ = words({"cachola": ["kɐˈʃɔlɐ"]}, regional={"cachola": ["kaˈʃɔla"]})
    assert [c["word"] for c in found] == ["cachola"] and conflict == []


def test_a_word_that_only_its_accented_spelling_has_in_a_brazilian_source_has_no_row():
    found, conflict, _ = words({"aiatola": ["ajɐˈtɔlɐ"]}, wikipron={"aiatolá": ["ajatola"]})
    assert found == [] and conflict == [("aiatola", "Brazilian spelling differs", "aiatolá")]
    # a word with its own Brazilian entry is a word of its own: ola is the wave, olá is the greeting
    found, conflict, _ = words({"cachola": ["kɐˈʃɔlɐ"]}, wikipron={"cachola": ["kaʃɔla"], "cacholá": ["kaʃola"]})
    assert [c["word"] for c in found] == ["cachola"] and conflict == []


def test_the_generator_makes_a_candidate_from_an_open_infopedia_reading():
    found, conflict, counts = words({"chote": ["ˈʃɔtɨ"]})
    assert [(c["word"], c["ipa"], c["class"], c["covered"]) for c in found] == [("chote", "ˈʃɔt͡ʃi", "ote", False)]
    assert conflict == [] and counts[pia.STEPS[6]] == 1


@pytest.mark.parametrize("name, kwargs", [
    ("NILC", {"nilc": {"chote": ["ˈʃo.te"]}}),
    ("Michaelis", {"michaelis": {"chote": ["ˈʃoti"]}}),
    ("pt.wiktionary", {"wiktionary": {"chote": ["ˈʃot͡ʃi"]}}),
    ("WikiPron", {"wikipron": {"chote": ["ʃot͡ʃi"]}}),
    ("WikiPron both heights", {"wikipron": {"chote": ["ʃɔt͡ʃi", "ʃot͡ʃi"]}}),
    ("WikiPron whole reading", {"wikipron": {"chote": ["ʃɔtɐs", "ʃɔta"]}}),
])
def test_a_brazilian_source_that_contradicts_the_row_removes_it_and_lists_the_word(name, kwargs):
    found, conflict, counts = words({"chote": ["ˈʃɔtɨ"]}, **kwargs)
    assert [(c["word"], c["agrees"], c["drop"]) for c in found] == (
        [("chote", False, True)] if name.startswith("WikiPron") else [])
    assert [(c[0], c[1]) for c in conflict] == [("chote", name)]


def test_wikipron_agrees_when_a_reading_has_the_same_consonants_vowels_and_open_stressed_vowel():
    found, conflict, _ = words({"chote": ["ˈʃɔtɨ"]}, wikipron={"chote": ["ʃɔte", "ʃɔt͡ʃi"]})
    assert [(c["word"], c["covered"], c["agrees"], c["drop"]) for c in found] == [("chote", True, True, False)]
    assert conflict == []


@pytest.mark.parametrize("name, kwargs, infopedia", [
    ("an accent", {}, {"pó": ["ˈpɔ"]}),
    ("a nasal consonant", {}, {"tema": ["ˈtɛmɐ"]}),
    ("a form in -emos", {}, {"sopremos": ["suˈprɛmuʃ"]}),
    ("another height", {}, {"chote": ["ˈʃɔtɨ", "ˈʃotɨ"]}),
    ("the bifonia list", {"bifonia": frozenset({"chote"})}, {"chote": ["ˈʃɔtɨ"]}),
    ("two VOLP entries", {"volp": {"chote": 2}}, {"chote": ["ˈʃɔtɨ"]}),
    ("a file that holds the word", {"held": frozenset({"chote"})}, {"chote": ["ˈʃɔtɨ"]}),
    ("the rules read it open", {}, {"fé": ["ˈfɛ"]}),
    ("a loan spelling", {}, {"job": ["ˈʒɔb"]}),
])
def test_a_word_that_fails_a_test_has_no_candidate(name, kwargs, infopedia):
    assert words(infopedia, **kwargs)[0] == [], name


def candidates(classes):
    """Candidates for ``decide``: ``{class: (agree, conflict, uncovered)}``."""
    out = []
    for name, (agree, conflict, uncovered) in classes.items():
        out += [{"word": f"{name}{i}", "ipa": "", "class": name, "covered": True, "agrees": True, "drop": False}
                for i in range(agree)]
        out += [{"word": f"{name}c{i}", "ipa": "", "class": name, "covered": True, "agrees": False, "drop": True}
                for i in range(conflict)]
        out += [{"word": f"{name}u{i}", "ipa": "", "class": name, "covered": False, "agrees": False, "drop": False}
                for i in range(uncovered)]
    return out


def test_the_rest_ships_when_the_covered_words_of_the_classes_that_stay_reach_95_percent():
    found, table, summary = pia.decide(candidates({"aa": (40, 0, 3), "bb": (39, 1, 2), "cc": (10, 10, 7)}))
    assert [(r[0], r[5]) for r in table] == [("aa", "yes"), ("bb", "yes"), ("cc", "no")]
    assert {c["pool"] for c in found} == {"aa", "bb"} and summary["classes cut for a conflict share above 20 percent"] == 1


def test_only_the_classes_that_reach_95_percent_ship_when_the_pool_does_not():
    found, table, summary = pia.decide(candidates({"aa": (20, 0, 1), "bb": (22, 3, 4), "cc": (18, 2, 5), "dd": (1, 1, 9)}))
    assert [(r[0], r[1], r[2], r[5]) for r in table] == [
        ("aa", 20, 0, "yes"), ("bb", 22, 3, "no"), ("cc", 18, 2, "no"), ("other", 1, 1, "no")]
    assert {c["pool"] for c in found} == {"aa"}


def test_a_class_with_fewer_than_20_covered_words_joins_the_pool_other():
    found, table, _ = pia.decide(candidates({"aa": (19, 0, 2), "bb": (10, 0, 3), "cc": (25, 0, 1)}))
    assert [(r[0], r[5]) for r in table] == [("cc", "yes"), ("other", "yes")]
    assert {c["class"] for c in found} == {"aa", "bb", "cc"}


def test_the_docs_name_the_class_quote_the_sentence_and_hold_the_class_table():
    text = (ROOT / "docs" / "languages" / "pt-BR.md").read_text(encoding="utf-8")
    assert USER_SENTENCE in text and "assumption" in text and "infopedia_assumed.tsv" in text
    for name, agree, conflict, share, uncovered, shipped in tsv(CLASSES):
        assert re.search(rf"^\| `?{re.escape(name)}`? \| {agree} \| {conflict} \| {share} \| {uncovered} \| {shipped} \|$",
                         text, re.M), name

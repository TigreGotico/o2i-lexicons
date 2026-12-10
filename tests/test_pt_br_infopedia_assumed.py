"""The rows that assume the Infopédia pt-PT height for pt-BR: the class has its own file and a Brazilian source beats it."""
import json
import sys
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
SOURCE = "Infopédia pt-PT reading, assumed for pt-BR"
USER_SENTENCE = ("if only find a citation to a pt lect, it may still be reasonable to assume it for the others "
                 "unless something contradicts it")


def rows():
    return bl.read_assumed(INPUT)


def conflicts():
    return [line.split("\t") for line in CONFLICTS.read_text(encoding="utf-8").splitlines()[1:]]


def test_a_row_is_the_rules_reading_with_the_vowel_open_and_the_source_of_the_class():
    rules = o2i.G2P("pt-BR", expose_ambiguous_endings=False, pipeline=o2i.Pipeline(lexicon={}))
    found = rows()
    assert len(found) > 3000
    unmarked = lambda ipa: ipa.replace("ɛ", "e").replace("ɔ", "o").replace("ˈ", "")
    bad = [w for w, ipa in found.items()
           if unmarked(ipa) != unmarked(rules.transcribe(w)) or ipa == rules.transcribe(w)]
    assert bad == []
    assert {line.split("\t")[2] for line in INPUT.read_text(encoding="utf-8").splitlines()[1:]} == {SOURCE}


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


def test_a_word_that_a_brazilian_source_reads_close_is_in_the_conflict_file_and_has_no_row():
    found = rows()
    listed = conflicts()
    assert {row[1] for row in listed} == {"Michaelis", "NILC", "pt.wiktionary", "WikiPron", "WikiPron both heights"}
    assert [row[0] for row in listed if row[0] in found] == []
    # NILC reads seca close, and WikiPron gives logo both heights; Infopédia reads both open
    assert {("seca", "NILC"), ("logo", "WikiPron both heights")} <= {(row[0], row[1]) for row in listed}
    assert "seca" not in found and "logo" not in found


def test_the_words_with_no_cited_row_have_an_assumed_row_only():
    """enquete, ceratose and morna: Infopédia reads them open and no Brazilian source reads them close."""
    assert {w: rows().get(w) for w in ("enquete", "ceratose", "morna")} == {
        "enquete": "ĩˈkɛt͡ʃi", "ceratose": "seɾaˈtɔzi", "morna": "ˈmɔɾnɐ"}
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    assert {w: meta["citations"][w] for w in ("enquete", "morna")} == {
        "enquete": "Cunha & Cintra p. 40; " + SOURCE, "morna": "Cunha & Cintra p. 40; " + SOURCE}


def test_a_noun_that_is_also_a_verb_form_with_no_sourced_height_has_no_row():
    assert "peça" in pia.VERB_HOMOGRAPHS and "peça" not in rows()
    found, conflict, counts = generate({"peça": ["ˈpɛsɐ"]}, bifonia=pia.VERB_HOMOGRAPHS)
    assert found == [] and counts[pia.STEPS[3]] == 0


def test_the_counts_file_follows_the_rows():
    counts = {line.split("\t")[0]: int(line.split("\t")[1])
              for line in (SOURCES / "infopedia_assumed_counts.tsv").read_text(encoding="utf-8").splitlines()[1:]}
    assert counts[pia.STEPS[5]] == len(rows())
    assert counts["wikipron agrees"] + counts["no wikipron entry"] + counts["wikipron has no aligned e or o"] == len(rows())
    assert list(counts.values())[:6] == sorted(list(counts.values())[:6], reverse=True)


def test_the_build_merges_the_class_with_its_own_source_and_citation():
    meta = json.loads((PACKAGED / "nilc.meta.json").read_text(encoding="utf-8"))
    block = meta["infopedia_assumed_rows"]
    found = rows()
    assert block["source"] == SOURCE and block["count"] + block["superseded"] == len(found)
    assert set(block["rows"]) == {w for w in found if w in meta["citations"] and
                                  meta["citations"][w] == "Cunha & Cintra p. 40; " + SOURCE}
    assert block["superseded"] == 0
    lexicon = o2i.packaged_lexicon("pt-BR")
    assert {w: lexicon.get(w) for w in ("morna", "herege")} == {"morna": "ˈmɔɾnɐ", "herege": "eˈɾɛʒi"}


def test_a_cited_row_beats_an_assumed_row(tmp_path):
    """A word that another row holds, or the patch file, keeps its row, and the sidecar counts the assumption as superseded."""
    path = tmp_path / "infopedia_assumed.tsv"
    path.write_text(f"word\tipa\tsource\nherege\teˈɾɛʒi\t{SOURCE}\nmorna\tˈmɔɾnɐ\t{SOURCE}\ngode\tˈɡɔd͡ʒi\t{SOURCE}\n",
                    encoding="utf-8")
    entries = {"herege": "eˈɾeʒi"}   # a Brazilian source gives the close vowel
    meta = {"citations": {}, "reasons": {}}
    bl.merge_assumed(entries, meta, path, frozenset({"gode"}))
    assert entries == {"herege": "eˈɾeʒi", "morna": "ˈmɔɾnɐ"}
    assert meta["infopedia_assumed_rows"]["superseded"] == 2 and meta["infopedia_assumed_rows"]["count"] == 1
    assert list(meta["citations"]) == ["morna"]
    bl.without_assumed(entries, meta)
    assert entries == {"herege": "eˈɾeʒi"} and "infopedia_assumed_rows" not in meta and meta["citations"] == {}


@pytest.mark.parametrize("row", [
    f"pote\tˈpot͡ʃi\t{SOURCE}",                # the rules reading
    f"pote\tˈpɔt͡ʃi\tInfopédia pt-PT reading",   # another source
    f"pote\tˈpɔt͡ʃe\t{SOURCE}",                # not the rules reading with one vowel open
])
def test_the_reader_refuses_a_row_that_is_not_the_open_rules_reading(tmp_path, row):
    path = tmp_path / "infopedia_assumed.tsv"
    path.write_text("word\tipa\tsource\n" + row + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="is not the rules reading with the open vowel"):
        bl.read_assumed(path)


def generate(infopedia, nilc=(), wikipron=(), michaelis=(), wiktionary=(), volp=None, held=frozenset(), bifonia=frozenset()):
    from collections import Counter
    as_dict = lambda found: {w: list(r) for w, r in dict(found).items()}
    return pia.generate(infopedia, frozenset(), bifonia, frozenset(), held, Counter(volp or {}),
                        as_dict(wikipron), as_dict(nilc), as_dict(michaelis), as_dict(wiktionary))


def test_the_generator_makes_a_row_from_an_open_infopedia_reading():
    found, conflict, counts = generate({"pote": ["ˈpɔtɨ"]})
    assert found == [("pote", "ˈpɔt͡ʃi", SOURCE)] and conflict == []
    assert counts[pia.STEPS[5]] == 1 and counts["no wikipron entry"] == 1


@pytest.mark.parametrize("name, kwargs", [
    ("NILC", {"nilc": {"pote": ["ˈpo.te"]}}),
    ("Michaelis", {"michaelis": {"pote": ["ˈpoti"]}}),
    ("pt.wiktionary", {"wiktionary": {"pote": ["ˈpot͡ʃi"]}}),
    ("WikiPron", {"wikipron": {"pote": ["pote", "pot͡ʃi"]}}),
    ("WikiPron both heights", {"wikipron": {"pote": ["pɔte", "pote"]}}),
])
def test_a_brazilian_source_that_reads_the_vowel_close_removes_the_row_and_lists_the_word(name, kwargs):
    found, conflict, counts = generate({"pote": ["ˈpɔtɨ"]}, **kwargs)
    assert found == [] and [(c[0], c[1]) for c in conflict] == [("pote", name)]
    assert counts[pia.STEPS[4]] == 0


def test_wikipron_agrees_when_every_reading_is_open():
    found, conflict, counts = generate({"pote": ["ˈpɔtɨ"]}, wikipron={"pote": ["pɔte", "pɔt͡ʃi"]})
    assert [r[0] for r in found] == ["pote"] and conflict == [] and counts["wikipron agrees"] == 1


@pytest.mark.parametrize("name, kwargs, infopedia", [
    ("an accent", {}, {"pó": ["ˈpɔ"]}),
    ("a nasal consonant", {}, {"tema": ["ˈtɛmɐ"]}),
    ("a form in -emos", {}, {"sopremos": ["suˈprɛmuʃ"]}),
    ("another height", {}, {"pote": ["ˈpɔtɨ", "ˈpotɨ"]}),
    ("the bifonia list", {"bifonia": frozenset({"pote"})}, {"pote": ["ˈpɔtɨ"]}),
    ("two VOLP entries", {"volp": {"pote": 2}}, {"pote": ["ˈpɔtɨ"]}),
    ("a file that holds the word", {"held": frozenset({"pote"})}, {"pote": ["ˈpɔtɨ"]}),
    ("the rules read it open", {}, {"fé": ["ˈfɛ"]}),
])
def test_a_word_that_fails_a_test_has_no_row(name, kwargs, infopedia):
    assert generate(infopedia, **kwargs)[0] == [], name


def test_the_docs_name_the_class_and_quote_the_sentence():
    text = (ROOT / "docs" / "languages" / "pt-BR.md").read_text(encoding="utf-8")
    assert USER_SENTENCE in text and "assumption" in text and "infopedia_assumed.tsv" in text

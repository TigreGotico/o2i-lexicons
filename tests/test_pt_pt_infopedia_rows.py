"""The pt-PT exception file holds Infopédia rows that differ from the rules in one known way."""
import difflib
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pytest

from orthography2ipa import G2P, Pipeline, packaged_lexicon

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402
import word_rows  # noqa: E402

INPUT = ROOT / "sources" / "pt-PT" / "infopedia_rows.tsv"
PACKAGED = ROOT / "o2i_lexicons" / "data" / "pt-PT"
PATCHES = ROOT / "o2i_lexicons" / "data" / "patches" / "pt-PT"

N_HEIGHT = 76
N_PLURAL = 1473
N_X = 62
N_X_WITH_VOWEL = 49
N_X_PHONES_ONLY = 13
# The rules read an initial ex before a vowel in most words, so the file holds only exumador.
N_INITIAL_EX = 1
N_CLOSE_O = 0
N_ROWS = N_HEIGHT + N_PLURAL + N_X + N_INITIAL_EX + N_CLOSE_O

HEIGHT_SOURCE = bl.lb.PT_PT_HEIGHT_SOURCE
X_SOURCE = "value of x: Infopédia; rule pending in orthography2ipa"
EX_SOURCE = "initial ex: Infopédia; rule pending in orthography2ipa"

# What Infopédia prints for these words and the rules read otherwise
# (rules: abioto ɐˈbjɔtu, aconchego ɐkõˈʃɛɡu, abafaretes ɐbɐfɐˈɾɛtɨʃ, abateres ɐbɐˈtɛɾɨʃ).
EXPECTED = {
    "abioto": "ɐˈbjotu", "aconchego": "ɐkõˈʃeɡu",
    "abafaretes": "ɐbɐfɐˈɾetɨʃ", "abateres": "ɐbɐˈteɾɨʃ",
}
# What Infopédia prints for these words and the rules read now: the value of a written x,
# an initial ex before a vowel, and the height of a stressed mid vowel. The file holds no
# row of them.
RULES_READ = {
    "conexão": "kunɛkˈsɐ̃w̃", "abaxial": "ɐbɐkˈsjaɫ", "alexia": "ɐlɛkˈsiɐ",
    "exacerbar": "izɐsɨɾˈbaɾ", "exagerado": "izɐʒɨˈɾadu", "exame": "iˈzɐmɨ",
    "idioma": "iˈdjomɐ", "maratona": "mɐɾɐˈtonɐ",
    "sabores": "sɐˈboɾɨʃ", "mesas": "ˈmezɐʃ", "pessoas": "pɨˈsoɐʃ", "meses": "ˈmezɨʃ",
    "acertos": "ɐˈseɾtuʃ", "apertos": "ɐˈpeɾtuʃ", "aterros": "ɐˈteʁuʃ", "consertos": "kõˈseɾtuʃ",
    "enterros": "ẽˈteʁuʃ", "secos": "ˈsekuʃ",
}
# A singular that the rules read in another x than Infopédia does, as the changes
# from the rules reading to the Infopédia reading. Its plural row has the same changes.
X_SINGULARS_THE_RULES_MISREAD = {
    "exumador": [(0, "i", "e", "z")],
    "pexe": [(1, "ɛks", "eʃ", "ɨ")],
    "rexelo": [(1, "ɛksɛ", "ɨʃe", "l")],
}

VOWELS = frozenset("aɐeɛɨioɔu")
MARKS = str.maketrans("", "", "ˈˌ.")
HEIGHT_PAIRS = {("e", "ɛ"), ("ɛ", "e"), ("o", "ɔ"), ("ɔ", "o")}
X_PHONES = frozenset("ʃszkɡ")

SINGULARS = dict(line.split("\t") for line in
                 (ROOT / "sources" / "pt-PT" / "infopedia_singulars.tsv").read_text(encoding="utf-8").splitlines()[1:])

RULES = G2P("pt-PT", expose_ambiguous_endings=False, pipeline=Pipeline(lexicon={}))


def rules_of(word):
    return RULES.transcribe(word)


def plain(ipa):
    """The reading without stress marks and syllable dots, as base letters and marks."""
    return unicodedata.normalize("NFD", ipa).translate(MARKS)


def stressed_index(ipa):
    """The index in ``plain(ipa)`` of the vowel after the primary stress mark."""
    marked = unicodedata.normalize("NFD", ipa)
    start = marked.index("ˈ")
    vowel = next(i for i in range(start, len(marked)) if marked[i] in VOWELS)
    return vowel - sum(c in "ˈˌ." for c in marked[:vowel])


def stressed_char(ipa):
    return plain(ipa)[stressed_index(ipa)]


def vowels_before_stress(ipa):
    marked = unicodedata.normalize("NFD", ipa)
    return sum(c in VOWELS for c in marked[:marked.index("ˈ")])


def changes(rules, row):
    """The ``(index, rules phones, row phones, next row phone)`` of each difference of the plain readings."""
    a, b = plain(rules), plain(row)
    return [(i1, a[i1:i2], b[j1:j2], b[j2:j2 + 1]) for tag, i1, i2, j1, j2 in
            difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if tag != "equal"]


def read_rows():
    return bl.read_pt_pt_rows(INPUT)


def rows_of(source_test):
    return {w: ipa for w, (ipa, source, _) in read_rows().items() if source_test(source)}


def height_problem(word, ipa):
    """Why *ipa* is not the rules reading of *word* with its stressed vowel at the other height."""
    rules = rules_of(word)
    diff = changes(rules, ipa)
    if "ˈ" not in rules or "ˈ" not in ipa:
        return "no stress mark"
    k = stressed_index(rules)
    if len(plain(rules)) != len(plain(ipa)) or len(diff) != 1 or diff[0][0] != k:
        return f"differs from the rules at {diff}"
    if (diff[0][1], diff[0][2]) not in HEIGHT_PAIRS:
        return f"the change {diff[0][1]}>{diff[0][2]} is not a height"
    if stressed_index(ipa) != k:
        return "the stress moves"
    return None


def final_reading(word, own):
    """The Infopédia reading of a singular: its input row, or its entry in the singulars file."""
    return own.get(word) or SINGULARS[word]


def plural_problem(word, ipa, singular, singular_reading):
    """Why *ipa* is not the rules reading of the plural *word* with the height of *singular_reading*."""
    if word != bl.regular_plural(singular):
        return "not the regular plural"
    want = stressed_char(singular_reading)
    if singular.endswith("o") and want == "o":
        return "plural of an -o word with a stressed [o]"
    rules = rules_of(word)
    own = {d[:3] for d in changes(rules_of(singular), singular_reading)} & X_SINGULARS_CHANGES
    diff = [d for d in changes(rules, ipa) if d[:3] not in own]
    if len(diff) > 1:
        return f"differs from the rules at {diff}"
    if diff and ((diff[0][1], diff[0][2]) not in HEIGHT_PAIRS or diff[0][2] != want
                 or diff[0][0] != stressed_index(rules)):
        return f"the change {diff[0][1]}>{diff[0][2]} is not the height of the singular, {want}"
    if not diff and not own:
        return "the row equals the rules"
    if stressed_char(ipa) != want or vowels_before_stress(ipa) != vowels_before_stress(rules):
        return "the stress moves or the stressed vowel has not the height of the singular"
    return None


X_SINGULARS_CHANGES = {d[:3] for ds in X_SINGULARS_THE_RULES_MISREAD.values() for d in ds}

X_CHANGE = re.compile(r"([aɐeɛɨioɔu]\u0303?)?([ʃszkɡ]*)")


def x_problem(word, ipa):
    """Why *ipa* differs from the rules reading of *word* in more than the phones of its x.

    A change is a run of x phones, or a vowel followed by a run of x phones. The vowel
    is the one before the x.
    """
    rules = rules_of(word)
    if "ˈ" not in rules or "ˈ" not in ipa:
        return "no stress mark"
    if vowels_before_stress(rules) != vowels_before_stress(ipa):
        return "the stress moves to another vowel"
    diff = changes(rules, ipa)
    if not diff:
        return "the row equals the rules"
    vowel_changes = 0
    phone_changes = 0
    for _, old, new, after in diff:
        old_parts, new_parts = X_CHANGE.fullmatch(old), X_CHANGE.fullmatch(new)
        if not (old_parts and new_parts) or bool(old_parts[1]) != bool(new_parts[1]):
            return f"changes {diff}"
        if old_parts[1]:
            vowel_changes += 1
            if not (new_parts[2] or after in X_PHONES):
                return "the changed vowel is not before an x phone"
        phone_changes += old_parts[2] != new_parts[2]
    if vowel_changes > 1 or phone_changes > word.count("x"):
        return f"changes {diff}"
    return None


def pt_pt_base():
    """The packaged rows that the input does not hold."""
    rows = read_rows()
    base = {}
    for directory in (PACKAGED, PATCHES):
        for line in (directory / "infopedia.tsv").read_text(encoding="utf-8").splitlines():
            word, ipa = line.split("\t")
            if word not in rows:
                base[word] = ipa
    return base


def test_the_input_has_the_counts_of_its_classes():
    rows = read_rows()
    classes = Counter(source for _, source, _ in rows.values())
    plural = sum(n for s, n in classes.items() if s.startswith("regular plural of "))
    assert (classes[HEIGHT_SOURCE], plural, classes[X_SOURCE], classes[EX_SOURCE],
            classes[bl.lb.PT_PT_CLOSE_O_SOURCE]) == (
        N_HEIGHT, N_PLURAL, N_X, N_INITIAL_EX, N_CLOSE_O)
    assert len(rows) == N_ROWS


def test_every_url_is_an_infopedia_page():
    prefix = "https://www.infopedia.pt/dicionarios/lingua-portuguesa/"
    # The one Ciberdúvidas page is the source of the plural-keeps-close-vowel class only.
    assert [w for w, (_, source, url) in read_rows().items()
            if not url.startswith(prefix) and not (
                source == bl.lb.PT_PT_CLOSE_O_SOURCE and url == bl.lb.PT_PT_CLOSE_O_URL)] == []


def test_a_height_row_is_the_rules_reading_with_the_other_height_of_its_stressed_vowel():
    rows = rows_of(lambda s: s == HEIGHT_SOURCE)
    assert len(rows) == N_HEIGHT
    assert {w: p for w, ipa in rows.items() if (p := height_problem(w, ipa))} == {}


def test_a_plural_row_takes_the_height_of_the_stressed_vowel_of_its_singular():
    rows = read_rows()
    own = {w: ipa for w, (ipa, s, _) in rows.items() if not bl.lb.PT_PT_PLURAL.fullmatch(s)}
    base = pt_pt_base()
    problems, ends = {}, Counter()
    for word, (ipa, source, _) in rows.items():
        match = bl.lb.PT_PT_PLURAL.fullmatch(source)
        if match is None:
            continue
        singular = match.group(1)
        assert singular in own or singular not in rows
        reading = final_reading(singular, own)
        if problem := plural_problem(word, ipa, singular, reading):
            problems[word] = problem
        ends[word[-2:]] += 1
    assert problems == {}
    assert sum(ends.values()) == N_PLURAL


def test_a_close_o_row_is_a_listed_noun_or_its_plural_with_the_rules_reading_and_a_close_stressed_o():
    rows = rows_of(lambda s: s == bl.lb.PT_PT_CLOSE_O_SOURCE)
    assert len(rows) == N_CLOSE_O
    # the rules read these listed nouns close, so the file holds no row of them
    close = {"colmos": "ˈkoɫmuʃ", "subornos": "suˈboɾnuʃ"}
    assert {w: rules_of(w) for w in close} == close
    assert not (close.keys() | {"rosto"}) & read_rows().keys()
    # rosto has a word row, and the packaged lexicon reads it close
    assert word_rows.read_rows(INPUT.with_name("word_rows.tsv"))["rosto"][0] == "ˈʁoʃtu"
    engine = G2P("pt-PT", expose_ambiguous_endings=False,
                 pipeline=Pipeline(lexicon=packaged_lexicon("pt-PT", patches=True)))
    assert engine.transcribe("rosto") == "ˈʁoʃtu"
    assert {"lobo", "lobos", "molho", "molhos", "suborno"}.isdisjoint(rows)
    assert len(bl.lb.PT_PT_CLOSE_O_NOUNS) == 36
    for word, ipa in rows.items():
        assert {word, word[:-1]} & bl.lb.PT_PT_CLOSE_O_NOUNS, word
        diff = changes(rules_of(word), ipa)
        k = stressed_index(ipa)
        assert [(d[0], d[1], d[2]) for d in diff] == [(k, "ɔ", "o")], word
        assert stressed_index(rules_of(word)) == k


def test_an_x_row_differs_from_the_rules_only_in_the_phones_of_its_x_and_the_vowel_before_it():
    rows = rows_of(lambda s: s == X_SOURCE)
    assert len(rows) == N_X
    assert [w for w in rows if "x" not in w] == []
    assert {w: p for w, ipa in rows.items() if (p := x_problem(w, ipa))} == {}
    with_vowel = [w for w, ipa in rows.items()
                  if any(X_CHANGE.fullmatch(d[1])[1] for d in changes(rules_of(w), ipa))]
    assert (len(with_vowel), len(rows) - len(with_vowel)) == (N_X_WITH_VOWEL, N_X_PHONES_ONLY)


def test_the_rules_read_the_words_of_the_x_and_initial_ex_classes_that_left_the_file():
    exceptions = packaged_lexicon("pt-PT")
    assert {w: rules_of(w) for w in RULES_READ} == RULES_READ
    assert [w for w in RULES_READ if w in exceptions] == []


def test_the_initial_ex_row_is_the_rules_reading_of_exumador_with_the_initial_e_open_to_e():
    rows = rows_of(lambda s: s == EX_SOURCE)
    assert rows == {"exumador": "ezumɐˈdoɾ"}
    assert rules_of("exumador") == "izumɐˈdoɾ"
    assert changes(rules_of("exumador"), rows["exumador"]) == [(0, "i", "e", "z")]
    assert packaged_lexicon("pt-PT")["exumador"] == "ezumɐˈdoɾ"


def test_the_rules_misread_three_singulars_whose_plural_rows_keep_the_x_of_the_singular():
    own = {w: ipa for w, (ipa, _, _) in read_rows().items()}
    assert {w: changes(rules_of(w), final_reading(w, own)) for w in X_SINGULARS_THE_RULES_MISREAD} == \
        X_SINGULARS_THE_RULES_MISREAD
    rows = read_rows()
    assert {bl.regular_plural(w) for w in X_SINGULARS_THE_RULES_MISREAD} <= rows.keys()
    packaged = packaged_lexicon("pt-PT")
    assert {w: packaged[w] for w in X_SINGULARS_THE_RULES_MISREAD} == {
        "exumador": "ezumɐˈdoɾ", "pexe": "ˈpeʃɨ", "rexelo": "ʁɨˈʃelu"}


@pytest.mark.parametrize("word, wrong", [
    ("achega", "ɐˈʃɛɡɐ"),       # the rules reading itself
    ("achega", "ɐˈʃuɡɐ"),       # a vowel that is not a height
    ("achega", "ɐˈʃɛɡɐs"),      # a phone more
    ("abioto", "ɐbjoˈtu"),      # the stress moves
])
def test_the_height_guard_refuses_a_wrong_row(word, wrong):
    assert height_problem(word, wrong) is not None


@pytest.mark.parametrize("word, wrong, singular, singular_reading", [
    ("valores", "vɐˈlɔɾɨʃ", "valor", "vɐˈloɾ"),   # the rules reading: no change
    ("valores", "vɐˈloɾɨʃ", "valor", "vɐˈlɔɾ"),   # another height than the singular
    ("valores", "vɐˈloɾɨʃ", "valr", "vɐˈloɾ"),    # not the plural of that singular
    ("ovos", "ˈɔvuʃ", "ovo", "ˈovu"),             # the plural of an -o word with a stressed [o]
])
def test_the_plural_guard_refuses_a_wrong_row(word, wrong, singular, singular_reading):
    assert plural_problem(word, wrong, singular, singular_reading) is not None


@pytest.mark.parametrize("word, wrong", [
    ("conexão", "kunɛkˈsɐ̃w̃"),         # the rules reading itself
    ("conexão", "kunɛˈtsɐ̃w̃"),          # a phone that no x has
    ("conexão", "kunˈɛksɐ̃w̃"),          # the stress on another vowel
    ("conexão", "kunɛkˈsɐ̃"),           # a phone of the diphthong lost
    ("conexão", "kɐnɛkˈsɐ̃w̃"),         # a vowel change away from the x
])
def test_the_x_guard_refuses_a_wrong_row(word, wrong):
    assert x_problem(word, wrong) is not None


def test_the_packaged_exceptions_give_the_customer_words():
    exceptions = packaged_lexicon("pt-PT")
    assert {w: exceptions.get(w) for w in EXPECTED} == EXPECTED
    engine = G2P("pt-PT", expose_ambiguous_endings=False)
    assert {w: engine.transcribe(w) for w in RULES_READ} == RULES_READ


def test_the_rows_are_exceptions_with_the_class_in_the_sidecar():
    meta = json.loads((PACKAGED / "infopedia.meta.json").read_text(encoding="utf-8"))
    rows = meta["infopedia_rows"]
    assert rows["count"] == N_ROWS
    assert rows["classes"] == {"stressed mid vowel": N_HEIGHT, "regular plural": N_PLURAL,
                               "value of x": N_X, "initial ex": N_INITIAL_EX}
    assert rows["rows"]["abioto"] == HEIGHT_SOURCE
    assert rows["rows"]["abafaretes"] == "regular plural of abafarete: Infopédia; rule pending in orthography2ipa"
    assert meta["reasons"]["abioto"] == "irregular"
    assert meta["citations"]["abioto"] == (
        "Cunha & Cintra p. 40; Infopédia gives the reading "
        "(https://www.infopedia.pt/dicionarios/lingua-portuguesa/abioto)")
    assert meta["citations"]["abafaretes"] == (
        "regular plural of abafarete: Infopédia; rule pending in orthography2ipa "
        "(https://www.infopedia.pt/dicionarios/lingua-portuguesa/abafarete)")
    assert "--pt-pt-rows infopedia_rows.tsv" in meta["build_command"]
    assert not set(read_rows()) & set(pt_pt_base())


def test_the_packaged_exceptions_are_the_build_rows_plus_the_input(tmp_path):
    entries = dict(line.split("\t") for line in
                   (PACKAGED / "infopedia.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((PACKAGED / "infopedia.meta.json").read_text(encoding="utf-8"))
    rows = read_rows()
    assert {w: entries[w] for w in rows} == {w: ipa for w, (ipa, _, _) in rows.items()}
    word_rows.remove(entries, meta)
    bl.without_pt_pt_rows(entries, meta)
    assert len(entries) == 1514
    patched = frozenset(line.split("\t")[0] for line in
                        (PATCHES / "infopedia.tsv").read_text(encoding="utf-8").splitlines())
    bl.merge_pt_pt_rows(entries, meta, INPUT, patched)
    word_rows.add(entries, meta, "pt-PT", word_rows.read_rows(INPUT.with_name("word_rows.tsv")))
    bl.lb.write_lexicon(tmp_path, "infopedia", entries, meta)
    for name in ("infopedia.tsv", "infopedia.meta.json"):
        assert (tmp_path / name).read_bytes() == (PACKAGED / name).read_bytes()


def test_merge_refuses_a_word_that_the_build_emits():
    with pytest.raises(SystemExit, match="already emits 1 words"):
        bl.merge_pt_pt_rows({"abioto": "ɐˈbjotu"}, {"citations": {}, "reasons": {}, "build_command": ""}, INPUT)
    with pytest.raises(SystemExit, match="already emits 1 words"):
        bl.merge_pt_pt_rows({}, {"citations": {}, "reasons": {}, "build_command": ""}, INPUT,
                            frozenset({"abioto"}))


def test_the_reader_refuses_a_close_o_row_of_an_unlisted_noun(tmp_path):
    path = tmp_path / "infopedia_rows.tsv"
    row = f"{{}}\tˈfɔʃ\t{bl.lb.PT_PT_CLOSE_O_SOURCE}\t{bl.lb.PT_PT_CLOSE_O_URL}\n"
    path.write_text("word\tipa\tsource\turl\n" + row.format("ovos"), encoding="utf-8")
    with pytest.raises(SystemExit, match="list of p. 198"):
        bl.read_pt_pt_rows(path)
    path.write_text("word\tipa\tsource\turl\n" + row.format("gostos"), encoding="utf-8")
    assert list(bl.read_pt_pt_rows(path)) == ["gostos"]


def test_the_reader_refuses_a_duplicate_a_wrong_source_and_a_wrong_url(tmp_path):
    url = "https://www.infopedia.pt/dicionarios/lingua-portuguesa/"
    path = tmp_path / "infopedia_rows.tsv"
    head = "word\tipa\tsource\turl\n"
    line = f"sono\tˈsonu\t{HEIGHT_SOURCE}\t{url}sono\n"
    path.write_text(head + line + line, encoding="utf-8")
    with pytest.raises(SystemExit, match="lists a word twice"):
        bl.read_pt_pt_rows(path)
    path.write_text(head + f"sono\tˈsonu\tWikiPron\t{url}sono\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="has the source"):
        bl.read_pt_pt_rows(path)
    path.write_text(head + f"sono\tˈsonu\t{HEIGHT_SOURCE}\t{url}rede\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="URL"):
        bl.read_pt_pt_rows(path)
    plural = "regular plural of valor: Infopédia; rule pending in orthography2ipa"
    path.write_text(head + f"valors\tvɐˈloɾʃ\t{plural}\t{url}valor\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="singular"):
        bl.read_pt_pt_rows(path)


def test_merge_only_drops_a_row_that_left_the_input(tmp_path):
    lines = INPUT.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [line for line in lines if not line.startswith("abioto\t")]
    assert len(kept) == len(lines) - 1
    (tmp_path / "infopedia_rows.tsv").write_text("".join(kept), encoding="utf-8")
    for name in ("infopedia.tsv", "infopedia.meta.json"):
        (tmp_path / name).write_bytes((PACKAGED / name).read_bytes())
    bl.rewrite_pt_pt_rows(tmp_path, PATCHES, tmp_path / "infopedia_rows.tsv")
    entries = dict(line.split("\t") for line in
                   (tmp_path / "infopedia.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((tmp_path / "infopedia.meta.json").read_text(encoding="utf-8"))
    assert "abioto" not in entries and "abioto" not in meta["citations"] and "abioto" not in meta["reasons"]
    assert meta["infopedia_rows"]["count"] == N_ROWS - 1 and "abioto" not in meta["infopedia_rows"]["rows"]


def test_the_merge_only_option_takes_the_pt_pt_rows(tmp_path, capsys):
    for name in ("infopedia.tsv", "infopedia.meta.json"):
        (tmp_path / "pt-PT").mkdir(exist_ok=True)
        (tmp_path / "pt-PT" / name).write_bytes((PACKAGED / name).read_bytes())
        (tmp_path / "patches" / "pt-PT").mkdir(parents=True, exist_ok=True)
        (tmp_path / "patches" / "pt-PT" / name).write_bytes((PATCHES / name).read_bytes())
    bl.main(["pt-PT", "infopedia", "--merge-only", "--pt-pt-rows", str(INPUT), "--out", str(tmp_path)])
    for name in ("infopedia.tsv", "infopedia.meta.json"):
        assert (tmp_path / "pt-PT" / name).read_bytes() == (PACKAGED / name).read_bytes()


def test_a_singular_of_the_singulars_file_is_cited_has_no_row_and_is_the_rules_reading_but_for_the_height():
    rows = read_rows()
    cited = {m.group(1) for _, source, _ in rows.values() if (m := bl.lb.PT_PT_PLURAL.fullmatch(source))}
    assert len(SINGULARS) == 1426
    assert SINGULARS.keys() & rows.keys() == set()
    assert SINGULARS.keys() <= cited
    assert {w: p for w, ipa in SINGULARS.items()
            if w not in X_SINGULARS_THE_RULES_MISREAD
            and unicodedata.normalize("NFD", ipa) != unicodedata.normalize("NFD", rules_of(w))
            and (p := height_problem(w, ipa))} == {}

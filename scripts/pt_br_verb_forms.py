"""Generate the pt-BR rows of the stem-stressed verb forms with an open vowel.

    python scripts/pt_br_verb_forms.py --lexicon portuguese_pronunciation_lexicon.jsonl  # verbs and homographs
    python scripts/pt_br_verb_forms.py                                                  # the rows

The first form reads the unified pronunciation lexicon at the revision that the
header of ``sources/pt-BR/verb_infinitives.txt`` names. It writes that file (the
pt-BR Michaelis headwords in -ar, -er and -ir that a row of any region tags VERB) and
``sources/pt-BR/verb_form_homographs.tsv`` (each dictionary headword that spells a
candidate form, or the form without its final s, and has a close stressed vowel).

The second form needs no dataset. A form gets a row when ``lexicon_build.verb_form_height``
gives ``open`` for every verb that has the form, the rules of o2i read its stressed ⟨e⟩ or
⟨o⟩ close, the word is not in the bifonia list, the homograph file or the withheld list, and no packaged
pt-BR file holds it. The row is the rules reading with the stressed vowel opened.
"""
from __future__ import annotations

import argparse
import functools
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from orthography2ipa import G2P, Pipeline  # noqa: E402

import lexicon_build as lb  # noqa: E402
from o2i_lexicons.schema import validate_tsv  # noqa: E402

SOURCES = ROOT / "sources"
VERBS = SOURCES / "pt-BR" / "verb_infinitives.txt"
HOMOGRAPHS = SOURCES / "pt-BR" / "verb_form_homographs.tsv"
WITHHELD = SOURCES / "pt-BR" / "verb_form_withheld.txt"
ROWS = SOURCES / "pt-BR" / "verb_forms.tsv"
EXCLUDED = SOURCES / "pt-BR" / "verb_form_excluded.tsv"
DATA = ROOT / "o2i_lexicons" / "data"
REVISION = "23898e1437dc77e84681bb7ce5580a9b3e2d04ba"
SOURCE = "stem-stressed form of {verb}: Cunha & Cintra {pages}; rule pending in orthography2ipa"
PAGES = {"ar": "pp. 430-432", "er": "pp. 432-433", "ir": "pp. 433-434"}
U_STEM_PAGES = "pp. 435-436"
D_STEM_MODEL_PAGES = "p. 434"
D_STEM_DERIVED_PAGES = "pp. 434 and 452"
OPEN = {"e": "ɛ", "o": "ɔ"}
HEADER = ["word", "ipa", "source", "verbs"]
HOMOGRAPH_HEADER = ["word", "headword", "region", "pos", "reading"]
EXCLUDED_HEADER = ["word", "reason", "headword", "region", "pos", "reading"]
HOMOGRAPH_REASONS = ("in the bifonia list", "a dictionary headword with a close vowel", "on the withheld list")


@functools.cache
def rules_engine() -> G2P:
    return G2P("pt-BR", expose_ambiguous_endings=False, pipeline=Pipeline(lexicon={}))


def read_list(path: Path) -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]


def spelled_forms(verb: str) -> set[str]:
    """The rhizotonic present forms of *verb* with the spelling of the stem that each ending needs."""
    stem, kind = verb[:-2], verb[-2:]
    if verb.endswith("ear"):
        stem += "i"    # passear: passeio, passeie
    forms = set()
    endings = dict(lb.RHIZOTONIC_ENDINGS)[kind]
    if verb in lb.D_STEM_VERBS:
        endings += lb.D_STEM_ENDINGS
    for ending in endings:
        base = stem
        if verb in lb.D_STEM_VERBS and ending in lb.D_STEM_ENDINGS:
            base = stem[:-1] + "ç"    # peço
        if kind == "ar" and ending in ("e", "es", "em"):
            base = stem[:-1] + {"c": "qu", "g": "gu", "ç": "c"}.get(stem[-1:], stem[-1:])
        elif kind == "er" and ending in ("o", "a", "as", "am"):
            base = stem[:-1] + {"c": "ç", "g": "j"}.get(stem[-1:], stem[-1:])
        elif verb in lb.U_STEM_VERBS and ending in ("e", "es", "em"):
            at = stem.rindex("u")    # fugir: foge
            base = stem[:at] + "o" + stem[at + 1:]
        forms.add(base + ending)
    return forms


def candidate_forms(verbs: frozenset[str], known: frozenset[str]) -> dict[str, list[str]]:
    """form of a verb of *verbs* -> every verb of *known* that has it as a rhizotonic present form."""
    found = {}
    for verb in verbs:
        for form in spelled_forms(verb):
            if verb in (every := lb.rhizotonic_verb_forms(form, known)):
                found[form] = every
    return found


def pages(verb: str) -> str:
    """The pages of Cunha & Cintra that give the stem vowel of *verb*."""
    if verb in lb.D_STEM_MODEL_VERBS:
        return D_STEM_MODEL_PAGES
    if verb in lb.D_STEM_VERBS:
        return D_STEM_DERIVED_PAGES
    return U_STEM_PAGES if verb in lb.U_STEM_VERBS else PAGES[verb[-2:]]


def stressed_index(rules: str) -> int | None:
    """The index of the stressed plain ⟨e⟩ or ⟨o⟩ of *rules*, or ``None``."""
    if rules.count("ˈ") != 1:
        return None
    at = next((i for i in range(rules.index("ˈ"), len(rules)) if rules[i] in lb.VOWELS), None)
    if at is None or rules[at] not in OPEN or unicodedata.combining(rules[at + 1:at + 2] or "a"):
        return None
    after = [c for c in unicodedata.normalize("NFD", rules[at + 1:]) if c in lb.VOWELS]
    return at if len(after) == 1 else None


def written_vowel(word: str) -> str:
    return lb._VERB_ENDING_RE.search(word).group(1)


def open_reading(word: str, rules: G2P) -> str | None:
    """The rules reading of *word* with its stressed ⟨e⟩ or ⟨o⟩ open, or ``None``."""
    reading = rules.transcribe(word)
    at = stressed_index(reading)
    if at is None or reading[at] != written_vowel(word):
        return None
    return reading[:at] + OPEN[reading[at]] + reading[at + 1:]


CONJUGATIONS = {"ar": "first", "er": "second", "ir": "third"}
SOURCE_RE = re.compile(r"stem-stressed form of (\w+): Cunha & Cintra (pp?\. \d+(?:-\d+| and \d+)?); rule pending in orthography2ipa")


def row_problem(word: str, ipa: str, source: str, verbs: str) -> str | None:
    """Why the row is not a form of its verbs with the open vowel, or ``None``."""
    match = SOURCE_RE.fullmatch(source)
    listed = verbs.split(",")
    if not match or match[1] not in listed or pages(match[1]) != match[2]:
        return f"the source {source!r} does not fit the verbs {verbs}"
    if word not in spelled_forms(match[1]):
        return f"{word} is not a present form of {match[1]}"
    for verb in listed:
        if lb.verb_form_height(word, verb) != "open":
            return f"the pages do not give {word} as open in {verb}"
    if ipa != open_reading(word, rules_engine()):
        return f"{ipa} is not the rules reading of {word} with the stressed vowel open"
    return None


def generate(verbs: frozenset[str], known: frozenset[str], homographs: set[str], bifonia: frozenset[str],
             held: frozenset[str], withheld: frozenset[str] = frozenset()) -> tuple[list[tuple[str, str, str, str]], dict]:
    """The rows ``(word, ipa, source, verbs)`` and the count of each reason that a candidate has no row."""
    rules = rules_engine()
    rows, left = [], {}

    def leave(reason: str, word: str) -> None:
        left.setdefault(reason, []).append(word)

    for form, found in sorted(candidate_forms(verbs, known).items()):
        if any(lb.verb_form_height(form, verb) != "open" for verb in found):
            leave("a height that the pages do not give as open", form)
            continue
        ipa = open_reading(form, rules)
        if ipa is None:
            leave("the rules read the vowel open already, or do not stress it", form)
        elif validate_tsv(f"{form}\t{ipa}\n", "pt-BR"):
            leave("a phone outside the pt-BR inventory", form)
        elif form in bifonia:
            leave("in the bifonia list", form)
        elif form in withheld:
            leave("on the withheld list", form)
        elif form in homographs:
            leave("a dictionary headword with a close vowel", form)
        elif form in held:
            leave("a pt-BR file holds the word", form)
        else:
            verb = min(v for v in found if form in spelled_forms(v))
            rows.append((form, ipa, SOURCE.format(verb=verb, pages=pages(verb)), ",".join(sorted(found))))
    return rows, left


def excluded_rows(left: dict, evidence: list[list[str]]) -> list[list[str]]:
    """One row per word that a homograph keeps out, with the dictionary readings that make it one."""
    by_word: dict[str, list[list[str]]] = {}
    for r in evidence:
        by_word.setdefault(r[0], []).append(r[1:])
    rows = []
    for reason in HOMOGRAPH_REASONS:
        for word in left.get(reason, ()):
            rows += [[word, reason, *e] for e in by_word.get(word, [])] if reason == HOMOGRAPH_REASONS[1] \
                else [[word, reason, "", "", "", ""]]
    return sorted(rows)


def write_tsv(path: Path, header: list[str], rows: list) -> None:
    path.write_text("".join("\t".join(r) + "\n" for r in [header, *rows]), encoding="utf-8")


def read_homographs(path: Path) -> list[list[str]]:
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]


def lexicon_rows(path: Path):
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            yield json.loads(line)


def lexicon_verbs(path: Path) -> list[str]:
    """The pt-BR Michaelis headwords in -ar, -er and -ir that a row of any region tags as VERB, and the verbs of ``lexicon_build.D_STEM_VERBS`` that a row tags VERB.

    The Michaelis row has no part of speech for most of them (pesar), so the tag comes from the other rows.
    """
    headwords, tagged = set(), set()
    for r in lexicon_rows(path):
        if r["word"][-2:] in ("ar", "er", "ir") and "-" not in r["word"]:
            if r["region"] == "pt-BR" and r["michaelis_url"]:
                headwords.add(r["word"])
            if r["pos"] == "VERB":
                tagged.add(r["word"])
    return sorted(headwords & tagged | lb.D_STEM_VERBS & tagged)


def dictionary_homographs(path: Path, verbs: frozenset[str], known: frozenset[str]) -> list[list[str]]:
    """The close readings that make a candidate form a homograph.

    A dictionary headword spells the form, the form without its s, or the form in -es without its es. An adjective
    in -o with a close dictionary reading has the form as its feminine (espesso, espessa), and no row gives the
    feminine an open vowel (choco, choca). Or each row of the form, or of the form without its s, of any region,
    has a close vowel (the noun transbordo, the adjective enferma).
    """
    spellings: dict[str, set[str]] = {}
    masculines: dict[str, set[str]] = {}
    candidates = candidate_forms(verbs, known)
    for form in candidates:
        spellings.setdefault(form, set()).add(form)
        if form.endswith(("as", "es", "os")):
            spellings.setdefault(form[:-1], set()).add(form)
        if form.endswith("es"):    # flores is the plural of flor
            spellings.setdefault(form[:-2], set()).add(form)
        if form.endswith(("a", "as")):
            masculines.setdefault(form.removesuffix("s")[:-1] + "o", set()).add(form)
    singulars = {form.removesuffix("s") for form in candidates}
    found: dict[str, list[dict]] = {}
    for r in lexicon_rows(path):
        word = r["word"].lower()
        if word in spellings or word in masculines or word in singulars:
            found.setdefault(word, []).append(r)

    def height(r: dict) -> str | None:
        vowel = lb.stressed_vowel(r["ipa_narrow"])
        return "close" if vowel in ("e", "o") else "open" if vowel in ("ɛ", "ɔ") else None

    def dictionary_close(word: str) -> list[dict]:
        return [r for r in found.get(word, ())
                if (r["michaelis_url"] or r["infopedia_url"] or r["wiktionary_url"]) and height(r) == "close"]

    rows = set()

    def evidence(form: str, r: dict) -> None:
        rows.add((form, r["word"], r["region"], r["pos"] or "-", r["ipa_narrow"]))

    for word, forms in spellings.items():
        for r in dictionary_close(word):
            for form in forms:
                evidence(form, r)
    for masculine, forms in masculines.items():
        if any("ADJ" in (r["pos"] or "") for r in found.get(masculine, ())):
            for form in forms:
                if not any(height(r) == "open" for word in {form, form.removesuffix("s")} for r in found.get(word, ())):
                    for r in dictionary_close(masculine):
                        evidence(form, r)
    decided = {row[0] for row in rows}
    for form in candidates:
        own = [r for word in {form, form.removesuffix("s")} for r in found.get(word, ())]
        heights = {height(r) for r in own}
        if form not in decided and "close" in heights and "open" not in heights:
            for r in own:
                if height(r) == "close":
                    evidence(form, r)
    return [list(r) for r in sorted(rows)]


def known_verbs(verbs: frozenset[str]) -> frozenset[str]:
    """The pt-BR verbs and the pt-PT verbs in -ar and -er: a form must be open in every verb that has it."""
    return verbs | frozenset(read_list(SOURCES / "pt-PT" / "verb_infinitives.txt"))


def held_words() -> frozenset[str]:
    """The words of the packaged pt-BR files, less the rows of the verb-form input."""
    own = {line.split("\t")[0] for line in ROWS.read_text(encoding="utf-8").splitlines()[1:]} if ROWS.exists() else set()
    words = set()
    for base in (DATA / "pt-BR", DATA / "patches" / "pt-BR"):
        words |= {line.split("\t")[0] for line in (base / "nilc.tsv").read_text(encoding="utf-8").splitlines()}
    return frozenset(words - own)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lexicon", type=Path, help="the unified lexicon file; rewrites the verb list and the homograph file")
    ap.add_argument("--left-out", type=Path, help="write each word without a row, with its reason, here")
    args = ap.parse_args(argv)
    if args.lexicon:
        verbs = lexicon_verbs(args.lexicon)
        VERBS.write_text(f"# The pt-BR Michaelis headwords in -ar, -er and -ir that a row of any region tags VERB, and the verbs of D_STEM_VERBS that a row tags VERB, in "
                         f"TigreGotico/portuguese-unified-pronunciation-lexicon at {REVISION}.\n"
                         + "".join(v + "\n" for v in verbs), encoding="utf-8")
        write_tsv(HOMOGRAPHS, HOMOGRAPH_HEADER,
                  dictionary_homographs(args.lexicon, frozenset(verbs), known_verbs(frozenset(verbs))))
    verbs = frozenset(read_list(VERBS))
    homographs = {r[0] for r in read_homographs(HOMOGRAPHS)}
    bifonia = frozenset(read_list(SOURCES / "bifonia_homographs.txt"))
    rows, left = generate(verbs, known_verbs(verbs), homographs, bifonia, held_words(),
                         frozenset(read_list(WITHHELD)))
    write_tsv(ROWS, HEADER, rows)
    write_tsv(EXCLUDED, EXCLUDED_HEADER, excluded_rows(left, read_homographs(HOMOGRAPHS)))
    print(f"{len(verbs)} verbs in, {len(rows)} rows out")
    for reason, words in left.items():
        print(f"  {len(words)} candidates without a row: {reason}")
    if args.left_out:
        write_tsv(args.left_out, ["word", "reason"], [[w, r] for r, ws in left.items() for w in ws])
    return 0


if __name__ == "__main__":
    sys.exit(main())

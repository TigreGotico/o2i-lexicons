"""Generate the rows of the strong-preterite forms with an open stressed ⟨e⟩, for pt-BR.

    python scripts/strong_preterite_rows.py --lexicon portuguese_pronunciation_lexicon.jsonl   # homograph evidence
    python scripts/strong_preterite_rows.py                                                    # the rows

The first form reads the unified pronunciation lexicon and writes ``sources/<lect>/strong_preterite_homographs.tsv``
(each form whose spelling a dictionary of the lect reads close). The second form needs no dataset. It writes
``sources/<lect>/strong_preterite.tsv``.

A strong stem (fiz-, tiv-, pud-, pus-, ...) takes the endings of the pluperfect, the imperfect subjunctive and the
future subjunctive. Cunha & Cintra give the stressed ⟨e⟩ of these forms as open when they write it with an accent:
the proparoxytone rule of p. 84 («devêssemos» closed against the strong forms) and the diphthong rule of p. 87
(«pusésseis, quisésseis» open against «devêreis, escrevêsseis» closed). The row of a form without a written
accent carries that reading. The reading is the rules reading with the stressed ⟨e⟩ open.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]

import lexicon_build as lb  # noqa: E402
import open_rows as orows  # noqa: E402

#: The stem of the strong preterite of each verb. The infinitive ``pôr`` is spelled ``por`` in its compounds.
STEMS = {"ter": "tiv", "estar": "estiv", "poder": "pud", "pôr": "pus", "querer": "quis", "saber": "soub",
         "caber": "coub", "trazer": "troux", "dizer": "diss", "haver": "houv", "vir": "vi", "dar": "d",
         "fazer": "fiz"}
#: The prefixes of the compounds that take the stem of their base verb. ``ver`` and its compounds are not in
#: this class (viu, vi), and requerer, mandar, dedar are not compounds of querer or dar.
PREFIXES = {
    "ter": ("abs", "a", "con", "de", "entre", "man", "ob", "re"),
    "querer": ("bem", "ben", "mal"),
    "dizer": ("ante", "ben", "bem", "con", "contra", "des", "descon", "entre", "inter", "mal", "pre", "re"),
    "vir": ("a", "con", "inter", "pro", "re", "sobre"),
    "fazer": ("a", "contra", "des", "estupe", "lique", "mal", "per", "putre", "rare", "re", "satis", "tume"),
}
#: The compounds of ``pôr``. The verb lists hold only verbs in -ar, -er and -ir, so they are named here.
POR_COMPOUNDS = ("antepor", "compor", "contrapor", "decompor", "depor", "descompor", "dispor", "expor", "impor",
                 "indispor", "interpor", "justapor", "opor", "pospor", "predispor", "pressupor", "propor",
                 "recompor", "repor", "sobrepor", "superpor", "supor", "transpor")
ENDINGS = ("eram", "este", "estes", "era", "eras", "esse", "esses", "essem", "erem", "ermos", "eres", "er")
#: Close forms that stay without a row: ser and ir (fosse, fora, for, foram).
CONTROLS = ("fosse", "fosses", "fossem", "fora", "foras", "for", "foram")
CITATION = "Cunha & Cintra pp. 84 and 87"
SOURCE = "strong preterite of {verb}: inferred from the accent of the same tense; " + CITATION
CODES = {"pt-BR": "pt-BR", "pt-PT": "pt-PT"}
HEADER = ["word", "ipa", "source", "verbs"]
HOMOGRAPH_HEADER = ["word", "headword", "region", "pos", "reading"]


def lect_dir(code: str) -> Path:
    return orows.SOURCES / code


def verbs_of(code: str) -> dict[str, str]:
    """``{infinitive: stem}`` of the strong verbs of the lect: the bare verbs, the compounds in the verb
    list of the lect, and the compounds of ``pôr``."""
    listed = set(orows.read_list(lect_dir(code) / "verb_infinitives.txt"))
    found = {base: stem for base, stem in STEMS.items() if base != "pôr"}
    found["pôr"] = "pus"
    for base, prefixes in PREFIXES.items():
        for prefix in prefixes:
            if prefix + base in listed:
                found[prefix + base] = prefix + STEMS[base]
    for verb in POR_COMPOUNDS:
        found[verb] = verb[:-3] + "pus"
    return found


def candidate_forms(code: str) -> dict[str, list[str]]:
    """``{form: [infinitive, ...]}``. The forms in -er are no candidates in pt-PT, where a rule reads them."""
    forms: dict[str, list[str]] = {}
    for verb, stem in verbs_of(code).items():
        for ending in ENDINGS:
            if code == "pt-PT" and ending == "er":
                continue
            forms.setdefault(stem + ending, []).append(verb)
    return forms


def spellings(code: str) -> set[str]:
    """The candidate forms and the forms in -s without that s (desses is the plural of the contraction desse)."""
    forms = set(candidate_forms(code))
    return forms | {f[:-1] for f in forms if f.endswith("s")}


def generate(code: str, homographs: set[str], bifonia: frozenset[str], infinitives: frozenset[str],
             held: frozenset[str]) -> tuple[list[tuple[str, str, str, str]], dict]:
    """The rows ``(word, ipa, source, verbs)`` and the forms that each reason left without a row."""
    rows, left = [], {}

    def leave(reason: str, word: str) -> None:
        left.setdefault(reason, []).append(word)

    for form, verbs in sorted(candidate_forms(code).items()):
        ipa = orows.open_reading(form, code)
        if form.endswith("emos"):
            leave("a form in -emos", form)
        elif ipa is None:
            leave("the rules read the vowel open already, or do not stress it", form)
        elif orows.inventory_problem(form, ipa, code):
            leave("a phone outside the inventory", form)
        elif form in held:
            leave("a file holds the word", form)
        elif lb.homograph_reason(form, ipa, bifonia, infinitives):
            leave("verb or bifonia homograph", form)
        elif homographs & {form, form.removesuffix("s")}:
            leave("a dictionary headword with a close vowel", form)
        else:
            rows.append((form, ipa, SOURCE.format(verb=verbs[0]), ",".join(sorted(verbs))))
    return rows, left


def row_problem(code: str, word: str, ipa: str, source: str, verbs: str) -> str | None:
    """Why the row is not a strong-preterite form of its verbs with the open vowel, or ``None``."""
    forms = candidate_forms(code)
    listed = verbs.split(",")
    if word not in forms or sorted(forms[word]) != listed or source != SOURCE.format(verb=forms[word][0]):
        return f"{word} is not a form of {verbs} with the source {source!r}"
    if ipa != orows.open_reading(word, code):
        return f"{ipa} is not the rules reading of {word} with the stressed vowel open"
    return None


def held_words(code: str) -> frozenset[str]:
    """The words of the packaged files of the lect, less the words of the strong-preterite input."""
    source = {"pt-BR": "nilc", "pt-PT": "infopedia"}[code]
    own_path = lect_dir(code) / "strong_preterite.tsv"
    own = {r[0] for r in orows.read_rows(own_path)} if own_path.exists() else set()
    words = set()
    for base in (orows.DATA / code, orows.DATA / "patches" / code):
        words |= {line.split("\t")[0] for line in (base / f"{source}.tsv").read_text(encoding="utf-8").splitlines()}
    return frozenset(words - own)


def infinitives_of(code: str) -> frozenset[str]:
    """The verbs for the rhizotonic guard: the pt-PT list less ``not_a_verb.tsv``, as the guard test reads it."""
    not_verbs = {line.split("\t")[0] for line in orows.read_list(orows.SOURCES / "pt-PT" / "not_a_verb.tsv")}
    return frozenset(orows.read_list(orows.SOURCES / "pt-PT" / "verb_infinitives.txt")) - not_verbs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lexicon", type=Path, help="the unified lexicon file; rewrites the homograph files")
    ap.add_argument("--lect", choices=sorted(CODES), default="pt-BR", help="the lect (pt-PT needs no row)")
    ap.add_argument("--left-out", type=Path, help="write each form without a row, with its reason, here")
    args = ap.parse_args(argv)
    bifonia = frozenset(orows.read_list(orows.SOURCES / "bifonia_homographs.txt"))
    for code in (args.lect,):
        homograph_file = lect_dir(code) / "strong_preterite_homographs.tsv"
        if args.lexicon:
            orows.write_tsv(homograph_file, HOMOGRAPH_HEADER,
                            orows.dictionary_close_rows(args.lexicon, spellings(code), code))
        homographs = {r[0] for r in orows.read_rows(homograph_file)}
        rows, left = generate(code, homographs, bifonia, infinitives_of(code), held_words(code))
        orows.write_tsv(lect_dir(code) / "strong_preterite.tsv", HEADER, [list(r) for r in rows])
        print(f"{code}: {len(candidate_forms(code))} candidate forms in, {len(rows)} rows out")
        for reason, words in left.items():
            print(f"  {len(words)} forms without a row: {reason}")
        if args.left_out:
            orows.write_tsv(args.left_out.with_name(f"{args.left_out.stem}-{code}.tsv"), ["word", "reason"],
                            [[w, r] for r, ws in left.items() for w in ws])
    return 0


if __name__ == "__main__":
    sys.exit(main())

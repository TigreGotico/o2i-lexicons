"""Generate the regular plurals and the feminines of the pt-BR open-vowel rows.

    python scripts/pt_br_open_forms.py --lexicon portuguese_pronunciation_lexicon.jsonl --nilc unitex_sample_transcribed.txt
    python scripts/pt_br_open_forms.py

The first form reads the unified pronunciation lexicon and the NILC file. It writes
``sources/pt-BR/form_bases.tsv`` (each open row with its part of speech and its attested feminine) and
``sources/pt-BR/form_homographs.tsv`` (each form whose spelling a Brazilian dictionary reads close).
The second form needs no dataset. It rewrites the rows of ``sources/pt-BR/open_vowels.tsv`` whose source
is ``regular plural of <word>`` or ``feminine of <word>``.

The open vowel of a singular stays open in the plural, and the open vowel of a masculine adjective in -o stays
open in its feminine. A form of a close masculine is never made. A form with a homograph has no row.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]

import lexicon_build as lb  # noqa: E402
import open_rows as orows  # noqa: E402

SOURCES = orows.SOURCES / "pt-BR"
OPEN_VOWELS = SOURCES / "open_vowels.tsv"
BASES = SOURCES / "form_bases.tsv"
OVERRIDES = SOURCES / "form_base_overrides.tsv"
HOMOGRAPHS = SOURCES / "form_homographs.tsv"
PLURAL = "regular plural of "
FEMININE = "feminine of "
CODE = "pt-BR"
#: The keys of the sidecar that name the words of a merged input file.
#: A word whose plural is not the regular one (qualquer, quaisquer).
IRREGULAR_PLURAL = frozenset({"qualquer", "quaisquer"})
ROW_KEYS = ("open_vowel_rows", "verb_form_rows", "strong_preterite_rows", "infopedia_assumed_rows")


def merged_words(meta: dict) -> dict[str, set[str]]:
    """The words of each merged input file, by sidecar key."""
    return {key: set(meta[key]["rows"]) for key in ROW_KEYS if key in meta}


def packaged_entries() -> tuple[dict[str, str], dict[str, str], dict]:
    base = orows.DATA / CODE
    read = lambda d: dict(l.split("\t") for l in (d / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    return (read(base), read(orows.DATA / "patches" / CODE),
            json.loads((base / "nilc.meta.json").read_text(encoding="utf-8")))


def is_generated(source: str) -> bool:
    return source.startswith((PLURAL, FEMININE))


def rules_base(word: str) -> str | None:
    """The rules reading of *word* when it has the open stressed vowel, or ``None``. Such a word needs no row,
    and its plural and feminine still start from it."""
    reading = orows.rules_engine(CODE).transcribe(word)
    return reading if orows.height(reading) == "open" else None


def base_rows() -> dict[str, str]:
    """``{word: reading}`` of each open row that a plural or a feminine may start from: the hand rows of
    ``open_vowels.tsv``, the other open rows of the exception file that no input file made, and each word of
    ``form_bases.tsv`` that the rules read open.

    A form row is not a base, and a plural of a plural is not made. A feminine row is a base of its plural.
    """
    exceptions, _, meta = packaged_entries()
    rows = {w: ipa for w, ipa, source in orows.read_rows(OPEN_VOWELS)
            if not source.startswith((PLURAL, FEMININE, "rhizotonic form of "))}
    merged = set().union(*merged_words(meta).values()) if merged_words(meta) else set()
    for word, ipa in exceptions.items():
        if word not in merged and orows.height(ipa) == "open":
            rows[word] = ipa
    for word, _, _ in orows.read_rows(BASES):
        if word not in rows and (reading := rules_base(word)):
            rows[word] = reading
    return dict(sorted(rows.items()))


def plural_of(word: str) -> str | None:
    if word in IRREGULAR_PLURAL:
        return None
    if word.endswith(("a", "e", "o")) and not word.endswith("ão"):
        return word + "s"
    return word + "es" if word.endswith(("r", "z")) else None


def forms_of(word: str, ipa: str, feminine: str) -> list[tuple[str, str, str]]:
    """``(form, reading, source)`` for the plural of *word* and for its *feminine*, if it has one.

    The reading is the rules reading of the form with the stressed vowel open. A feminine keeps the
    reading of its masculine apart from the final vowel."""
    made = []
    plural = plural_of(word)
    if plural:
        made.append((plural, None, PLURAL + word))
    if feminine and ipa.endswith("u"):
        made.append((feminine, ipa[:-1] + "ɐ", FEMININE + word))
    out = []
    for form, expected, source in made:
        reading = orows.open_reading(form, CODE)
        if reading is not None and expected is None and word.endswith(("a", "e", "o")):
            # the singular row fixes the place of the stress mark (atleta aˈtlɛtɐ, atletas aˈtlɛtɐs)
            if reading.replace("ˈ", "") == (ipa + "s").replace("ˈ", ""):
                reading = ipa + "s"
        if reading is not None and (expected is None or reading == expected):
            out.append((form, reading, source))
    return out


def generate(bases: dict[str, str], evidence: dict[str, tuple[str, str]], homographs: set[str],
             bifonia: frozenset[str], infinitives: frozenset[str], held: frozenset[str],
             pinned: frozenset[str] = frozenset()) -> tuple[list[tuple[str, str, str]], dict]:
    """The rows ``(word, ipa, source)`` and the words that each reason left without a row.

    *evidence* maps a base to its parts of speech and its attested feminine. A verb form and a proper
    noun are no base. *pinned* holds shipped rows that a homograph does not remove."""
    rows: dict[str, tuple[str, str, str]] = {}
    left: dict[str, list[str]] = {}

    def leave(reason: str, word: str) -> None:
        left.setdefault(reason, []).append(word)

    queue = [(w, ipa, *evidence[w]) for w, ipa in bases.items() if w in evidence and evidence[w][0] != "-"]
    while queue:
        word, ipa, _, feminine = queue.pop(0)
        for form, reading, source in forms_of(word, ipa, feminine):
            if form in rows or form in bases:
                continue
            if form in held:
                leave("a file holds the word", form)
            elif orows.inventory_problem(form, reading, CODE):
                leave("a phone outside the pt-BR inventory", form)
            elif lb.homograph_reason(form, reading, bifonia, infinitives) and form not in pinned:
                leave("verb or bifonia homograph", form)
            elif form in homographs and form not in pinned:
                leave("a dictionary headword with a close vowel", form)
            else:
                rows[form] = (form, reading, source)
                if source.startswith(FEMININE):
                    queue.append((form, reading, "adj", ""))
    return sorted(rows.values()), left


def headwords() -> frozenset[str]:
    """The words of ``open_vowels.tsv`` whose sources include Michaelis, which lists headwords only."""
    return frozenset(w for w, _, source in orows.read_rows(OPEN_VOWELS) if "Michaelis" in source)


def parts_of_speech(lexicon: Path, nilc: Path, infinitives: frozenset[str], words: set[str]
                    ) -> dict[str, tuple[str, str]]:
    """``{word: (parts of speech, feminine)}`` of each base.

    The parts come from the NILC tags and the pt-BR rows of the unified lexicon: noun, adj, pron
    (a pronoun or a determiner), adv, num, propn, verb. The part ``-`` marks a word that is no base: a proper
    noun that the unified lexicon spells with a capital or that has no other noun or adjective reading, an
    adverb or a numeral with no noun or adjective reading, or a verb form that Michaelis does not list as a
    headword (such a word has no plural).
    When a pt-BR row of the unified lexicon gives a part of speech and none is a noun, an adjective or a
    pronoun, the word is no base, whatever NILC tags (perto is an adverb). A word that
    no pt-BR row tags keeps the NILC parts and the Michaelis headword test.
    A row of ``form_base_overrides.tsv`` (word, parts, source) comes first: its word is a base with those parts,
    because a dictionary names a word class that the unified lexicon lacks (Aulete lists exceto as an
    adjective and a noun of law, and the unified lexicon tags it as a preposition only).
    A NILC line of the plural or the feminine counts as a reading of its lemma. A word with no tag is a
    base unless it is a rhizotonic form of a verb. The feminine is the form that NILC tags as the
    feminine of the adjective in -o, or the form in -a of an adjective in -o that a pt-BR row of the
    unified lexicon tags ADJ."""
    headword_set = headwords()
    kinds: dict[str, set[str]] = {}
    feminine: dict[str, str] = {}
    tags = {"N": "noun", "A": "adj", "V": "verb", "N+Pr": "propn", "ADV": "adv"}
    unified = {"NOUN": "noun", "ADJ": "adj", "VERB": "verb", "PRON": "pron", "DET": "pron", "CONTR": "pron",
               "PROPN": "propn", "ADV": "adv", "NUM": "num"}
    for line in nilc.read_text(encoding="utf-8").splitlines():
        head, _, transcription = line.rpartition(";")
        surface, _, entry = head.partition(",")
        lemma, _, rest = entry.partition(".")
        tag, _, code = rest.partition(":")
        word = lb.lexicon_key(surface)
        if not transcription:
            continue
        if word in words:
            kinds.setdefault(word, set()).add(tags.get(tag, "pron" if tag.startswith(("PRO", "DET", "PREPX")) else ""))
        if tag in ("N", "A") and (key := lb.lexicon_key(lemma)) in words and key != word:
            kinds.setdefault(key, set()).add(tags[tag])
        if tag == "A" and code.startswith("fs") and lb.lexicon_key(lemma)[:-1] + "a" == word and lemma.endswith("o"):
            feminine[lb.lexicon_key(lemma)] = word
    tagged: dict[str, set[str]] = {}
    lower: set[str] = set()
    capital: set[str] = set()
    adjective: set[str] = set()
    for row in orows.lexicon_rows(lexicon):
        word = row["word"].lower()
        if word in words and row["region"].startswith("pt-BR"):
            kinds.setdefault(word, set()).update(unified.get(p, "") for p in (row["pos"] or "").split(","))
            tagged.setdefault(word, set()).update(unified.get(p, "") for p in (row["pos"] or "").split(",") if p)
            if "ADJ" in (row["pos"] or "").split(","):
                adjective.add(word)
            (lower if row["word"] == word else capital).add(word)
    for word in capital - lower:
        kinds.setdefault(word, set()).add("propn")
    out = {}
    overrides = {w: parts for w, parts, _ in orows.read_rows(OVERRIDES)}
    for word in sorted(words):
        if word in overrides:
            out[word] = (overrides[word], "")
            continue
        found = kinds.get(word, set()) - {""}
        listed = word in headword_set
        nominal = found & {"noun", "adj", "pron"} or listed
        verb_form = "verb" in found or bool(lb.rhizotonic_verb_forms(word, infinitives))
        # a part of speech of the unified lexicon outranks NILC
        untyped = bool(tagged.get(word)) and not tagged[word] & {"noun", "adj", "pron"}
        if untyped or ("propn" in found and (word in capital - lower or not found & {"noun", "adj"})) or (found & {"adv", "num"} and not found & {"noun", "adj"}) \
                or (verb_form and not nominal):
            out[word] = ("-", "")
        else:
            fem = feminine.get(word) or (word[:-1] + "a" if word in adjective and word.endswith("o") else "")
            out[word] = (",".join(sorted(found)) or "unknown", fem)
    return out


def evidence(lexicon: Path, nilc: Path, infinitives: frozenset[str]) -> tuple[dict, list[list[str]]]:
    """The parts of speech of the bases and the homograph evidence of every form that a base can make."""
    bases = base_rows()
    found = parts_of_speech(lexicon, nilc, infinitives, set(bases))
    forms = set()
    for word, ipa in bases.items():
        if found[word][0] == "-":
            continue
        for form, _, source in forms_of(word, ipa, found[word][1]):
            forms.add(form)
            if source.startswith(FEMININE):
                forms.add(plural_of(form))
    return found, orows.dictionary_close_rows(lexicon, forms, CODE)


def rewrite_rows(rows: list[tuple[str, str, str]]) -> None:
    """Replace the generated rows of ``open_vowels.tsv`` with *rows*."""
    kept = [r for r in orows.read_rows(OPEN_VOWELS) if not is_generated(r[2])]
    orows.write_tsv(OPEN_VOWELS, ["word", "ipa", "sources"], sorted(kept + [list(r) for r in rows]))


def held_words() -> frozenset[str]:
    exceptions, patches, meta = packaged_entries()
    own = set(meta["open_vowel_rows"]["rows"]) if "open_vowel_rows" in meta else set()
    return frozenset((set(exceptions) | set(patches)) - own)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lexicon", type=Path, help="the unified lexicon file")
    ap.add_argument("--nilc", type=Path, help="the NILC file unitex_sample_transcribed.txt")
    ap.add_argument("--left-out", type=Path, help="write each form without a row, with its reason, here")
    args = ap.parse_args(argv)
    if bool(args.lexicon) != bool(args.nilc):
        ap.error("--lexicon and --nilc go together")
    infinitives = frozenset(orows.read_list(SOURCES / "verb_infinitives.txt")
                            + orows.read_list(orows.SOURCES / "pt-PT" / "verb_infinitives.txt"))
    if args.lexicon:
        found, homographs = evidence(args.lexicon, args.nilc, infinitives)
        orows.write_tsv(BASES, ["word", "parts", "feminine"], [[w, *e] for w, e in found.items()])
        orows.write_tsv(HOMOGRAPHS, ["word", "headword", "region", "pos", "reading"], homographs)
    kept = {r[0] for r in orows.read_rows(OPEN_VOWELS) if not is_generated(r[2])}
    bases = base_rows()
    known = {w: (parts, fem) for w, parts, fem in orows.read_rows(BASES)}
    bifonia = frozenset(orows.read_list(orows.SOURCES / "bifonia_homographs.txt"))
    shipped = frozenset(line.split("\t")[2] for line in orows.read_list(orows.SOURCES / "homograph_rows_shipped.txt")
                        if line.startswith("pt-BR\texception"))
    rows, left = generate(bases, known, {r[0] for r in orows.read_rows(HOMOGRAPHS)}, bifonia, infinitives,
                          held_words() | kept, shipped)
    rewrite_rows(rows)
    print(f"{len(bases)} open rows in, {sum(1 for p, _ in known.values() if p != '-')} bases, {len(rows)} form rows out")
    for reason, words in left.items():
        print(f"  {len(words)} forms without a row: {reason}")
    if args.left_out:
        orows.write_tsv(args.left_out, ["word", "reason"], [[w, r] for r, ws in left.items() for w in ws])
    return 0


if __name__ == "__main__":
    sys.exit(main())

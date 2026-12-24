"""Build the nl-NL lexicon from the INT pronunciations of ipa-dict.

    python scripts/build_nl_int_residual.py --ipadict nl.txt \\
        --wikipron nld_latn_broad.tsv --frequencies nl_50k.txt

A candidate is a lowercase word of the INT file that the frequency list holds
and that the rules alone read wrong, in sounds or in the stressed syllable
(``prune_check.stale_entries``). The frequency list only selects words; it
gives no reading. Each INT reading is put in the spec notation
(``nl_notation.to_spec``), because a lexicon row does not pass the allophone
rules of the spec.

A candidate gets a row only when INT gives it one reading in that notation,
it is no homograph, each sound is in the spec inventory, and one of these
holds. WikiPron has the word and one of its readings has the same segments
(``second_source``). Or WikiPron has no line for the word and the word passes
the screens of ``single_reading_screen`` (``single_reading``). WikiPron has no
stress, so the stress of every row is the stress of INT.

A word of ``sources/nl-NL/refused.tsv`` gets no row: nl.wiktionary gives it
another stress or another sound than INT.

The rows of ``sources/nl-NL/wiktionary_rows.tsv`` join the exception file.
``--merge-only`` redoes only that merge.

A singular of ``sources/nl-NL/apostrophe_plurals.txt`` also gets a row for its
plural in ⟨'s⟩: the reading of the singular and [s].

"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shlex
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import orthography2ipa
from orthography2ipa.inventory import phoneme_inventory, tokenize
from orthography2ipa.lexicon import parse_lexicon_text
from orthography2ipa.version import VERSION_STR

import entry_kinds as ek
import lexicon_build as lb
import nl_notation as nl
import o2i_harness
from o2i_lexicons import PATCH_DIR
from o2i_lexicons.schema import outside_inventory

CODE = "nl-NL"
SOURCE = "ipadict"
ROWS = ROOT / "sources" / CODE / "wiktionary_rows.tsv"
EXCLUDED = ROOT / "sources" / CODE / "excluded.tsv"
REFUSED = ROOT / "sources" / CODE / "refused.tsv"
PLURALS = ROOT / "sources" / CODE / "apostrophe_plurals.txt"
PLURAL_GAP = "docs/leads.md § nl-NL plurals in ⟨'s⟩"
SOURCE_URL = "https://github.com/open-dict-data/ipa-dict/blob/master/data/nl.txt"
AGREEMENT_SOURCE = {
    "name": "wikipron",
    "version": "nld_latn_broad",
    "url": "https://github.com/CUNY-CL/wikipron/blob/master/data/scrape/tsv/nld_latn_broad.tsv",
    "licence": "CC-BY-SA-4.0",
    "accent": "Dutch, broad transcriptions of en.wiktionary",
    "normalisation": "nl_notation.to_spec on both readings, then nl_notation.segments: "
                     "no stress, one ⟨r⟩, no length on a high vowel",
}
LICENCE_STATEMENT = ("ipa-dict README, Credits: Dutch IPA data has been provided by Instituut "
                     "voor de Nederlandse Taal (INT) under a CC BY license; an automated "
                     "conversion with no manual correction of the entire set. The README "
                     "names no version of the licence.")
CONFIRMATIONS = {
    "second_source": "the segments agree with a reading of agreement_source",
    "single_reading": "INT gives the word one reading, agreement_source has no line for the "
                      "word, and no second source checks the reading",
    "plural_of_singular": "the reading of the singular, which INT confirms, and [s]; "
                          "no source reads the plural",
}
REASON_BASIS = {
    "loanword": "The citation states a letter value that only loans have.",
    "lexical_stress": "The citation states that the final stress of the word is lexical.",
    "proper_noun": "The English Wiktionary entry is a Danish male given name.",
}

#: Words with two readings by sense or by construction, which a lexicon keyed
#: by spelling cannot choose between. A verb here also covers its forms.
HOMOGRAPH_WORDS = frozenset({"appel", "appels", "appèl", "bedelen", "bedelt", "regent",
                             "regenten", "kantelen", "negeren", "negert", "verkoop", "voornaam",
                             # the enamel and e-mail; INT reads rose as rosé
                             "email", "rose"})
HOMOGRAPH_VERBS = ("voorkomen", "overkomen", "ondergaan", "doorlopen")
SEPARABLE = re.compile("(aan|door|mis|om|onder|over|voor|weer)")

#: Words that the screens of a single reading do not apply to.
REVIEWED = frozenset({"congregatie", "mysterieus"})

#: Spellings and sounds of a loan, where one INT reading is not enough: an
#: English word there has an unreliable reading.
LOAN_SPELLING = re.compile("[qxyéèêàçñ]|w[^aeiouyr]|c(?![h])|ch(?=[aou]$)|oo$|ee(?=[^a-z]|$)|sh|ck|ph|th")
LOAN_SOUNDS = re.compile("ʃ|ʒ|ɡ|ɛː|ɔː|ɑj|ɔj|dʒ")


def read_readings(path: Path, form=str) -> dict[str, list[str]]:
    readings: dict[str, list[str]] = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        word, _, ipa = line.partition("\t")
        readings[word].append(form(ipa))
    return readings


def verb_forms(infinitive: str) -> set[str]:
    """The infinitive of a verb and the forms its stem can take: as written, and
    with the long vowel of an open syllable (lopen, loop; komen, kom)."""
    if infinitive.endswith(("aan", "oen", "ien")):
        stems = {infinitive[:-1]}
    else:
        stem = infinitive[:-2]
        if len(stem) > 1 and stem[-1] == stem[-2]:
            stem = stem[:-1]
        stems = {stem}
        if re.search("(^|[^aeiou])[aeou][^aeiou]$", infinitive[:-2]):
            stems.add(stem[:-1] + stem[-2:])
        stems = {re.sub("v$", "f", re.sub("z$", "s", s)) for s in stems}
    return {infinitive, *stems, *(s if s.endswith("t") else s + "t" for s in stems)}


def homographs(readings: dict[str, list[str]]) -> frozenset[str]:
    """The listed homographs, and the forms of the prefixed words that INT gives two readings."""
    verbs = set(HOMOGRAPH_VERBS)
    verbs |= {w for w, found in readings.items() if w.endswith("en") and SEPARABLE.match(w)
              and len({r.replace(".", "") for r in found}) > 1}
    return HOMOGRAPH_WORDS.union(*map(verb_forms, verbs))


def single_reading_screen(word: str, ipa: str, rules: str) -> str | None:
    """Why one INT reading is not enough for *word*, or ``None``."""
    if len(word) < 3:
        return "one source only: a word of one or two letters"
    if LOAN_SPELLING.search(word) or LOAN_SOUNDS.search(ipa):
        return "one source only: a loan spelling or a loan sound"
    if "a" in word and ipa.count("ɛ") > rules.count("ɛ") and ipa.count("ɑ") < rules.count("ɑ"):
        return "one source only: ⟨a⟩ read [ɛ]"
    if SEPARABLE.match(word) and word.endswith(("en", "t", "de", "te")):
        return "one source only: a prefix that can be separable or not"
    return None


#: A voiced obstruent at the end of a syllable. Voicing comes only from a
#: following voiced obstruent (voetbal), so INT is wrong before another sound.
_VOICED_CODA = re.compile("([bdɡvzʒ])\\.(?!ˈ?[bdɡɣvzʒ])ˈ?(.)")


def int_error(word: str, reading: str, wikipron: list[str]) -> str | None:
    """Why the INT *reading* cannot be right for *word*, or ``None``.

    A voiced coda that WikiPron also writes (sandwich) is no error.
    """
    codas = {"".join(m.groups()) for m in _VOICED_CODA.finditer(reading)}
    if any(not any(coda in r.replace(" ", "") for r in wikipron) for coda in codas):
        return "INT writes a voiced obstruent at the end of a syllable with no voiced obstruent after it"
    if "ŋɛnt" in reading.replace(".", "") and re.search("[aeiou]ngend", word):
        return "INT writes [ɛ] in the participle ending ⟨-end⟩"
    if re.search("ng[^aeiou]", word) and not re.search("[ŋn]", reading):
        return "INT has no nasal for ⟨ng⟩"
    return None


def devoiced_z(ipa: str) -> str:
    """*ipa* with [s] for each [z] after a voiceless obstruent."""
    return re.sub("([ptkfsχʃ]ˈ?)z", r"\1s", ipa)


def base_reads_a(word: str, ipa: str, rules: str, readings: dict[str, list[str]]) -> bool:
    """Whether INT reads ⟨a⟩ as [ɛ] in *word* and not in a base of *word*
    (plannen [ˈplɛnə] beside plan [ˈplɑn])."""
    if "a" not in word or ipa.count("ɛ") <= rules.count("ɛ") or ipa.count("ɑ") >= rules.count("ɑ"):
        return False
    bases = (word[:-n] for n in range(1, 5) if len(word) - n > 2)
    return any(b in readings and not any("ɛ" in r for r in readings[b]) for b in bases)


def read_rows(path: Path) -> dict[str, dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return {r["word"]: r for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}


def merge_wiktionary_rows(entries: dict[str, str], meta: dict, path: Path) -> None:
    """Add the hand-sourced rows of *path* to the exception file."""
    rows = read_rows(path)
    for word, row in rows.items():
        entries[word] = row["ipa"]
        meta["reasons"][word] = row["reason"]
        meta["reason_basis"].setdefault(row["reason"], REASON_BASIS[row["reason"]])
        meta["citations"][word] = row["citation"]
    meta["licence"] = "CC-BY-SA-4.0"
    meta["wiktionary_rows"] = {"licence": "CC-BY-SA-4.0", "count": len(rows),
                               "scope": {w: r["scope"] for w, r in rows.items()}}


def build(args: argparse.Namespace, command: str) -> dict:
    engine = orthography2ipa.G2P(CODE, expose_ambiguous_endings=False,
                                 pipeline=orthography2ipa.Pipeline(lexicon={}))
    spec = engine.spec
    inventory = phoneme_inventory(spec)
    bench = o2i_harness.load_benchmark(args.cache)
    import prune_check

    source = read_readings(args.ipadict)
    wikipron = read_readings(args.wikipron, nl.wikipron_string)
    two_readings = homographs(source)
    refused = read_rows(args.refused)
    frequencies = [line.split()[0] for line in args.frequencies.read_text(encoding="utf-8").splitlines()]
    words = [w for w in frequencies[:args.top] if w in source]
    counts = Counter({"words of the INT file": len(source), "frequency words read": len(frequencies[:args.top]),
                      "of them in INT": len(words)})
    excluded: list[tuple[str, str, str, str]] = []
    pending: dict[str, tuple[str, str]] = {}
    agreement = Counter()
    misses: list[tuple[str, str, str]] = []

    def exclude(word: str, reason: str) -> None:
        excluded.append((word, reason, " ".join(dict.fromkeys(source[word])),
                         " ".join(dict.fromkeys(wikipron.get(word, ())))))

    for word in words:
        if len(word) < 2 or not lb.WORD_RE.match(word) or word != word.lower() \
                or not word.isalpha() or not re.search("[aeiouyáàäéèëêíïóöúü]", word):
            counts["not a lowercase word"] += 1
            continue
        if word in spec.word_exceptions:
            counts["held by the spec's word_exceptions"] += 1
            continue
        rules = engine.transcribe_word(word)
        converted = {nl.to_spec(r, word) for r in source[word]}
        if len(converted) > 1:
            exclude(word, "INT gives several readings")
            continue
        ipa = converted.pop()
        if ipa and ipa.count(nl.STRESS) != 1:
            exclude(word, "INT does not give one stressed syllable")
            continue
        if not ipa:
            exclude(word, "the ⟨n⟩ that INT drops cannot be placed")
            continue
        refs = [nl.underlying(nl.to_spec(r, word), word) for r in wikipron.get(word, ())]
        if any(nl.segments(r) == nl.segments(nl.underlying(rules, word)) for r in refs):
            agreement["words the rules read as WikiPron"] += 1
            if ipa == rules:
                agreement["converted INT equals the rules"] += 1
            elif nl.segments(ipa) == nl.segments(rules):
                agreement["same segments, other stress mark"] += 1
            else:
                misses.append((word, ipa, rules))
        if ipa == rules:
            counts["the rules give the INT reading"] += 1
            continue
        pending[word] = (ipa, rules)

    right = set(prune_check.stale_entries(CODE, {w: p[0] for w, p in pending.items()}, bench, "source"))
    counts["the rules are right under the prune comparison"] = len(right)

    entries: dict[str, str] = {}
    confirmation: dict[str, str] = {}
    kinds: dict[str, tuple[str, str]] = {}
    reasons: dict[str, str] = {}
    for word, (ipa, rules) in pending.items():
        if word in right:
            continue
        counts["candidates"] += 1
        if word in two_readings:
            exclude(word, "a homograph with two readings")
            continue
        if word in refused:
            exclude(word, "nl.wiktionary disagrees with INT")
            continue
        error = next(filter(None, (int_error(word, r, wikipron.get(word, [])) for r in source[word])), None)
        if error:
            exclude(word, error)
            continue
        outside = outside_inventory(tokenize(ipa, spec), inventory)
        if outside:
            exclude(word, f"a sound outside the spec inventory: {' '.join(sorted(set(outside)))}")
            continue
        if base_reads_a(word, ipa, rules, source):
            exclude(word, "INT reads ⟨a⟩ [ɛ] against its reading of the base word")
            continue
        if ipa != rules and nl.stressless(devoiced_z(ipa)) == nl.stressless(rules):
            exclude(word, "only [z] for [s] after a voiceless obstruent (ANS §1.3.2)")
            continue
        refs = [nl.underlying(nl.to_spec(r, word), word) for r in wikipron.get(word, ())]
        plain = nl.underlying(ipa, word)
        if refs:
            if not any(nl.segments(r) == nl.segments(plain) for r in refs):
                exclude(word, "INT disagrees with WikiPron")
                continue
            confirmation[word] = "second_source"
        else:
            reason = None if word in REVIEWED else single_reading_screen(word, plain, rules)
            if reason:
                exclude(word, reason)
                continue
            confirmation[word] = "single_reading"
        entries[word] = ipa
        kind, note, reason = ek.nl_nl_kind(word, rules, ipa)
        kinds[word], reasons[word] = (kind, note), reason

    for noun in args.plurals.read_text(encoding="utf-8").split():
        plural = noun + "'s"
        converted = {nl.to_spec(r, noun) for r in source.get(noun, ())}
        singular = entries.get(noun) or engine.transcribe_word(noun)
        if {nl.stressless(r) for r in converted} != {nl.stressless(singular)}:
            exclude_plural = "a plural in ⟨'s⟩: INT does not confirm the reading of the singular"
        elif plural in spec.word_exceptions or engine.transcribe_word(plural) == singular + "s":
            counts["plurals that the rules or the spec read right"] += 1
            continue
        else:
            entries[plural] = singular + "s"
            confirmation[plural] = "plural_of_singular"
            kinds[plural], reasons[plural] = ("patch", PLURAL_GAP), "unclassified"
            continue
        excluded.append((plural, exclude_plural, " ".join(dict.fromkeys(source.get(noun, ()))), ""))

    bad = [w for w, ipa in entries.items() if w in source
           and all(nl.against_source(ipa, engine.transcribe_word(w), r) for r in source[w])]
    if bad:
        raise ValueError(f"rows that change voicing or nasal place against INT: {bad}")

    used = set(reasons.values()) - {"unclassified"}
    meta = {
        "code": CODE,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "source_sha256": lb_sha256(args.ipadict),
        "tier": bench.provenance_for(SOURCE, CODE),
        "licence": "CC-BY-4.0",
        "licence_statement": LICENCE_STATEMENT,
        "build_command": command,
        "o2i_version": VERSION_STR,
        "stress": "source",
        "reasons": reasons,
        "reason_basis": {r: REASON_BASIS[r] for r in sorted(used)},
        "agreement_source": {**AGREEMENT_SOURCE, "sha256": lb_sha256(args.wikipron)},
        "confirmation": confirmation,
        "confirmation_basis": dict(CONFIRMATIONS),
    }
    report = {"counts": dict(counts), "agreement": dict(agreement), "agreement_misses": misses,
              "excluded": dict(Counter(r for _, r, _, _ in excluded))}
    for kind, (part, part_meta) in ek.split(entries, meta, kinds).items():
        if kind == "exception":
            merge_wiktionary_rows(part, part_meta, args.rows)
        out_dir = args.out / CODE if kind == "exception" else args.out / PATCH_DIR / CODE
        lb.write_lexicon(out_dir, SOURCE, part, part_meta)
        report[kind] = {"entries": len(part),
                        "confirmation": dict(Counter(part_meta["confirmation"].values()))}
    args.excluded.write_text("word\treason\tipadict\twikipron\n" + "".join(
        "\t".join(row) + "\n" for row in sorted(excluded)), encoding="utf-8")
    return report


def lb_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ipadict", type=Path, help="data/nl.txt of open-dict-data/ipa-dict")
    ap.add_argument("--wikipron", type=Path, help="nld_latn_broad.tsv of WikiPron")
    ap.add_argument("--frequencies", type=Path, help="a word list, most frequent first")
    ap.add_argument("--top", type=int, help="read only this many words of the frequency list")
    ap.add_argument("--rows", type=Path, default=ROWS)
    ap.add_argument("--refused", type=Path, default=REFUSED)
    ap.add_argument("--plurals", type=Path, default=PLURALS)
    ap.add_argument("--out", type=Path, default=ROOT / "o2i_lexicons" / "data")
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--excluded", type=Path, default=EXCLUDED)
    ap.add_argument("--report", type=Path)
    ap.add_argument("--merge-only", action="store_true", help="redo only the merge of --rows")
    args = ap.parse_args(argv)
    if args.merge_only:
        out_dir = args.out / CODE
        entries = parse_lexicon_text((out_dir / f"{SOURCE}.tsv").read_text(encoding="utf-8"))
        meta = json.loads((out_dir / f"{SOURCE}.meta.json").read_text(encoding="utf-8"))
        merge_wiktionary_rows(entries, meta, args.rows)
        lb.write_lexicon(out_dir, SOURCE, entries, meta)
        return 0
    if not (args.ipadict and args.wikipron and args.frequencies):
        ap.error("--ipadict, --wikipron and --frequencies are required")
    paths = [f"{flag} {shlex.quote(path.name)}" for flag, path in
             (("--ipadict", args.ipadict), ("--wikipron", args.wikipron),
              ("--frequencies", args.frequencies))]
    top = f" --top {args.top}" if args.top else ""
    report = build(args, f"python scripts/build_nl_int_residual.py {' '.join(paths)}{top}")
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "agreement_misses"},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

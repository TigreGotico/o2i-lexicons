"""Build the English lexicons from pronouncing dictionaries.

    python scripts/build_english_lexicon.py en-GB --dictionary britfone.main.3.0.1.csv
    python scripts/build_english_lexicon.py en-US --dictionary cmudict.dict

en-GB reads Britfone and en-US reads CMUdict, each at a pinned commit. Each
reading is put in the notation of the spec (``en_notation``), with its primary
stress only. The first reading with one primary stress is the entry, so a weak
form without stress never is. A word gets an entry only when the rules alone
read it unlike every such reading, in sounds or in the stressed syllable
(``prune_check.stale_entries``). A word of the spec's ``word_exceptions`` and a
homograph get none. A word whose WikiPron reading has the sounds of the rules
and not those of the dictionary gets none either. No word is held back because
other words share its pattern.

The en-GB files also keep the WikiPron rows of ``sources/en-GB/wikipron`` for
the words that Britfone does not hold. ``build_lexicon.py en-GB wikipron --out
sources/en-GB/wikipron`` makes those rows.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from orthography2ipa import G2P, Pipeline, get as get_spec  # noqa: E402
from orthography2ipa.inventory import phoneme_inventory, tokenize  # noqa: E402
from orthography2ipa.lexicon import parse_lexicon_text  # noqa: E402
from orthography2ipa.version import VERSION_STR  # noqa: E402

import en_notation as en  # noqa: E402
import lexicon_build as lb  # noqa: E402
import o2i_harness  # noqa: E402
import prune_check  # noqa: E402
from o2i_lexicons import PATCH_DIR  # noqa: E402
from o2i_lexicons.schema import EVERY_WORD, outside_inventory  # noqa: E402

SOURCES = {
    "en-GB": {
        "source": "britfone",
        "source_url": "https://raw.githubusercontent.com/JoseLlarena/Britfone/"
                      "1062be14adc96c358f2087ac5449d72130c7a6f4/britfone.main.3.0.1.csv",
        "source_sha256": "59f197e98520856d1cc88e380beb54e4314d8712efc4d588b6778819c502d920",
        # The licence of the merged file: Britfone is MIT, the WikiPron rows CC BY-SA 4.0.
        "licence": "CC-BY-SA-4.0",
    },
    "en-US": {
        "source": "cmudict",
        "source_url": "https://raw.githubusercontent.com/cmusphinx/cmudict/"
                      "74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict",
        "source_sha256": "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22",
        "licence": "BSD-2-Clause",
    },
}
#: The WikiPron files that check a dictionary reading, at the commit of the en-GB rows.
CHECK_URL = ("https://raw.githubusercontent.com/CUNY-CL/wikipron/"
             "d282e848a211ea31cfd730f0ced8bc8cdab9e83d/data/scrape/tsv/")
CHECKS = {
    "en-GB": ("eng_latn_uk_broad.tsv",
              "f8ca476aa2e96cb22cafbf9099d689b5902a9d321579055081909b2eeafa1b8d"),
    "en-US": ("eng_latn_us_broad.tsv",
              "f304b8f0565466e8abfe4c04a30d99421e1590d2aa17c4a08ebfa5942c587e75"),
}
HETERONYMS = ROOT / "sources" / "en" / "heteronyms.txt"
WIKIPRON = ROOT / "sources" / "en-GB" / "wikipron"
#: Words of the heteronym list whose dictionary readings no sense or part of
#: speech chooses between in running text: free variants (with, process,
#: research, detail, clothes, outside, the names andrea and evelyn), the weak
#: form of a closed-class word (can), and words whose other sense is a name or a
#: rare word (fine, reading, us, won). Only the first reading counts for them.
NOT_BY_SENSE = frozenset("andrea can clothes detail evelyn fine outside process reading "
                         "research us with won".split())
#: Homographs of the list with one dictionary reading, so no pair of readings
#: shows them: CMUdict has row in a line only, and not row, a quarrel.
ONE_READING_OF_TWO = frozenset({"row"})
#: CMUdict has only [s] here. WikiPron also has [z], the reading of the rules.
RIGHT_IN_THE_RULES = {"en-US": frozenset({"houses"})}
#: CMUdict entries with a typing error: pigmented and interpolate with no [n],
#: animating with a final [ɡ], kilometre with the sounds of another word.
TYPING_ERRORS = {"en-US": frozenset({"animating", "antinomy", "interpolate", "interpolated", "interpolation",
                                     "interpolations", "kilometre", "kilometres", "pigmented", "writhed"})}
_NUCLEUS = re.compile("a[ɪʊ]|eɪ|[oə]ʊ|ɔɪ|[ɪʊɛ]ə|[aeiouæɑɒɔəɚɛɜɝɪʊʌ]")
NAME_CITATION = ("Britfone 3.0.1 gives the reading; the WikiPron headword of the word is "
                 "a name or an acronym")


def britfone_dictionary(text: str) -> dict[str, list[en.Reading]]:
    return {word: [r for r in (en.britfone_phones(f, word) for f in found) if r]
            for word, found in lb.britfone_readings(text).items()}


def cmudict_dictionary(text: str) -> dict[str, list[en.Reading]]:
    out: dict[str, list[en.Reading]] = {}
    for line in text.splitlines():
        fields = line.split("#")[0].split()
        if not fields:
            continue
        readings = out.setdefault(lb.lexicon_key(re.sub(r"\(\d+\)$", "", fields[0])), [])
        if reading := en.arpabet_phones(fields[1:]):
            readings.append(reading)
    return out


def differ_by_sense(readings: list[en.Reading]) -> bool:
    """Whether the readings differ in more than an unstressed weak vowel."""
    return len({(tuple("ə" if p in ("ɪ", "i") and n != stressed else p
                       for n, p in enumerate(phones)), stressed)
                for phones, stressed in readings}) > 1


def inflection_of_homograph(word: str, dictionary: dict[str, list[en.Reading]],
                            heteronyms: frozenset[str]) -> bool:
    """Whether *word* is an inflection that is as ambiguous as its base.

    The ⟨s⟩ form of a homograph is a noun or a verb (contents, rows). Another
    form is a verb form only (abusing), so it is ambiguous when it has two
    readings itself, or when both words of the base are verbs (rowed).
    """
    if word in NOT_BY_SENSE:
        return False
    for ending in ("'s", "s", "es", "ed", "d", "ing", "er", "ers"):
        base = word.removesuffix(ending)
        for stem in (base, base + "e"):
            if base == word or stem not in heteronyms or stem in NOT_BY_SENSE:
                continue
            if stem in ONE_READING_OF_TWO:
                return True
            if not differ_by_sense(dictionary.get(stem, [])):
                continue
            if ending in ("'s", "s", "es") or differ_by_sense(dictionary[word]):
                return True
    return False


def stressed_nucleus(ipa: str) -> tuple[int, int]:
    """The place of the stressed nucleus and the number of nuclei. A diphthong is one."""
    return len(_NUCLEUS.findall(ipa.split("ˈ")[0])), len(_NUCLEUS.findall(ipa))


def refuted(code: str, entries: dict[str, str], gold: dict[str, list[str]], bench) -> list[str]:
    """The words of *entries* whose *gold* has the sounds of the rules and not those of the entry.

    WikiPron marks no stress, so it refutes nothing where the rules stress
    another vowel than the entry. A weak vowel or a length mark is no difference.
    """
    norm = prune_check.normaliser(code, bench)
    engine = G2P(code, expose_ambiguous_endings=False, pipeline=Pipeline(lexicon={}))

    def fold(ipa: str) -> str:
        return norm(ipa).replace("ː", "").replace("ɪ", "ə")

    def stressed_alike(word: str, ipa: str) -> bool:
        rules, entry = norm(engine.transcribe_word(word), False), norm(ipa, False)
        return lb.same_stress(rules, entry) or stressed_nucleus(rules) == stressed_nucleus(entry)

    unlike = {w: gold[w] for w, ipa in entries.items()
              if w in gold and fold(ipa) not in {fold(g) for g in gold[w]} and stressed_alike(w, ipa)}
    out: set[str] = set()
    for n in range(max(map(len, unlike.values()), default=0)):
        nth = {w: g[n] for w, g in unlike.items() if len(g) > n}
        out.update(prune_check.stale_entries(code, nth, bench, "rules"))
    return sorted(out)


def select(code: str, dictionary: dict[str, list[en.Reading]], heteronyms: frozenset[str],
           bench, gold: dict[str, list[str]]) -> tuple[dict[str, str], dict]:
    """The entries that *dictionary* gives *code*, and the report of the selection."""
    spec = get_spec(code)
    inventory = phoneme_inventory(spec)
    listed = lb.HOMOGRAPHS[code]
    counts = Counter({"words of the dictionary": len(dictionary)})
    homographs, contradictions, pending = [], {}, {}
    for word, found in sorted(dictionary.items()):
        if not lb.WORD_RE.match(word):
            counts["not a word of letters"] += 1
            continue
        readings = list(dict.fromkeys(en.to_ipa(r, spec.stress) for r in found))
        if word in spec.word_exceptions:
            counts["held by the spec's word_exceptions"] += 1
            held = spec.word_exceptions[word].replace("ˈ", "")
            if readings and held not in {r.replace("ˈ", "") for r in readings}:
                contradictions[word] = [spec.word_exceptions[word], *readings]
        elif not readings:
            counts["no reading with one primary stress"] += 1
        elif word in listed or (word in heteronyms and word not in NOT_BY_SENSE
                                and (word in ONE_READING_OF_TWO or differ_by_sense(found))) \
                or inflection_of_homograph(word, dictionary, heteronyms):
            counts["homograph"] += 1
            homographs.append(word)
        else:
            pending[word] = readings[:1] if word in NOT_BY_SENSE else readings

    right: set[str] = set()
    for n in range(max(map(len, pending.values()), default=0)):
        nth = {w: r[n] for w, r in pending.items() if len(r) > n and w not in right}
        right.update(prune_check.stale_entries(code, nth, bench, "source"))
    counts["the rules give a dictionary reading"] = len(right)

    right |= RIGHT_IN_THE_RULES.get(code, frozenset()) | TYPING_ERRORS.get(code, frozenset())
    entries = {}
    for word, readings in pending.items():
        if word in right:
            continue
        if outside_inventory(tokenize(readings[0], spec), inventory):
            counts["a sound outside the spec inventory"] += 1
            continue
        entries[word] = readings[0]
    against = refuted(code, entries, gold, bench)
    counts["WikiPron has the reading of the rules"] = len(against)
    for word in against:
        del entries[word]
    counts["entries from the dictionary"] = len(entries)
    return entries, {"counts": dict(counts), "homographs": homographs,
                     "refuted": against,
                     "word_exceptions_contradicted": contradictions}


def wikipron_rows(kind: str, held: set[str], bench) -> tuple[dict[str, str], dict]:
    """The WikiPron rows of *kind* for the words that *held* lacks, and their sidecar."""
    root = WIKIPRON / "en-GB" if kind == "exception" else WIKIPRON / PATCH_DIR / "en-GB"
    entries = parse_lexicon_text((root / "wikipron.tsv").read_text(encoding="utf-8"))
    meta = json.loads((root / "wikipron.meta.json").read_text(encoding="utf-8"))
    spec = get_spec("en-GB")
    kept = {w: ipa for w, ipa in entries.items()
            if w not in held and w not in spec.word_exceptions and w not in lb.HOMOGRAPHS["en-GB"]}
    stale = set(prune_check.stale_entries("en-GB", kept, bench, "source"))
    return {w: ipa for w, ipa in kept.items() if w not in stale}, meta


def sidecar(code: str, kind: str, command: str, tier: str) -> dict:
    notes = "citations" if kind == "exception" else "gaps"
    return {**SOURCES[code], "code": code, "kind": kind, "tier": tier, "build_command": command,
            "o2i_version": VERSION_STR, "stress": "source", "reasons": {}, "reason_basis": {},
            notes: {}}


def build(code: str, dictionary: dict[str, list[en.Reading]], command: str, bench,
          heteronyms: frozenset[str], gold: dict[str, list[str]], out: Path) -> dict:
    entries, report = select(code, dictionary, heteronyms, bench, gold)
    tier = "lexicon-derived"
    parts = {kind: ({}, sidecar(code, kind, command, tier)) for kind in ("exception", "patch")}
    names: dict[str, str] = {}
    if code == "en-GB":
        for kind, (part, meta) in parts.items():
            rows, source = wikipron_rows(kind, set(dictionary), bench)
            part.update(rows)
            key = "citations" if kind == "exception" else "gaps"
            meta["reasons"] = {w: source["reasons"][w] for w in rows}
            meta["reason_basis"] = source["reason_basis"]
            meta[key] = {w: source[key][w] for w in rows}
            meta["wikipron_rows"] = {
                "licence": source["licence"], "source_url": source["source_url"],
                "source_sha256": source["source_sha256"], "tier": source["tier"],
                "second_source": "none: Britfone does not hold these words",
                "words": sorted(rows)}
            report[f"WikiPron {kind} rows"] = len(rows)
            if kind == "exception":
                names = json.loads((WIKIPRON / "en-GB" / "wikipron.meta.json")
                                   .read_text(encoding="utf-8"))["reasons"]

    for kind, (part, meta) in parts.items():
        key = "citations" if kind == "exception" else "gaps"
        mine = {w: ipa for w, ipa in entries.items() if (w in names) == (kind == "exception")}
        part.update(mine)
        if kind == "exception":
            if mine:
                meta[key][EVERY_WORD] = NAME_CITATION
                meta["reasons"].update({w: names[w] for w in mine})
        else:
            meta[key][EVERY_WORD] = f"lead: {code} spelling rules not audited"
            meta["reasons"][EVERY_WORD] = "unclassified"
        used = set(meta["reasons"].values()) - {"unclassified"}
        meta["reason_basis"] = {r: meta["reason_basis"].get(r) or lb.reason_basis(code, r)
                                for r in sorted(used)}
        directory = out / code if kind == "exception" else out / PATCH_DIR / code
        lb.write_lexicon(directory, SOURCES[code]["source"], part, meta)
        report[f"{kind} entries"] = len(part)
    return report


def read_word_list(path: Path) -> frozenset[str]:
    return frozenset(line for line in path.read_text(encoding="utf-8").splitlines()
                     if line and not line.startswith("#"))


def read_check(code: str, cache: Path) -> dict[str, list[str]]:
    """The WikiPron readings that check *code*, by word."""
    name, sha256 = CHECKS[code]
    path = cache / "gold" / name
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(CHECK_URL + name, path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha256:
        raise SystemExit(f"{path} is not the file at {CHECK_URL}{name}")
    out: dict[str, list[str]] = {}
    for line in data.decode("utf-8").splitlines():
        word, reading = line.split("\t")[:2]
        out.setdefault(lb.lexicon_key(word), []).append(reading.replace(" ", ""))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("code", choices=SOURCES)
    ap.add_argument("--dictionary", type=Path, required=True,
                    help="britfone.main.3.0.1.csv for en-GB, cmudict.dict for en-US")
    ap.add_argument("--heteronyms", type=Path, default=HETERONYMS)
    ap.add_argument("--out", type=Path, default=ROOT / "o2i_lexicons" / "data")
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    data = args.dictionary.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCES[args.code]["source_sha256"]:
        raise SystemExit(f"{args.dictionary} is not the file at {SOURCES[args.code]['source_url']}")
    read = britfone_dictionary if args.code == "en-GB" else cmudict_dictionary
    report = build(args.code, read(data.decode("utf-8")),
                   f"python scripts/build_english_lexicon.py {args.code} --dictionary {args.dictionary.name}",
                   o2i_harness.load_benchmark(args.cache), read_word_list(args.heteronyms),
                   read_check(args.code, args.cache), args.out)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k not in ("homographs", "refuted")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

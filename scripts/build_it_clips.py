"""Build the it-IT lexicon from the CLIPS pronunciation lexicon.

    python scripts/build_it_clips.py --clips clips_it_<revision>.tsv \\
        --wikipron ita_latn_broad.tsv

An entry is the reading of the rules with the values that Italian spelling does
not fix taken from CLIPS (``it_notation.transfer``): the height of ⟨e o⟩ and the
stressed vowel always, a glide or a vowel and the value of ⟨z⟩ only when
WikiPron agrees. A word gets an entry when ``prune_check.stale_entries`` finds
that this reading differs from the rules.

WikiPron confirms an entry (``second_source``) when one of its readings has the
same values (``it_notation.features``). When WikiPron has no line for the word,
the entry rests on CLIPS (``single_reading``). When it has the word and no
reading agrees, the word goes to ``sources/it-IT/excluded.tsv``. WikiPron has
no stress, so the stress of every entry is the stress of CLIPS.

A word with two CLIPS readings that differ in one of these values is a possible
homograph. It gets an entry only when WikiPron agrees with exactly one of them.

A word of the frequency list that CLIPS lacks gets the reading of its host when
it is a verb with an enclitic (guardami) or a word that lost a final ⟨e⟩
(signor), because neither moves the stress (``derived``).

A word of ``sources/it-IT/withheld.tsv`` gets no entry, because its CLIPS reading is wrong. The file
gives the reason.

A word of the spec's ``word_exceptions`` gets no entry: the entry would replace the cited reading.

"""
from __future__ import annotations

import argparse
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
from orthography2ipa.stress import syllabify_for_mark
from orthography2ipa.version import VERSION_STR

import it_notation as it
import lexicon_build as lb
import o2i_harness
from o2i_lexicons import PATCH_DIR
from o2i_lexicons.schema import EVERY_WORD, outside_inventory

CODE = "it-IT"
SOURCE = "clips"
SOURCES = ROOT / "sources" / CODE
EXCLUDED = SOURCES / "excluded.tsv"
WITHHELD = SOURCES / "withheld.tsv"
SPEC_CONFLICTS = SOURCES / "spec_conflicts.tsv"
SOURCE_URL = ("https://huggingface.co/datasets/TigreGotico/clips-italian-lexicon-ipa/"
              "tree/{revision}")
AGREEMENT_SOURCE = {
    "name": "wikipron",
    "version": "ita_latn_broad",
    "url": "https://github.com/CUNY-CL/wikipron/blob/master/data/scrape/tsv/ita_latn_broad.tsv",
    "licence": "CC-BY-SA-4.0",
    "accent": "Italian, broad transcriptions of en.wiktionary",
    "normalisation": "it_notation.features on both readings: the height of each ⟨e o⟩, a "
                     "glide or a vowel for each ⟨i u⟩ and [ts] or [dz] for each ⟨z⟩",
}
CONFIRMATIONS = {
    "second_source": "a reading of agreement_source has the heights, glides and ⟨z⟩ values "
                     "of the source reading",
    "single_reading": "agreement_source has no line for the word, so no second source checks "
                      "the reading; a glide or a vowel and the value of ⟨z⟩ are those of the "
                      "rules, except at the stressed vowel",
    "enclitic": "CLIPS lacks the form; it has the stress and the values of its verb, because an "
                "enclitic pronoun does not move the stress",
    "truncated": "CLIPS lacks the form; it has the stress and the values of the full word, "
                 "which ends in ⟨e⟩",
}
#: One note covers every entry. It names the statement behind each class.
CITATION = ("Canepari 2026 (DìPIn): the height of a stressed ⟨e o⟩ is found word by word in a "
            "dictionary (§3.1, p. 79), and so is [ts] or [dz] for ⟨z zz⟩ (§3.4.1, p. 87). "
            "Proparoxytone stress is lexical, and stress decides between a diphthong and a "
            "hiatus of a high vowel (Bertinetto & Loporcaro 2005, p. 139).")
REASON_BASIS = {
    "irregular": "The citation states that the spelling does not give the height of the vowel, "
                 "the value of ⟨z⟩ or the hiatus of the word.",
    "lexical_stress": "The citation states that the stressed syllable of the word is lexical.",
}


def mark(reading: list[it.Sound], rules_mark: bool, stress_rules) -> str:
    """The reading as IPA, with the mark where the o2i rules put it: before the
    syllable, or before the vowel itself in a hiatus."""
    plain = "".join(s.text for s in reading)
    if not rules_mark or not any(s.stressed for s in reading):
        return plain
    index = next(i for i, s in enumerate(reading) if s.stressed)
    vowel = len("".join(s.text for s in reading[:index]))
    if index and reading[index - 1].text in it.VOWELS:
        cut = vowel
    else:
        cut = 0
        for syllable in syllabify_for_mark(plain, stress_rules):
            if cut + len(syllable) > vowel:
                break
            cut += len(syllable)
    return plain[:cut] + it.STRESS + plain[cut:]


def read_clips(path: Path) -> dict[str, list[str]]:
    """The readings of each word. A key that ends in an apostrophe writes a final
    accent as ⟨'⟩, which is not standard spelling."""
    readings: dict[str, list[str]] = defaultdict(list)
    with path.open(encoding="utf-8") as f:
        next(f)
        for line in f:
            word, ipa = line.split("\t", 2)[:2]
            if word == word.lower() and lb.WORD_RE.match(word) and not word.endswith("'"):
                readings[word].append(ipa)
    return readings


def read_wikipron(path: Path) -> dict[str, list[str]]:
    readings: dict[str, list[str]] = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        word, _, ipa = line.partition("\t")
        readings[word].append(ipa)
    return readings


def spec_conflicts(spec, clips: dict, wikipron: dict) -> list[tuple[str, str, str, str]]:
    """The ``word_exceptions`` of the spec that neither source agrees with."""
    rows = []
    for word, ipa in sorted(spec.word_exceptions.items()):
        if word not in clips or word not in wikipron:
            continue
        own = it.sounds(ipa)
        features, stress = it.features(own), it.stress_position(own)
        in_clips = any((it.features(r), it.stress_position(r)) == (features, stress)
                       for r in map(it.sounds, clips[word]))
        in_wikipron = any(it.agrees(own, r) for r in wikipron[word])
        if not (in_clips or in_wikipron):
            rows.append((word, ipa, " ".join(clips[word]), " ".join(wikipron[word])))
    return rows


#: A pronoun after an imperative or an infinitive.
_ENCLITIC = re.compile("(?:(?:me|te|ce|ve|se|glie)(?:lo|la|li|le|ne)|mi|ti|ci|vi|si|lo|la|li|le|ne|gli)$")


def derived(word: str, clips: dict[str, list[str]]) -> tuple[str, str, str] | None:
    """The host of a form that CLIPS lacks, a CLIPS reading for the form, and the
    kind of the form. The reading holds the values and the stress of the host."""
    if word[-1] in "rln" and len(clips.get(word + "e", ())) == 1 and clips[word + "e"][0][-1] == "e":
        return word + "e", clips[word + "e"][0][:-1], "truncated"
    found = _ENCLITIC.search(word)
    if not found:
        return None
    stem, clitic = word[:found.start()], found.group()
    host = stem + "e" if stem.endswith("r") else stem
    if len(stem) < 3 or stem[-1] not in "aeir" or len(clips.get(host, ())) != 1:
        return None
    reading = clips[host][0]
    if stem != host:
        reading = reading[:-1]
    if it.STRESS not in reading:
        return None
    return host, reading + clitic.replace("gli", "ʎ" if clitic != "gli" else "ʎi").replace("c", "tʃ"), "enclitic"


def write_table(path: Path, header: tuple[str, ...], rows: list[tuple[str, ...]]) -> None:
    path.write_text("".join("\t".join(r) + "\n" for r in [header, *sorted(rows)]),
                    encoding="utf-8")


def build(args: argparse.Namespace, command: str) -> dict:
    engine = orthography2ipa.G2P(CODE, expose_ambiguous_endings=False,
                                 pipeline=orthography2ipa.Pipeline(lexicon={}))
    spec = engine.spec
    inventory = phoneme_inventory(spec)
    bench = o2i_harness.load_benchmark(args.cache)
    import prune_check

    withheld = {line.split("\t")[0] for line in args.withheld.read_text(encoding="utf-8").splitlines()[1:]}
    clips = {word: raw for word, raw in read_clips(args.clips).items() if word not in withheld}
    wikipron = read_wikipron(args.wikipron)
    counts = Counter({"CLIPS words": len(clips)})
    excluded: list[tuple[str, str, str, str]] = []
    entries: dict[str, str] = {}
    confirmation: dict[str, str] = {}
    lexical_stress: set[str] = set()

    for word, raw in clips.items():
        if word in spec.word_exceptions:
            counts["held by the spec's word_exceptions"] += 1
            continue
        rules_ipa = engine.transcribe_word(word)
        rules = it.sounds(rules_ipa)
        # One reading for each set of values that the spelling cannot show.
        readings = list({(it.features(r), it.stress_position(r)): r
                         for r in map(it.sounds, raw)}.values())
        seconds = wikipron.get(word, ())

        def entry(reading: list[it.Sound], confirmed: bool) -> str | None:
            built = it.transfer(rules, reading, confirmed)
            return None if built is None else mark(built, it.STRESS in rules_ipa, spec.stress)

        def differs(ipa: str | None) -> bool:
            return ipa is not None and ipa != rules_ipa

        def exclude(reason: str) -> None:
            excluded.append((word, reason, " ".join(dict.fromkeys(raw)),
                             " ".join(dict.fromkeys(wikipron.get(word, ())))))

        built = [entry(r, bool(seconds)) for r in readings]
        if None in built:
            exclude("the segments of CLIPS do not align with the rules")
            continue
        if not any(map(differs, built)):
            counts["the rules give the CLIPS reading"] += 1
            continue
        agreeing = [r for r in readings if any(it.agrees(r, second) for second in seconds)]
        if len(readings) > 1:
            if len(agreeing) != 1:
                exclude("several CLIPS readings")
                continue
        elif seconds and not agreeing:
            exclude("CLIPS disagrees with WikiPron")
            continue
        reading = agreeing[0] if agreeing else readings[0]
        ipa = entry(reading, bool(agreeing))
        if not differs(ipa):
            counts["the rules give the CLIPS reading"] += 1
            continue
        outside = outside_inventory(tokenize(ipa, spec), inventory)
        if outside:
            exclude(f"a sound outside the spec inventory: {' '.join(sorted(set(outside)))}")
            continue
        entries[word] = ipa
        confirmation[word] = "second_source" if agreeing else "single_reading"
        if it.stress_position(reading) != it.stress_position(rules):
            lexical_stress.add(word)

    for line in args.frequencies.read_text(encoding="utf-8").splitlines():
        word = line.split()[0]
        if word in withheld or word in clips or word in entries or word in spec.word_exceptions or not lb.WORD_RE.match(word):
            continue
        form = derived(word, clips)
        if form is None:
            continue
        host, reading, kind = form
        rules_ipa = engine.transcribe_word(word)
        rules = it.sounds(rules_ipa)
        source = it.sounds(entries.get(host, engine.transcribe_word(host)))
        values = it.sounds(reading)
        built = it.transfer(rules, values, False)
        if built is None or [s.base for s in source][:3] != [s.base for s in values][:3]:
            counts[f"{kind}: no alignment with the rules"] += 1
            continue
        # The heights are those of the entry of the host, which WikiPron may correct.
        for mine, theirs in zip(built, source):
            if mine.base in ("E", "O", "ts") and mine.base == theirs.base:
                mine.text = theirs.text
        ipa = mark(built, True, spec.stress)
        if ipa != rules_ipa and not outside_inventory(tokenize(ipa, spec), inventory):
            entries[word], confirmation[word] = ipa, kind
            lexical_stress.add(word)

    right = prune_check.stale_entries(CODE, entries, bench, "source")
    counts["the rules are right under the prune comparison"] = len(right)
    for word in right:
        del entries[word], confirmation[word]

    reasons = {w: "lexical_stress" if w in lexical_stress else "irregular" for w in entries}
    usual_reason = Counter(reasons.values()).most_common(1)[0][0]
    usual = Counter(confirmation.values()).most_common(1)[0][0]
    meta = {
        "kind": "exception",
        "code": CODE,
        "source": SOURCE,
        "source_url": SOURCE_URL.format(revision=bench.CLIPS_IT_REVISION),
        "source_sha256": sha256(args.clips),
        "tier": bench.provenance_for("clips_it", CODE),
        "licence": "CC-BY-SA-4.0",
        "build_command": command,
        "o2i_version": VERSION_STR,
        "stress": "source",
        "reasons": {EVERY_WORD: usual_reason,
                    **{w: r for w, r in reasons.items() if r != usual_reason}},
        "reason_basis": dict(REASON_BASIS),
        "citations": {EVERY_WORD: CITATION},
        "agreement_source": {**AGREEMENT_SOURCE, "sha256": sha256(args.wikipron)},
        "confirmation": {EVERY_WORD: usual,
                         **{w: c for w, c in confirmation.items() if c != usual}},
        "confirmation_basis": dict(CONFIRMATIONS),
    }
    patch_meta = {**meta, "kind": "patch", "reasons": {}, "reason_basis": {}, "gaps": {},
                  "confirmation": {}}
    del patch_meta["citations"]
    lb.write_lexicon(args.out / CODE, SOURCE, entries, meta)
    lb.write_lexicon(args.out / PATCH_DIR / CODE, SOURCE, {}, patch_meta)
    write_table(args.excluded, ("word", "reason", "clips", "wikipron"), excluded)
    conflicts = spec_conflicts(spec, clips, wikipron)
    write_table(args.spec_conflicts, ("word", "spec", "clips", "wikipron"), conflicts)
    return {"counts": dict(counts), "entries": len(entries),
            "confirmation": dict(Counter(confirmation[w] for w in entries)),
            "lexical_stress": sum(w in entries for w in lexical_stress),
            "excluded": dict(Counter(r for _, r, _, _ in excluded)),
            "spec_conflicts": len(conflicts)}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--clips", type=Path, required=True,
                    help="the TSV file of TigreGotico/clips-italian-lexicon-ipa")
    ap.add_argument("--wikipron", type=Path, required=True, help="ita_latn_broad.tsv of WikiPron")
    ap.add_argument("--frequencies", type=Path, required=True,
                    help="a word list; it only names the clitic and truncated forms to derive")
    ap.add_argument("--out", type=Path, default=ROOT / "o2i_lexicons" / "data")
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--excluded", type=Path, default=EXCLUDED)
    ap.add_argument("--withheld", type=Path, default=WITHHELD)
    ap.add_argument("--spec-conflicts", type=Path, default=SPEC_CONFLICTS)
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    command = (f"python scripts/build_it_clips.py --clips {shlex.quote(args.clips.name)} "
               f"--wikipron {shlex.quote(args.wikipron.name)} "
               f"--frequencies {shlex.quote(args.frequencies.name)}")
    report = build(args, command)
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())

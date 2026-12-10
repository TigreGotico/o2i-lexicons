"""Generate the pt-BR rows that assume the Infopédia pt-PT height of a stressed ⟨e⟩ or ⟨o⟩.

    python scripts/pt_br_infopedia_assumed.py --lexicon portuguese_pronunciation_lexicon.jsonl \\
        --nilc unitex_sample_transcribed.txt --wikipron por_latn_bz_broad.tsv --volp <dir of VOLP query files>

The command writes ``sources/pt-BR/infopedia_assumed.tsv`` (the rows), ``sources/pt-BR/infopedia_assumed_conflicts.tsv``
(each word that a Brazilian source contradicts) and prints the number of words that pass each test. The file
``sources/pt-BR/infopedia_assumed_counts.tsv`` keeps those numbers.

A word gets a row when every test holds:

a. every Infopédia pt-PT reading of the word reads its stressed ⟨e⟩ or ⟨o⟩ open, and the lexicon lists no second height;
b. the stressed vowel has no written accent and does not stand before a nasal consonant (m, n, nh);
c. the pt-BR rules read the vowel close, and no packaged pt-BR file holds the word;
d. the homograph guard passes: the bifonia list, two VOLP entries, a verb form with another height;
e. WikiPron pt-BR agrees with one reading of the open vowel when it has the word, and NILC, Michaelis and pt.wiktionary
   (Brazil) do not read the vowel close; a contradicting word goes to the conflict file;
f. the word is not a plural in -os of a noun of the metaphony class (Cunha & Cintra pp. 197-198, obs. 3), and has no -emos.

The reading is an assumption, not a Brazilian citation.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]

import lexicon_build as lb  # noqa: E402
import open_rows as orows  # noqa: E402

SOURCES = orows.SOURCES / "pt-BR"
ROWS = SOURCES / "infopedia_assumed.tsv"
CONFLICTS = SOURCES / "infopedia_assumed_conflicts.tsv"
COUNTS = SOURCES / "infopedia_assumed_counts.tsv"
SOURCE = "Infopédia pt-PT reading, assumed for pt-BR"
CODE = "pt-BR"
#: The nouns of Cunha & Cintra pp. 197-198 whose plural has the open [ɔ] (the list of p. 197-198 «Apontem-se os
#: seguintes»), and the three that obs. 3 names as open in Portugal and close in Brazil.
#: A noun spelled like a verb form whose pt-BR height has no source: the guard treats it as a homograph.
VERB_HOMOGRAPHS = frozenset({"peça"})  # peça is also the subjunctive of pedir
METAPHONY_NOUNS = frozenset(
    "olho abrolho caroço escolho esforço osso rogo sobrolho contorno estorvo corcovo fogo coro forno corno foro corpo "
    "fosso corvo imposto despojo jogo destroço miolo ovo socorro poço tijolo porco toco porto tojo posto tordo povo "
    "tomo reforço troco renovo troço almoço bolso sogro".split())
WRITTEN_ACCENT = re.compile("[éêóô]")
NASAL_CONSONANTS = frozenset("mnɲ")
STEPS = ("a Infopédia reads the stressed e or o open", "b no accent and no nasal consonant after the vowel",
         "c the rules read it close and no file holds it", "d the homograph guard passes",
         "e no Brazilian source contradicts it", "f not a metaphony plural or a form in -emos")


def assumed_reading(word: str) -> str | None:
    """The rules reading with the stressed vowel open and the stress mark before the onset of its syllable."""
    import build_lexicon as bl  # build_lexicon imports this module
    ipa = orows.open_reading(word, CODE)
    return None if ipa is None else lb.onset_stress(ipa, bl.prefix_seam(word)) or ipa


def infopedia_readings(lexicon: Path) -> dict[str, list[str]]:
    """``{word: [reading, ...]}`` of the Infopédia pt-PT rows of one-word headwords. A row may list several."""
    found: dict[str, list[str]] = {}
    for row in orows.lexicon_rows(lexicon):
        if row["region"] == "pt-PT" and row["infopedia_url"] and lb.WORD_RE.match(row["word"]) and row["word"].islower():
            found.setdefault(row["word"], []).extend(r.strip() for r in row["ipa_narrow"].split(",") if r.strip())
    return found


def open_by_infopedia(readings: list[str]) -> str | None:
    """The letter ``e`` or ``o`` when every Infopédia reading with a stressed mid vowel reads it open."""
    vowels = {lb.stressed_vowel(r) for r in readings} - {None}
    return {"ɛ": "e", "ɔ": "o"}.get(next(iter(vowels))) if len(vowels) == 1 and vowels <= {"ɛ", "ɔ"} else None


def nuclei(segment: str) -> int:
    """The vowels of *segment* that are no optional sound in brackets."""
    return sum(ch in lb.VOWELS for ch in unicodedata.normalize("NFD", re.sub(r"\([^)]*\)", "", segment)))


def nuclei_before_stress(reading: str) -> int:
    return nuclei(reading.split("ˈ")[0])


def nuclei_after_stress(reading: str) -> int:
    """The vowels after the stressed vowel, not counting the last one: pt-PT deletes a final [ɨ] where pt-BR keeps [i]."""
    after = reading.split("ˈ")[1]
    at = next((i for i, ch in enumerate(after) if ch in lb.VOWELS), len(after))
    return max(nuclei(after[at + 1:]) - 1, 0)


def aligned(word: str, readings: list[str], vowel: str) -> bool:
    """Whether the Infopédia stress falls on the vowel that the rules stress.

    The rules stress the vowel *vowel* of the Infopédia open one, whatever its height or nasality. The stress is on the same syllable when
    the syllables before it, or the syllables after it, are as many in the two readings: pt-PT and pt-BR
    differ in a prothetic [i], an epenthetic [i] and a deleted final vowel, which change one count and not the other."""
    rules = orows.rules_engine(CODE).transcribe(word)
    found = stressed_phone(rules)
    return found is not None and unicodedata.normalize("NFD", found[0])[0] in (vowel, orows.OPEN[vowel]) and all(
        nuclei_before_stress(r) == nuclei_before_stress(rules) or nuclei_after_stress(r) == nuclei_after_stress(rules)
        for r in readings if "ˈ" in r)


def stressed_phone(rules: str) -> tuple[str, str] | None:
    """The first vowel after the stress mark of *rules* and the phone after it."""
    if "ˈ" not in rules:
        return None
    at = next((i for i in range(rules.index("ˈ"), len(rules)) if rules[i] in lb.VOWELS), None)
    return None if at is None else (rules[at:at + 2], rules[at + 1:at + 2] or "")


def nasal_context(rules: str) -> bool:
    """Whether the stressed vowel of *rules* is nasal or stands before a nasal consonant."""
    found = stressed_phone(rules)
    if found is None:
        return False
    marked, after = found
    return unicodedata.combining(marked[1:2] or "a") != 0 or after in NASAL_CONSONANTS


def same_syllable(rules: str, reading: str) -> bool:
    """Whether the stress mark of *reading* falls on the syllable that the rules stress (``aligned``)."""
    return "ˈ" in reading and (nuclei_before_stress(reading) == nuclei_before_stress(rules)
                               or nuclei_after_stress(reading) == nuclei_after_stress(rules))


def unstressed_heights(rules: str, readings: list[str]) -> set[str]:
    """The heights ``close`` and ``open`` that readings without a stress mark (WikiPron) give the vowel that
    the rules stress. A reading counts when the vowel that has as many vowels before it as the rules
    reading has, and the vowel that has as many after it, are one vowel, and it is an ⟨e⟩ or an ⟨o⟩."""
    before = nuclei_before_stress(rules)
    after = len([ch for ch in unicodedata.normalize("NFD", rules.split("ˈ")[1]) if ch in lb.VOWELS]) - 1
    found = set()
    for reading in readings:
        vowels = [ch for ch in unicodedata.normalize("NFD", reading) if ch in lb.VOWELS]
        at = len(vowels) - 1 - after
        if at == before and 0 <= at < len(vowels) and vowels[at] in "eoɛɔ":
            found.add("close" if vowels[at] in "eo" else "open")
    return found


def stressed_heights(rules: str, readings: list[str]) -> set[str]:
    """The heights that readings with a stress mark give the vowel that the rules stress."""
    return {h for r in readings if same_syllable(rules, r) and (h := orows.height(r)) is not None}


def volp_entries(directory: Path | None) -> Counter:
    """The number of VOLP entries per spelling in the saved query files of *directory*."""
    count: Counter = Counter()
    if directory is None:
        return count
    for path in sorted(directory.glob("abl-volp-timbre-*-queries.jsonl")):
        seen = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            for row in json.loads(line)["response"].get("rows", []):
                html = row["palavra"]
                spelling = re.sub(r"<[^>]+>", "", html.split('<span class="descricao">')[0])
                if (spelling, html) not in seen:
                    seen.add((spelling, html))
                    count[spelling] += 1
    return count


def read_wikipron(path: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        word, _, ipa = line.partition("\t")
        found.setdefault(lb.lexicon_key(word), []).append("".join(ipa.split()))
    return found


def read_nilc(path: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        head, _, transcription = line.rpartition(";")
        if transcription:
            found.setdefault(lb.lexicon_key(head.partition(",")[0]), []).append(lb.nilc_to_ipa(transcription))
    return found


def brazilian_readings(lexicon: Path, words: set[str]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    """The Michaelis readings and the pt.wiktionary Brazil readings of *words*."""
    michaelis: dict[str, list[str]] = {}
    wiktionary: dict[str, list[str]] = {}
    for row in orows.lexicon_rows(lexicon):
        word = row["word"].lower()
        if word in words and row["region"] == "pt-BR":
            target = michaelis if row["michaelis_url"] else wiktionary if row["wiktionary_url"] else None
            if target is not None:
                target.setdefault(word, []).extend(r.strip() for r in row["ipa_narrow"].split(",") if r.strip())
    return michaelis, wiktionary


def generate(infopedia: dict[str, list[str]], two_heights: frozenset[str], bifonia: frozenset[str],
             infinitives: frozenset[str], held: frozenset[str], volp: Counter, wikipron: dict[str, list[str]],
             nilc: dict[str, list[str]], michaelis: dict[str, list[str]], wiktionary: dict[str, list[str]]):
    """The rows ``(word, ipa, source)``, the conflict rows ``(word, source, reading)`` and the count per step."""
    rules = orows.rules_engine(CODE)
    counts = {step: 0 for step in STEPS}
    counts.update({"a, but Infopédia and the rules stress another vowel": 0, "wikipron agrees": 0, "no wikipron entry": 0, "wikipron has no aligned e or o": 0})
    rows, conflicts = [], []
    for word in sorted(infopedia):
        readings = infopedia[word]
        vowel = open_by_infopedia(readings)
        if vowel is None or word in two_heights:
            continue
        if not aligned(word, readings, vowel):
            counts["a, but Infopédia and the rules stress another vowel"] += 1
            continue
        counts[STEPS[0]] += 1
        reading = rules.transcribe(word)
        if WRITTEN_ACCENT.search(word) or nasal_context(reading):
            continue
        counts[STEPS[1]] += 1
        ipa = assumed_reading(word)
        if ipa is None or word in held or orows.inventory_problem(word, ipa, CODE):
            continue
        counts[STEPS[2]] += 1
        if (word in bifonia or volp[word] > 1 or lb.homograph_reason(word, ipa, bifonia, infinitives)):
            continue
        counts[STEPS[3]] += 1
        found = {"WikiPron": wikipron.get(word, []), "NILC": nilc.get(word, []), "Michaelis": michaelis.get(word, []),
                 "pt.wiktionary": wiktionary.get(word, [])}
        wp = unstressed_heights(reading, found["WikiPron"])
        contradiction = [(word, name, r) for name, rs in found.items() if name != "WikiPron" for r in rs
                         if "close" in stressed_heights(reading, [r])]
        if "close" in wp:
            contradiction.append((word, "WikiPron" if wp == {"close"} else "WikiPron both heights",
                                  ",".join(found["WikiPron"])))
        if contradiction:
            conflicts += contradiction
            continue
        counts[STEPS[4]] += 1
        if (word.endswith("os") and word[:-1] in METAPHONY_NOUNS) or word.endswith("emos"):
            continue
        counts[STEPS[5]] += 1
        counts["wikipron agrees" if wp == {"open"} else "no wikipron entry" if not found["WikiPron"]
               else "wikipron has no aligned e or o"] += 1
        rows.append((word, ipa, SOURCE))
    return rows, conflicts, counts


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("lexicon", "nilc", "wikipron"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    ap.add_argument("--volp", type=Path, help="the directory of the saved VOLP timbre queries")
    args = ap.parse_args(argv)
    infopedia = infopedia_readings(args.lexicon)
    words = set(infopedia)
    michaelis, wiktionary = brazilian_readings(args.lexicon, words)
    held_path = ROWS
    own = {r[0] for r in orows.read_rows(held_path)} if held_path.exists() else set()
    held = set()
    for base in (orows.DATA / CODE, orows.DATA / "patches" / CODE):
        held |= {line.split("\t")[0] for line in (base / "nilc.tsv").read_text(encoding="utf-8").splitlines()}
    two_heights = frozenset(orows.read_list(orows.SOURCES / "pt-PT" / "infopedia_two_heights.txt"))
    infinitives = frozenset(orows.read_list(SOURCES / "verb_infinitives.txt")
                            + orows.read_list(orows.SOURCES / "pt-PT" / "verb_infinitives.txt"))
    bifonia = frozenset(orows.read_list(orows.SOURCES / "bifonia_homographs.txt")) | VERB_HOMOGRAPHS
    rows, conflicts, counts = generate(
        infopedia, two_heights, bifonia, infinitives, frozenset(held - own), volp_entries(args.volp),
        read_wikipron(args.wikipron), read_nilc(args.nilc), michaelis, wiktionary)
    orows.write_tsv(ROWS, ["word", "ipa", "source"], [list(r) for r in rows])
    orows.write_tsv(CONFLICTS, ["word", "source", "reading"], [list(c) for c in sorted(set(conflicts))])
    orows.write_tsv(COUNTS, ["step", "words"], [[k, str(v)] for k, v in counts.items()])
    print(f"{len(infopedia)} Infopédia headwords in, {len(rows)} rows out, {len({c[0] for c in conflicts})} words in conflict")
    for step, n in counts.items():
        print(f"  {n:6d}  {step}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

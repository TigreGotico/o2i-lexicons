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
e. the spelling is native (``native_spelling``): the rules misread the consonants, the stress or the final vowel of a loan;
f. WikiPron pt-BR agrees with the whole reading when it has the word (``compare``), and NILC, Michaelis and pt.wiktionary
   (Brazil) do not read the vowel close; a contradicting word goes to the conflict file;
g. the word is not a plural in -os of a noun of the metaphony class (Cunha & Cintra pp. 197-198, obs. 3), and has no -emos;
h. the class of the word ships (``decide``): the class is the stressed rime, and a class ships when its agreement with
   WikiPron reaches the threshold of the portuguese-nlp session.

The reading is an assumption, not a Brazilian citation.
"""
from __future__ import annotations

import argparse
import json
import random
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
CLASSES = SOURCES / "infopedia_assumed_classes.tsv"
SAMPLE = SOURCES / "infopedia_assumed_sample.tsv"
SOURCE = "Infopédia pt-PT reading, assumed for pt-BR"
#: The thresholds are the ones of the portuguese-nlp session, not a rule of the maintainer. A class that ships with no
#: Brazilian source for each word must show 95 % agreement with WikiPron, and a class with fewer than 20 covered words
#: cannot show it (one conflict in 19 words is 94.7 %), so such classes form one pool, ``other``.
THRESHOLD = 0.95
MIN_COVERED = 20
CUT_SHARE = 0.20
SAMPLE_SIZE = 100
SAMPLE_SEED = 20261210
CODE = "pt-BR"
#: The nouns of Cunha & Cintra pp. 197-198 whose plural has the open [ɔ] (the list of p. 197-198 «Apontem-se os
#: seguintes»), and the three that obs. 3 names as open in Portugal and close in Brazil.
METAPHONY_NOUNS = frozenset(
    "olho abrolho caroço escolho esforço osso rogo sobrolho contorno estorvo corcovo fogo coro forno corno foro corpo "
    "fosso corvo imposto despojo jogo destroço miolo ovo socorro poço tijolo porco toco porto tojo posto tordo povo "
    "tomo reforço troco renovo troço almoço bolso sogro".split())
WRITTEN_ACCENT = re.compile("[éêóô]")
NASAL_CONSONANTS = frozenset("mnɲ")
STEPS = ("a Infopédia reads the stressed e or o open", "b no accent and no nasal consonant after the vowel",
         "c the rules read it close and no file holds it", "d the homograph guard passes",
         "e the spelling is native", "f no Brazilian source contradicts the reading",
         "g not a metaphony plural or a form in -emos", "h the class of the word ships")


VOWEL_LETTERS = "aeiouáàâãéêíóôõúü"
#: A word with one of these spellings is a loan or a name whose reading the rules get wrong (the consonants, the
#: stress, the final vowel): k, w, y; sh, th, ck, ph; a double consonant other than rr and ss; a final consonant other
#: than l, m, n, r, s, z (so also x and h); an initial s before a consonant; an initial dj.
NON_NATIVE = re.compile(
    r"[kwy]|sh|th|ck|ph|^dj|(?!rr|ss)([b-df-hj-np-tv-zç])\1|^s[^aeiouáàâãéêíóôõúüh]|[^aeiouáàâãéêíóôõúülmnrsz]s?$|"
    r"[^aeiouáàâãéêíóôõúülmnrz]s$")


#: The initial consonants of a native word: one consonant, the digraphs ch, lh, nh, and a stop or f, v with r or l
#: (pr br tr dr cr gr fr vr pl bl cl gl fl). No row of the shipped classes starts with a learned cluster (ps, pn, gn,
#: tl, tm, mn, ct, pt), so none is on the list.
NATIVE_ONSET = re.compile(rf"(?:ch|lh|nh|[pbcgf][lr]|[tdv]r|[b-df-hj-np-tv-xzç]?)[{VOWEL_LETTERS}]")


def native_spelling(word: str) -> bool:
    return NON_NATIVE.search(word) is None and NATIVE_ONSET.match(word) is not None


def rime_class(word: str) -> str:
    """The stressed rime of an unaccented *word*, without a plural s, and a final a or o as ``[ao]``.

    The stressed vowel is the last vowel group for a word that ends in a consonant other than s, or in a vowel
    with i or u (an oxytone), and the second last group for the other words (a paroxytone)."""
    stem = re.sub(r"([qg])u(?=[eiéêí])", r"\1", word[:-1] if word.endswith("s") and len(word) > 3 else word)
    groups = list(re.finditer(rf"[{VOWEL_LETTERS}]+", stem))
    oxytone = not stem.endswith(("a", "e", "o", "am", "em", "en"))
    group = groups[-1] if oxytone or len(groups) < 2 else groups[-2]
    rime = stem[group.start():]
    return re.sub(r"[ao]$", "[ao]", rime)


#: The folds of ``skeleton``: the phones that two Brazilian notations write alike.
RHOTICS = "rɾɹɻʁxhɽʀχ"
VOWELS_FOLDED = "aeiouɛɔɐəɪʊɨɯ"
SIBILANTS = "szʃʒ"


def skeleton(reading: str) -> tuple[str, list[str]]:
    """The consonant and glide skeleton of *reading*, and its vowels, with the notation folded.

    Stress marks, syllable dots, ties, length and nasal marks drop. t͡ʃ and d͡ʒ become C and J, every rhotic
    becomes R, a sibilant in the coda becomes S, a coda l becomes w, ɪ and ʊ become i and u, and ɐ and ə
    become a. The ⟨ʊ̯⟩ and ⟨ɪ̯⟩ glides become w and j. An i or u before a vowel is a glide. An i between two
    consonants drops: the rules write the epenthetic [i] of a cluster and WikiPron does not."""
    text = unicodedata.normalize("NFD", reading)
    text = re.sub("[ˈˌ.ː\u0361\u0303\u0325ʰ‿ʲ]", "", text).replace("ʊ\u032f", "w").replace("ɪ\u032f", "j")
    text = text.replace("\u032f", "").replace("tʃ", "C").replace("dʒ", "J")
    folded = {"ɪ": "i", "ʊ": "u", "ɐ": "a", "ə": "a", "ɨ": "i", "ɯ": "u"}
    phones = ["R" if ch in RHOTICS else folded.get(ch, ch) for ch in text]
    vowel = "aeiouɛɔ"
    kept: list[str] = []
    for i, ch in enumerate(phones):
        before = phones[i - 1] if i else ""
        after = phones[i + 1] if i + 1 < len(phones) else ""
        if ch == "i" and before and before not in vowel + "wj" and after and after not in vowel + "wj":
            continue
        kept.append(("j" if ch == "i" else "w") if ch in "iu" and after and after in vowel else ch)
    out: list[str] = []
    vowels: list[str] = []
    for i, ch in enumerate(kept):
        coda = i + 1 == len(kept) or kept[i + 1] not in vowel + "wj"
        if ch in vowel:
            vowels.append(ch)
            out.append("V")
        elif ch in SIBILANTS and coda:
            out.append("S")
        elif ch == "l" and coda:
            out.append("w")
        else:
            out.append(ch)
    return "".join(out), vowels


def compare(row: str, reading: str) -> str:
    """How a WikiPron *reading* meets the *row* reading: ``open`` or ``close`` when the skeletons and the number
    of vowels agree and the vowel in the stressed place is open or close, else ``mismatch``."""
    mine, mine_vowels = skeleton(row)
    theirs, their_vowels = skeleton(reading)
    if mine != theirs or len(mine_vowels) != len(their_vowels):
        return "mismatch"
    vowel = their_vowels[next(i for i, v in enumerate(mine_vowels) if v in "ɛɔ")]
    return "open" if vowel in "ɛɔ" else "close" if vowel in "eo" else "mismatch"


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


def brazilian_readings(lexicon: Path, words: set[str]) -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    """The Michaelis readings, the pt.wiktionary Brazil readings and the readings of every other ``pt-BR*`` row
    (the regional Portal rows of São Paulo and Rio, which are noisy) of *words*."""
    michaelis: dict[str, list[str]] = {}
    wiktionary: dict[str, list[str]] = {}
    regional: dict[str, list[str]] = {}
    for row in orows.lexicon_rows(lexicon):
        word = row["word"].lower()
        if word not in words or not row["region"].startswith("pt-BR"):
            continue
        if row["region"] == "pt-BR":
            target = michaelis if row["michaelis_url"] else wiktionary if row["wiktionary_url"] else regional
        else:
            target = regional
        target.setdefault(word, []).extend(r.strip() for r in row["ipa_narrow"].split(",") if r.strip())
    return michaelis, wiktionary, regional


def sisters(word: str) -> list[str]:
    """The words that differ from *word* only in the final -a, -o, -as or -os: its feminine, masculine and plurals."""
    stem = word[:-2] if word.endswith(("as", "os")) else word[:-1] if word.endswith(("a", "o")) else None
    return [] if stem is None else [stem + end for end in ("a", "o", "as", "os") if stem + end != word]


ACCENTED_END = {"a": "á", "e": "é", "o": "ó"}


def wilson(conflicts: int, covered: int, z: float = 1.96) -> tuple[float, float]:
    """The Wilson interval of a share of *conflicts* in *covered* words, as fractions."""
    p = conflicts / covered
    centre = (p + z * z / (2 * covered)) / (1 + z * z / covered)
    half = z * ((p * (1 - p) / covered + z * z / (4 * covered * covered)) ** 0.5) / (1 + z * z / covered)
    return centre - half, centre + half


def decide(candidates: list[dict]) -> tuple[list[dict], list[list], dict[str, int]]:
    """The candidates that ship, the class table and the counts of the decision.

    Each candidate has its ``class``, and ``covered`` (WikiPron has the word) with ``agrees`` (the whole reading
    agrees) or not. A class with fewer than ``MIN_COVERED`` covered words joins the pool ``other``. A class
    with a conflict share above ``CUT_SHARE`` is cut. When the covered words of the rest agree at ``THRESHOLD`` or
    more, the rest ships. Otherwise only the classes that reach ``THRESHOLD`` ship."""
    stats: dict[str, Counter] = {}
    for c in candidates:
        stats.setdefault(c["class"], Counter())["covered" if c["covered"] else "uncovered"] += 1
        if c["covered"]:
            stats[c["class"]]["agree" if c["agrees"] else "conflict"] += 1
    small = {k for k, v in stats.items() if v["covered"] < MIN_COVERED}
    for c in candidates:
        c["pool"] = "other" if c["class"] in small else c["class"]
    table: dict[str, Counter] = {}
    for c in candidates:
        row = table.setdefault(c["pool"], Counter())
        row["uncovered" if not c["covered"] else "agree" if c["agrees"] else "conflict"] += 1
    kept = {k for k, v in table.items() if v["conflict"] <= CUT_SHARE * (v["agree"] + v["conflict"])}
    agree = sum(table[k]["agree"] for k in kept)
    covered = sum(table[k]["agree"] + table[k]["conflict"] for k in kept)
    if covered and agree / covered >= THRESHOLD:
        shipped = kept
    else:
        shipped = {k for k in kept if table[k]["agree"] and
                   table[k]["agree"] >= THRESHOLD * (table[k]["agree"] + table[k]["conflict"])}
    cut = set(table) - kept
    summary = {
        "covered words that agree, before the class step": sum(v["agree"] for v in table.values()),
        "covered words that conflict, before the class step": sum(v["conflict"] for v in table.values()),
        "classes cut for a conflict share above 20 percent": len(cut),
        "candidates in the cut classes": sum(sum(table[k].values()) for k in cut),
        "covered words that agree, after the cut": agree,
        "covered words that conflict, after the cut": covered - agree,
        "classes shipped": len(shipped),
        "covered words that agree, in the shipped classes": sum(table[k]["agree"] for k in shipped),
        "covered words that conflict, in the shipped classes": sum(table[k]["conflict"] for k in shipped),
    }
    rows = [[k, v["agree"], v["conflict"], f"{v['agree'] / ((v['agree'] + v['conflict']) or 1):.3f}", v["uncovered"],
             "yes" if k in shipped else "no"] for k, v in sorted(table.items(), key=lambda kv: (kv[0] == "other", kv[0]))]
    return [c for c in candidates if c["pool"] in shipped], rows, summary


def candidate_words(infopedia: dict[str, list[str]], two_heights: frozenset[str], bifonia: frozenset[str],
             infinitives: frozenset[str], held: frozenset[str], volp: Counter, wikipron: dict[str, list[str]],
             nilc: dict[str, list[str]], michaelis: dict[str, list[str]], wiktionary: dict[str, list[str]],
             regional: dict[str, list[str]] | None = None):
    """The words that pass tests a to g as dicts, the conflict rows ``(word, source, reading)`` and the count per step.
    A word that WikiPron covers and reads against the row stays as a candidate with ``drop`` set, so that its class
    counts the conflict."""
    rules = orows.rules_engine(CODE)
    counts = {step: 0 for step in STEPS}
    counts.update({"a, but Infopédia and the rules stress another vowel": 0})
    candidates, conflicts = [], []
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
        if not native_spelling(word):
            continue
        counts[STEPS[4]] += 1
        found = {"NILC": nilc.get(word, []), "Michaelis": michaelis.get(word, []), "pt.wiktionary": wiktionary.get(word, [])}
        contradiction = [(word, name, r) for name, rs in found.items() for r in rs
                         if "close" in stressed_heights(reading, [r])]
        kinds = [compare(ipa, r) for r in wikipron.get(word, [])]
        if "close" in kinds:
            contradiction.append((word, "WikiPron" if "open" not in kinds else "WikiPron both heights",
                                  ",".join(wikipron[word])))
        elif kinds and "open" not in kinds:
            contradiction.append((word, "WikiPron whole reading", ",".join(wikipron[word])))
        if contradiction:
            conflicts += contradiction
            if kinds:  # a conflict of a covered word counts against its class
                candidates.append({"word": word, "ipa": ipa, "class": rime_class(word), "covered": True,
                                   "agrees": False, "drop": True})
            continue
        counts[STEPS[5]] += 1
        if (word.endswith("os") and word[:-1] in METAPHONY_NOUNS) or word.endswith("emos"):
            continue
        counts[STEPS[6]] += 1
        candidates.append({"word": word, "ipa": ipa, "class": rime_class(word), "covered": bool(kinds),
                           "agrees": bool(kinds), "drop": False})
    return refuse_on_doubt(candidates, conflicts, counts, rules, wikipron, nilc, michaelis, wiktionary, regional or {})


def stressed_close(word: str, wikipron, nilc, michaelis, wiktionary) -> str | None:
    """A Brazilian reading of *word* that reads its stressed vowel close, as ``source: reading``."""
    ipa = assumed_reading(word)
    if ipa is None:
        return None
    reading = orows.rules_engine(CODE).transcribe(word)
    for name, found in (("NILC", nilc), ("Michaelis", michaelis), ("pt.wiktionary", wiktionary)):
        for r in found.get(word, []):
            if "close" in stressed_heights(reading, [r]):
                return f"{name}: {r}"
    for r in wikipron.get(word, []):
        if compare(ipa, r) == "close":
            return f"WikiPron: {r}"
    return None


def regional_problem(rules: str, readings: list[str]) -> str | None:
    """A regional reading whose stressed vowel is not the open vowel of the row: another height, or the stress on
    another vowel. These rows are noisy, so the rule only drops a row on doubt and takes no reading from them."""
    for r in readings:
        if "ˈ" in r:
            if not same_syllable(rules, r) or stressed_heights(rules, [r]) != {"open"}:
                return r
        elif "close" in unstressed_heights(rules, [r]):
            return r
    return None


def refuse_on_doubt(candidates, conflicts, counts, rules, wikipron, nilc, michaelis, wiktionary, regional):
    """Drop each candidate that something contradicts beyond its own readings: a sister word that a Brazilian
    source reads close or that conflicts, a regional ``pt-BR*`` row of another stressed vowel or height, or a
    spelling with a final accented vowel in a Brazilian source when no Brazilian source has the word (aiatolá). The refused words go to the conflicts."""
    conflicting = {c[0] for c in conflicts}
    refused: Counter = Counter()
    kept = []
    for c in candidates:
        word = c["word"]
        if c["drop"]:
            kept.append(c)
            continue
        found = None
        for sister in sisters(word):
            detail = sister + ": conflict" if sister in conflicting else None
            detail = detail or ((sister + " " + d) if (d := stressed_close(sister, wikipron, nilc, michaelis, wiktionary)) else None)
            if detail:
                found = ("sister", detail)
                break
        if found is None and word[-1] in ACCENTED_END:
            accented = word[:-1] + ACCENTED_END[word[-1]]
            sources = (wikipron, nilc, michaelis, wiktionary)
            if any(accented in source for source in sources) and not any(word in source for source in sources):
                found = ("Brazilian spelling differs", accented)
        if found is None and (r := regional_problem(rules.transcribe(word), regional.get(word, []))):
            found = ("regional row", r)
        if found:
            refused[found[0]] += 1
            conflicts.append((word, found[0], found[1]))
        else:
            kept.append(c)
    counts.update({"refused: a sister word is a conflict or reads close": refused["sister"],
                   "refused: a regional pt-BR row reads another stressed vowel or height": refused["regional row"],
                   "refused: the Brazilian spelling has a final accent": refused["Brazilian spelling differs"]})
    return kept, conflicts, counts


def generate(*args):
    """The rows ``(word, ipa, source)``, the conflict rows, the count per step, the class table and the shipped
    candidates."""
    candidates, conflicts, counts = candidate_words(*args)
    shipped, table, summary = decide(candidates)
    shipped = [c for c in shipped if not c["drop"]]
    counts.update(summary)
    counts[STEPS[7]] = len(shipped)
    agree = sum(c["covered"] for c in shipped)
    conflict = counts["covered words that conflict, in the shipped classes"]
    low, high = wilson(conflict, conflict + agree)
    counts["Wilson 95 percent interval of the conflicts in the covered words of the shipped classes, lower bound in hundredths of a percent"] = round(low * 1e4)
    counts["Wilson 95 percent interval of the conflicts in the covered words of the shipped classes, upper bound in hundredths of a percent"] = round(high * 1e4)
    counts["wikipron agrees"] = agree
    counts["no wikipron entry"] = sum(not c["covered"] for c in shipped)
    return [(c["word"], c["ipa"], SOURCE) for c in shipped], conflicts, counts, table, shipped


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("lexicon", "nilc", "wikipron"):
        ap.add_argument(f"--{name}", type=Path, required=True)
    ap.add_argument("--volp", type=Path, help="the directory of the saved VOLP timbre queries")
    args = ap.parse_args(argv)
    infopedia = infopedia_readings(args.lexicon)
    words = set(infopedia)
    for word in list(words):
        words |= set(sisters(word))
        if word[-1] in ACCENTED_END:
            words.add(word[:-1] + ACCENTED_END[word[-1]])
    michaelis, wiktionary, regional = brazilian_readings(args.lexicon, words)
    meta = json.loads((orows.DATA / CODE / "nilc.meta.json").read_text(encoding="utf-8"))
    own = set(meta.get("infopedia_assumed_rows", {}).get("rows", ()))  # the rows of the last build are not held words
    held = set()
    for base in (orows.DATA / CODE, orows.DATA / "patches" / CODE):
        held |= {line.split("\t")[0] for line in (base / "nilc.tsv").read_text(encoding="utf-8").splitlines()}
    two_heights = frozenset(orows.read_list(orows.SOURCES / "pt-PT" / "infopedia_two_heights.txt"))
    infinitives = frozenset(orows.read_list(SOURCES / "verb_infinitives.txt")
                            + orows.read_list(orows.SOURCES / "pt-PT" / "verb_infinitives.txt"))
    bifonia = frozenset(orows.read_list(orows.SOURCES / "bifonia_homographs.txt"))
    rows, conflicts, counts, table, shipped = generate(
        infopedia, two_heights, bifonia, infinitives, frozenset(held - own), volp_entries(args.volp),
        read_wikipron(args.wikipron), read_nilc(args.nilc), michaelis, wiktionary, regional)
    orows.write_tsv(ROWS, ["word", "ipa", "source"], [list(r) for r in rows])
    orows.write_tsv(CONFLICTS, ["word", "source", "reading"], [list(c) for c in sorted(set(conflicts))])
    orows.write_tsv(COUNTS, ["step", "words"], [[k, str(v)] for k, v in counts.items()])
    orows.write_tsv(CLASSES, ["class", "agree", "conflict", "agreement", "uncovered", "shipped"],
                    [[str(x) for x in r] for r in table])
    uncovered = sorted(c["word"] for c in shipped if not c["covered"])
    sample = random.Random(SAMPLE_SEED).sample(uncovered, min(SAMPLE_SIZE, len(uncovered)))
    ipas = {c["word"]: c["ipa"] for c in shipped}
    orows.write_tsv(SAMPLE, ["word", "ipa", "class"], [[w, ipas[w], rime_class(w)] for w in sorted(sample)])
    print(f"{len(infopedia)} Infopédia headwords in, {len(rows)} rows out, {len({c[0] for c in conflicts})} words in conflict")
    for step, n in counts.items():
        print(f"  {n:6d}  {step}")
    for r in table:
        print("  ", *r)
    return 0


if __name__ == "__main__":
    sys.exit(main())

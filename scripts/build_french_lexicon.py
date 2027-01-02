"""Build the fr-FR lexicon from Lexique 3.83.

    python scripts/build_french_lexicon.py --dictionary Lexique383.tsv

Lexique (New, Pallier, Brysbaert and Ferrand 2004) gives a reading, a part of
speech and a frequency for each French word form. Each reading is put in the
notation of the ``fr-FR`` spec (:func:`to_ipa`).

The variant follows the rules before the last vowel (:func:`to_spec`).

A word gets an entry only when the rules alone read it unlike Lexique in more
than a free variant (:func:`fold`): the schwa that Lexique drops, the height of
a mid vowel, a glide or its vowel, a doubled consonant. A word of the spec's
``word_exceptions`` gets none, and a word with two readings in Lexique is a
homograph and gets none (*couvent*, *excellent*). A word of
``lexicon_build.HOMOGRAPHS`` is one too (*logos*). So the verb forms in
⟨-ent⟩ that no noun or adjective shares get an entry (*viennent*), which no
spelling rule can tell from *client*. An abbreviation that Lexique reads in full gets
none (*mme*). A word for which WikiPron has the reading of the rules gets none
either: Lexique is wrong, or the word is a homograph that Lexique gives one
reading (*tous*, *jean*).

Every entry is a patch: Lexique does not state why the spelling misses the
reading. ``word_rows.py fr-FR`` adds the cited words after this build.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import unicodedata
import urllib.request
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from orthography2ipa import get as get_spec  # noqa: E402
from orthography2ipa.inventory import phoneme_inventory, tokenize  # noqa: E402
from orthography2ipa.version import VERSION_STR  # noqa: E402

import lexicon_build as lb  # noqa: E402
import prune_check  # noqa: E402
from o2i_lexicons import PATCH_DIR  # noqa: E402
from o2i_lexicons.schema import EVERY_WORD, outside_inventory  # noqa: E402

CODE = "fr-FR"
SOURCE = {
    "source": "lexique",
    "source_url": "http://www.lexique.org/databases/Lexique383/Lexique383.tsv",
    "source_sha256": "637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b",
    "licence": "CC-BY-SA-4.0",
}
#: The WikiPron file that checks a Lexique reading, at the commit of the English builds.
CHECK_URL = ("https://raw.githubusercontent.com/CUNY-CL/wikipron/"
             "d282e848a211ea31cfd730f0ced8bc8cdab9e83d/data/scrape/tsv/fra_latn_broad.tsv")
CHECK_SHA256 = "86596b51085094e69beef464a4e4949a23c8cbe62ab9535148ac7a1192b44356"

#: Words that WikiPron lacks and Lexique reads wrong, with the right reading.
#: sévillane: Martinon (1913: 267) has the [j] of sévillan, Lexique has [l].
#: bienfaisante: WikiPron has the masculine [bjɛ̃fəzɑ̃]. ambitieuse: TLFi, s.v. ambitieux [ɑ̃bisjø], fém. [-øz].
#: fielleuses: French Wiktionary, revision 38100930, [fjɛ.løz]; Lexique has [fjelyz], but [fjɛløz] for fielleuse.
#: insight: the reading of Lexique, which reads the plural insights as [ɛ̃sit].
CHECK_WORDS = {"sévillane": ["sevijan"], "bienfaisante": ["bjɛ̃fəzɑ̃t"], "ambitieuse": ["ɑ̃bisjøz"],
               "fielleuses": ["fjɛløz"], "insight": ["insajt"]}

#: Plurals in ⟨-s⟩ that do not sound as their singular: bœuf [bœf], bœufs [bø] (TLFi).
PLURALS_WITH_A_SOUND_OF_THEIR_OWN = frozenset({"boeufs", "bœufs", "oeufs", "œufs"})

#: The ⟨oe⟩ of Lexique that French writes ⟨œ⟩: cœur, œil, fœtus, phœnix, but not coefficient. The words in ⟨œ⟩ before
#: another consonant (œdème) are not here: Lexique has [ø], and the TLFi and the rules have [e].
LIGATURE = re.compile("oe(?=u|il)|(?<=^f)oe(?=hn|tus)|(?<=^ph)oe")

#: Lexique code -> spec symbol (Lexique 3 manual, table of the phonetic codes).
#: ``°`` is the schwa and ``3`` the schwa that can be dropped.
PHONES = {
    "a": "a", "i": "i", "y": "y", "u": "u", "o": "o", "O": "ɔ", "e": "e", "E": "ɛ", "°": "ə", "3": "ə",
    "2": "ø", "9": "œ", "5": "ɛ̃", "1": "œ̃", "@": "ɑ̃", "§": "ɔ̃", "j": "j", "8": "ɥ", "w": "w",
    "p": "p", "b": "b", "t": "t", "d": "d", "k": "k", "g": "ɡ", "f": "f", "v": "v", "s": "s", "z": "z",
    "S": "ʃ", "Z": "ʒ", "m": "m", "n": "n", "N": "ɲ", "l": "l", "R": "ʁ", "x": "χ", "G": "ŋ",
}
#: Spellings of one sound, or of two free variants of a word, folded in order.
FOLDS = (
    ("œ̃", "ɛ̃"), ("ɛ̃", "5"), ("ɑ̃", "@"), ("ɔ̃", "§"), ("ø", "œ"), ("ɛ", "e"), ("ɔ", "o"), ("ɑ", "a"),
    ("ɲ", "nj"), ("ŋ", "nɡ"), ("ɥ", "y"), ("w", "u"), ("j", "i"),
    # catéchisme: Martinon (1913: 275) and TLFi (-isme) have [s], Lexique has [z].
    ("zm", "sm"),
)
#: The readings of the letters, for the acronyms that Lexique spells out (tv [teve]).
LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz",
                   "a be se de ə ɛf ʒe aʃ i ʒi ka ɛl ɛm ɛn o pe ky ɛʁ ɛs te y ve dubləve iks iɡʁɛk zɛd".split()))


def to_ipa(phon: str) -> str | None:
    """The Lexique reading *phon* in the spec symbols, or ``None`` for a code outside the table."""
    if any(c not in PHONES for c in phon):
        return None
    # French has no [o] before a final [ʁ]: ignorent is iNoR beside ignore iNOR.
    return unicodedata.normalize("NFC", re.sub("oʁ$", "ɔʁ", "".join(PHONES[c] for c in phon)))


def fold(ipa: str, schwa: str = "") -> str:
    """*ipa* without the differences between free variants. *schwa* replaces each [ə]."""
    ipa = ipa.replace("ə", schwa)
    for spelling, sound in FOLDS:
        ipa = ipa.replace(unicodedata.normalize("NFC", spelling), sound)
    return re.sub(r"(.)\1+", r"\1", ipa)


def alike(left: str, right: str) -> bool:
    """Whether two readings differ in nothing but free variants (premier [pʁømje] or [pʁəmje])."""
    return any(fold(left, a) == fold(right, b) for a in ("", "œ") for b in ("", "œ"))


def segments(ipa: str) -> list[str]:
    """*ipa* cut into letters, each with its combining marks."""
    return [unicodedata.normalize("NFC", s) for s in re.findall(r".[\u0300-\u036f]*", unicodedata.normalize("NFD", ipa))]


def last_vowel(sounds: list[str]) -> str:
    """The last vowel of *sounds*, or nothing."""
    return next((s for s in reversed(sounds) if s[0] in lb.IPA_VOWELS), "")


def to_spec(reading: str, rules: str) -> str:
    """*reading* with the free variants of the *rules* before its last vowel.

    Lexique writes [komɑ̃s] for *commencent* where the spec writes [kɔmɑ̃s] for
    *commence*. The two forms of a word must not differ in that. The last vowel
    stays that of Lexique, because the rules chose its height for another
    syllable (*peuvent* [pœv], rules [pøvɑ̃]).

    A schwa that only the rules have is a free variant between two consonants
    (*petite*). Next to a vowel, or after a vowel that the rules misread, it is
    a part of the error: *interviewé* [ɛ̃tɛʁvjəwe], *skateboard* [skatəbɔaʁ].
    """
    source, target = segments(reading), segments(rules)
    last = max((i for i, s in enumerate(source) if s[0] in lb.IPA_VOWELS), default=0)
    out: list[str] = []
    match = SequenceMatcher(None, [fold(s, "ə") for s in source], [fold(s, "ə") for s in target], autojunk=False)
    for op, i1, i2, j1, j2 in match.get_opcodes():
        if op == "equal":
            out += [target[j] if i < last and source[i] not in "ijyɥuw" else source[i]
                    for i, j in zip(range(i1, i2), range(j1, j2))]
        elif (op == "insert" and target[j1:j2] == ["ə"] and 0 < i1 < last
              and not {source[i1 - 1][0], source[i1][0]} & lb.IPA_VOWELS
              and alike(last_vowel(source[:i1]), last_vowel(target[:j1]))):
            out.append("ə")
        else:
            out += source[i1:i2]
    return "".join(out)


def is_expansion(word: str, ipa: str) -> bool:
    """Whether *ipa* reads *word* as the word that it abbreviates (mme [madam], etc)."""
    phones = len([c for c in ipa if unicodedata.category(c)[0] == "L"])
    letters = len(word) + word.count("x")
    return phones > letters and fold(ipa) != fold("".join(LETTERS.get(c, c) for c in word))


def spellings(word: str) -> set[str]:
    """*word* as Lexique writes it, and with the ligature ⟨œ⟩ that Lexique never writes."""
    return {word, LIGATURE.sub("œ", word)}


def read_dictionary(text: str) -> tuple[dict[str, list[str]], frozenset[str]]:
    """The readings of each word form, the most frequent first, and the words that are verb forms only."""
    readings: dict[str, Counter] = defaultdict(Counter)
    classes: dict[str, set[str]] = defaultdict(set)
    for row in csv.DictReader(text.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
        for word in spellings(lb.lexicon_key(row["ortho"])):
            classes[word].add(row["cgram"])
            if ipa := to_ipa(row["phon"]):
                readings[word][ipa] += float(row["freqfilms2"]) + float(row["freqlivres"])
    return ({word: [ipa for ipa, _ in found.most_common()] for word, found in readings.items()},
            frozenset(word for word, found in classes.items() if found <= {"VER", "AUX"}))


def read_singulars(text: str) -> dict[str, str]:
    """The singular of each noun or adjective of Lexique that is a plural in ⟨-s⟩."""
    rows = list(csv.DictReader(text.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE))
    words = {word for row in rows for word in spellings(lb.lexicon_key(row["ortho"]))}
    plurals = {word for row in rows if row.get("nombre") == "p" for word in spellings(lb.lexicon_key(row["ortho"]))}
    return {word: word[:-1] for word in sorted(plurals - PLURALS_WITH_A_SOUND_OF_THEIR_OWN)
            if word.endswith("s") and word[:-1] in words}


def rules_readings(words: list[str]) -> dict[str, list[str]]:
    """The readings that the rules alone give each word: without and with the packaged fragments."""
    engines = prune_check.rules_engines(CODE)
    return {word: [engine.transcribe_word(word) for engine in engines] for word in words}


def select(dictionary: dict[str, list[str]], verbs: frozenset[str],
           gold: dict[str, list[str]], singulars: dict[str, str] | None = None) -> tuple[dict[str, str], dict]:
    """The entries that *dictionary* gives, and the report of the selection.

    The plural mark ⟨-s⟩ is mute, so a plural of *singulars* sounds as its
    singular. The *gold* of the singular checks a plural that *gold* lacks,
    when it has no reading like that of the dictionary. When it confirms the
    dictionary reading of the singular, the plural takes that reading
    (*bienfaisants*).

    A word that the rules read right only with the fragment, or only without
    it, keeps its entry, as in ``prune_check.py``.

    *gold* refutes no verb form in ⟨-ent⟩ or ⟨-ions⟩: WikiPron reads some of
    them as nouns (*livrent* [livʁɑ̃], *sentions* [sɑ̃sjɔ̃]).
    """
    spec = get_spec(CODE)
    inventory = phoneme_inventory(spec)
    counts = Counter({"words of the dictionary": len(dictionary)})
    homographs, against, pending = [], [], {}
    for word, readings in sorted(dictionary.items()):
        if not lb.WORD_RE.match(word) or len(word) == 1:
            counts["not a word of letters"] += 1
        elif word in spec.word_exceptions:
            counts["held by the spec's word_exceptions"] += 1
        elif word in lb.HOMOGRAPHS[CODE] or any(not alike(readings[0], r) for r in readings):
            counts["homograph"] += 1
            homographs.append(word)
        elif is_expansion(word, readings[0]):
            counts["abbreviation read in full"] += 1
        elif outside_inventory(tokenize(readings[0], spec), inventory):
            counts["a sound outside the spec inventory"] += 1
        else:
            pending[word] = readings[0]
    gold, corrected = dict(gold), {}
    for word, single in (singulars or {}).items():
        # A noun in ⟨-ers⟩ is not the infinitive that WikiPron may read (posters, bitters).
        check = [g for g in gold.get(single, []) if not (word.endswith("ers") and g.endswith("e"))]
        if word not in pending or word in gold or not check or any(alike(pending[word], g) for g in check):
            continue
        gold[word] = check
        said = dictionary[single]
        if any(alike(said[0], g) for g in check) and all(alike(said[0], r) for r in said):
            corrected[word] = said[0]
    pending.update(corrected)
    rules = rules_readings(list(pending))
    entries = {}
    for word, ipa in pending.items():
        if all(alike(ipa, r) for r in rules[word]):
            counts["the rules give the dictionary reading"] += 1
        elif not (word in verbs and word.endswith(("ent", "ions"))) and word in gold \
                and all(any(alike(r, g) for g in gold[word]) for r in rules[word]):
            against.append(word)
        else:
            entries[word] = to_spec(ipa, rules[word][0])
    counts["WikiPron has the reading of the rules"] = len(against)
    counts["a plural with the reading of its singular"] = len(corrected)
    counts["entries"] = len(entries)
    return entries, {"counts": dict(counts), "homographs": homographs, "refuted": against,
                     "corrected": sorted(corrected)}


def sidecar(kind: str, command: str) -> dict:
    notes = "citations" if kind == "exception" else "gaps"
    meta = {**SOURCE, "code": CODE, "kind": kind, "tier": "lexicon-derived", "build_command": command,
            "o2i_version": VERSION_STR, "stress": "rules", "reasons": {}, "reason_basis": {}, notes: {}}
    if kind == "patch":
        meta["reasons"][EVERY_WORD] = "unclassified"
        meta["gaps"][EVERY_WORD] = f"lead: {CODE} spelling rules not audited"
    return meta


def build(dictionary: dict[str, list[str]], verbs: frozenset[str], gold: dict[str, list[str]],
          command: str, out: Path, singulars: dict[str, str] | None = None) -> dict:
    entries, report = select(dictionary, verbs, gold, singulars)
    lb.write_lexicon(out / CODE, SOURCE["source"], {}, sidecar("exception", command))
    lb.write_lexicon(out / PATCH_DIR / CODE, SOURCE["source"], entries, sidecar("patch", command))
    return report


def read_check(cache: Path) -> dict[str, list[str]]:
    """The WikiPron readings, by word."""
    path = cache / "gold" / "fra_latn_broad.tsv"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(CHECK_URL, path)
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != CHECK_SHA256:
        raise SystemExit(f"{path} is not the file at {CHECK_URL}")
    out: dict[str, list[str]] = defaultdict(list)
    for line in data.decode("utf-8").splitlines():
        word, reading = line.split("\t")[:2]
        out[lb.lexicon_key(word)].append(unicodedata.normalize("NFC", re.sub("[ ː.‿]", "", reading)))
    return dict(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dictionary", type=Path, required=True, help="Lexique383.tsv")
    ap.add_argument("--out", type=Path, default=ROOT / "o2i_lexicons" / "data")
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--report", type=Path)
    args = ap.parse_args(argv)
    data = args.dictionary.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE["source_sha256"]:
        raise SystemExit(f"{args.dictionary} is not the file at {SOURCE['source_url']}")
    text = data.decode("utf-8")
    report = build(*read_dictionary(text), {**read_check(args.cache), **CHECK_WORDS},
                   f"python scripts/build_french_lexicon.py --dictionary {args.dictionary.name}", args.out,
                   read_singulars(text))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report["counts"], ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

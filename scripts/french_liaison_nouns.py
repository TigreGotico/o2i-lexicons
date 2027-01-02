"""Write the nouns that gros, mauvais, vieux, plein, ancien, etc link with into the French fragment.

    python scripts/french_liaison_nouns.py --dictionary Lexique383.tsv

These adjectives have one form for the singular and the plural (*gros*) or are
singular (*plein*), and most of them are nouns too. The spelling of the next word
does not show whether it is a noun (*un gros arbre*) or a verb (*le gros arrive*),
so the two rules name the nouns. Lexique 3.83 gives the part of speech and the
frequency of each form, and :func:`liaison_nouns` states the limits.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from orthography2ipa import G2P  # noqa: E402

import lexicon_build as lb  # noqa: E402
from build_french_lexicon import CODE, SOURCE, spellings  # noqa: E402

FRAGMENT = ROOT / "o2i_lexicons" / "data" / "fragments" / "fr.json"
#: The least frequency of the noun, in occurrences per million words (the mean of films and books).
MIN_FREQUENCY = 2.0
#: The least share of the noun in all uses of the form.
MIN_NOUN = 0.3
#: The largest share of the uses that are neither a noun nor an adjective (a verb, an adverb, etc).
MAX_OTHER = 0.2
#: Nouns outside these two shares that are in the list all the same. The verb *élève* is rare after these
#: adjectives, and the participle *été* stands after a form of *avoir* only.
NAMED = frozenset({"élève", "été"})
VOWEL = re.compile("[aàâeéèêëiîïoôœuûühy]")


def liaison_nouns(text: str) -> list[str]:
    """The nouns of Lexique, singular and plural, that start with a vowel sound and are not feminine only."""
    uses: dict[str, Counter] = defaultdict(Counter)
    nouns: Counter = Counter()
    for row in csv.DictReader(text.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE):
        word = lb.lexicon_key(row["ortho"])
        if len(word) < 2 or not VOWEL.match(word):
            continue
        frequency = (float(row["freqfilms2"]) + float(row["freqlivres"])) / 2
        uses[word][row["cgram"].split(":")[0]] += frequency
        if row["cgram"] == "NOM" and row["genre"] != "f":
            nouns[word] += frequency
    engine = G2P(CODE)
    found: set[str] = set()
    for word, frequency in nouns.items():
        total = sum(uses[word].values())
        other = total - uses[word]["NOM"] - uses[word]["ADJ"]
        if frequency < MIN_FREQUENCY:
            continue
        if word not in NAMED and (frequency < MIN_NOUN * total or other > MAX_OTHER * total):
            continue
        # The spec knows the aspirate h (les héros) and the other words that take no liaison (les yaourts).
        if "‿" in engine.transcribe(f"les {word}"):
            found |= spellings(word)
    return sorted(found)


def pattern(nouns: list[str]) -> str:
    """The ``right_joined_spelling`` of the two rules."""
    return f"^(?:{'|'.join(map(re.escape, nouns))})$".replace(r"\-", "-")


def main(argv: list[str] | None = None) -> int:
    """Read Lexique and rewrite the two rules of the fragment."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dictionary", type=Path, required=True, help="Lexique383.tsv")
    ap.add_argument("--fragment", type=Path, default=FRAGMENT)
    args = ap.parse_args(argv)
    data = args.dictionary.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE["source_sha256"]:
        raise SystemExit(f"{args.dictionary} is not the file at {SOURCE['source_url']}")
    nouns = liaison_nouns(data.decode("utf-8"))
    fragment = json.loads(args.fragment.read_text(encoding="utf-8"))
    rules = [rule for rule in fragment["sandhi"] if re.search("gros|plein\\|", rule["left_joined_spelling"])
             and "right_spelling" not in rule and not rule["right_joined_spelling"].endswith("[sxz]$")]
    if len(rules) != 2:
        raise SystemExit(f"{args.fragment} has {len(rules)} rules with a list of nouns, not 2")
    for rule in rules:
        rule["right_joined_spelling"] = pattern(nouns)
    args.fragment.write_text(json.dumps(fragment, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(nouns)} nouns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

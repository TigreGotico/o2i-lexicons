"""List the nl-NL rows that Dutch Wiktionary contradicts.

    python scripts/nl_wiktionary_refusals.py raw-wiktextract-data.jsonl.gz kaikki.org-dictionary-Dutch.jsonl

The inputs are two extracts of kaikki.org (wiktextract): nlwiktionary, and the
Dutch words of enwiktionary. The script
reads the words of the packaged nl-NL files and writes
``sources/nl-NL/refused.tsv``, which ``build_nl_int_residual.py`` reads. A word
is refused when each nl.wiktionary reading with the same number of syllables
puts the stress on another syllable, or when the rules give an nl.wiktionary
reading, with its stress, and the row does not. A row
stays when an enwiktionary reading has its stress, or its sounds where the
sounds are the difference. The words that the file already
holds stay. After a run, build the lexicon again.
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import orthography2ipa

import nl_notation as nl
from build_nl_int_residual import CODE, REFUSED, read_rows

#: The notations of nl.wiktionary and of the spec, on one broad notation.
_BROAD = (("ɛɪ̯", "ɛi"), ("ɛɪ", "ɛi"), ("œʏ̯", "œy"), ("ʌu", "ɑu"), ("ɑʊ", "ɑu"), ("eᵊ", "e"), ("øᵊ", "ø"), ("oᵊ", "o"),
          ("ɪː", "e"), ("w", "ʋ"), ("β̞", "ʋ"), ("g", "ɡ"), ("ɣ", "χ"), ("x", "χ"), ("h", "ɦ"), ("ʀ", "r"),
          ("ʁ", "r"), ("ɾ", "r"), ("ɹ", "r"), ("ɵ", "ʏ"), ("ʉ", "ʏ"), (":", "ː"))
#: An open ⟨e o eu⟩ that the spec writes as a diphthong. After the pairs above,
#: so that [ɛi] and [ɑu] stay.
_MID = (("ei", "e"), ("øy", "ø"), ("ou", "o"), ("ɔi", "ɔj"))


def broad(ipa: str) -> str:
    ipa = unicodedata.normalize("NFC", ipa).strip("/[] ").replace("'", nl.STRESS)
    for old, new in _BROAD + _MID:
        ipa = ipa.replace(old, new)
    return re.sub("[ˌ. ͡\u032f\u0325ː]", "", ipa)


def variants(ipa: str) -> set[str]:
    """The reading with and without each part in parentheses."""
    return {broad(ipa.replace("(", "").replace(")", "")), broad(re.sub(r"\([^)]*\)", "", ipa))}


def stressed(ipa: str) -> tuple[int, int]:
    """The number of vowels before the stressed one, and of all vowels."""
    return sum(map(nl.is_vowel, nl.tokens(ipa.partition(nl.STRESS)[0]))), sum(map(nl.is_vowel, nl.tokens(ipa)))


def contradicts(row: str, rules: str, dutch: list[str], english: list[str]) -> bool:
    """Whether the nl.wiktionary readings *dutch* refute *row* and no reading of *english* supports it."""
    found, other = (set().union(*map(variants, readings)) for readings in (dutch, english))
    ours = stressed(broad(row))
    theirs = {s for r in found if r.count(nl.STRESS) == 1 and (s := stressed(r))[1] == ours[1]}
    if theirs and ours not in theirs:
        return ours not in map(stressed, other)
    by_rules, by_row = ((b.replace(nl.STRESS, ""), stressed(b)) for b in (broad(rules), broad(row)))
    exact, supported = ({(r.replace(nl.STRESS, ""), stressed(r)) for r in readings if r.count(nl.STRESS) == 1}
                        for readings in (found, other))
    return by_rules in exact and by_row not in exact | supported


def read_extract(path: Path, words: set[str]) -> dict[str, list[str]]:
    readings: dict[str, list[str]] = {}
    with (gzip.open if path.suffix == ".gz" else open)(path, "rt", encoding="utf-8") as lines:
        for line in lines:
            if '"ipa"' not in line:
                continue
            entry = json.loads(line)
            if entry.get("lang_code") == "nl" and entry["word"] in words:
                readings.setdefault(entry["word"], []).extend(s["ipa"] for s in entry["sounds"] if s.get("ipa"))
    return readings


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("nlwiktionary", type=Path)
    ap.add_argument("enwiktionary", type=Path)
    ap.add_argument("--out", type=Path, default=REFUSED)
    args = ap.parse_args()
    refused = {w: r["nl_wiktionary"] for w, r in read_rows(args.out).items()} if args.out.exists() else {}
    rows = orthography2ipa.packaged_lexicon(CODE, patches=True)
    readings = read_extract(args.nlwiktionary, set(rows))
    english = read_extract(args.enwiktionary, set(rows))
    engine = orthography2ipa.G2P(CODE, pipeline=orthography2ipa.Pipeline(lexicon={}))
    new = {w: " ".join(dict.fromkeys(readings[w])) for w, row in rows.items()
           if w in readings and contradicts(row, engine.transcribe_word(w), readings[w], english.get(w, []))}
    refused |= new
    args.out.write_text("word\tnl_wiktionary\n" + "".join(f"{w}\t{r}\n" for w, r in sorted(refused.items())),
                        encoding="utf-8")
    print(f"{len(rows)} rows, {len(readings)} with an nl.wiktionary reading, {len(new)} contradicted")
    return 0


if __name__ == "__main__":
    sys.exit(main())

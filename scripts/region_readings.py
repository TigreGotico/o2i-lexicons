"""Read every lexicon word in every regional variety, and list what a change moves.

    python scripts/region_readings.py read <out dir> [--jobs N] [--codes CODE ...]
    python scripts/region_readings.py compare <old dir> <new dir>

``read`` reads the words of the national lexicon and of every regional
``word_rows.tsv`` of the language with the installed orthography2ipa and
o2i_lexicons, and writes one ``<code>.json`` for each variety. Run it once in an
environment that holds only the published packages, and once with the changed ones,
with the same ``sources/``.

``compare`` prints each word that reads differently, with the origin of the new
reading: an entry of the variety (``own``), the national entry (``inherited``) or
the rules (``rules``). The rules give a word less than the entry that it had, so
the exit code is 1 when there is a ``rules`` word. In the other two groups, look
for a sound of the variety that is gone.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from orthography2ipa import G2P, get
from orthography2ipa.lexicon import packaged_fragments, packaged_lexicon
from orthography2ipa.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent.parent
#: The variety whose dictionary holds the words of each group.
NATIONAL = {"en": "en-GB", "it": "it-IT", "nl": "nl-NL", "pt": "pt-PT", "pt-BR": "pt-BR"}


def group(code: str) -> str:
    return "pt-BR" if code.startswith(("pt-BR", "pt-UY")) else code[:2]


def row_words(code: str) -> set[str]:
    lines = (ROOT / "sources" / code / "word_rows.tsv").read_text(encoding="utf-8").splitlines()
    return {line.split("\t")[0] for line in lines[1:]}


def varieties() -> dict[str, list[str]]:
    """The varieties with word rows of each group, without the national ones."""
    found: dict[str, list[str]] = {name: [] for name in NATIONAL}
    for path in sorted((ROOT / "sources").glob("*/word_rows.tsv")):
        code = path.parent.name
        if group(code) in found and code not in (*NATIONAL.values(), "en-US"):
            found[group(code)].append(code)
    return found


def entries(code: str) -> set[str]:
    paths = (ROOT / "o2i_lexicons" / "data" / code).glob("*.tsv")
    return {line.split("\t")[0] for path in paths for line in path.read_text(encoding="utf-8").splitlines()}


def words(name: str, codes: list[str]) -> list[str]:
    national = NATIONAL[name]
    return sorted(entries(national).union(*map(row_words, codes)))


def inherited_words(code: str) -> set[str]:
    """The words of the lexicons that *code* takes from other varieties."""
    found: set[str] = set()
    while (code := get(code).lexicon_base):
        found |= entries(code)
    return found


def packaged(load, code: str):
    try:
        return load(code)
    except LookupError:
        return None


def read(code: str, listed: list[str], out: Path) -> tuple[str, int]:
    engine = G2P(code, pipeline=Pipeline(lexicon=packaged(packaged_lexicon, code),
                                         fragments=packaged(packaged_fragments, code)))
    readings = {word: engine.transcribe(word) for word in listed}
    (out / f"{code}.json").write_text(json.dumps(readings, ensure_ascii=False), encoding="utf-8")
    return code, len(readings)


def compare(old: Path, new: Path) -> int:
    """Print the words that differ, and return the count of those that the rules read."""
    found = 0
    for path in sorted(new.glob("*.json")):
        code = path.stem
        before, after = json.loads((old / path.name).read_text()), json.loads(path.read_text())
        if before.keys() != after.keys():
            raise SystemExit(f"{code}: the two runs did not read the same words")
        own, inherited = entries(code), inherited_words(code)
        origins = {w: "own" if w in own else "inherited" if w in inherited else "rules"
                   for w in after if after[w] != before[w]}
        counts = Counter(origins.values())
        found += counts["rules"]
        print(f"{code}: {len(after)} words, {dict(counts)}", file=sys.stderr)
        for word, origin in origins.items():
            print(code, origin, word, before[word], after[word], sep="\t")
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    reader = sub.add_parser("read")
    reader.add_argument("out", type=Path)
    reader.add_argument("--jobs", type=int, default=2)
    reader.add_argument("--codes", nargs="*")
    comparer = sub.add_parser("compare")
    comparer.add_argument("old", type=Path)
    comparer.add_argument("new", type=Path)
    args = ap.parse_args(argv)
    if args.command == "compare":
        return 1 if compare(args.old, args.new) else 0
    args.out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.jobs) as pool:
        jobs = [pool.submit(read, code, listed, args.out)
                for name, codes in varieties().items() for listed in [words(name, codes)]
                for code in codes if not args.codes or code in args.codes]
        for job in jobs:
            print(*job.result(), "words", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())

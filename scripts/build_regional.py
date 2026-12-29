"""Build the packaged lexicon of a regional variety from the national one.

    python scripts/build_regional.py <code>

Each entry of the national lexicon gets the sounds of the variety
(``regional_sounds.py``), and then the rows of ``sources/<code>/word_rows.tsv``
replace the readings that this gets wrong. The file holds only the words that
the variety would read in another way without it, and no word of its spec. Run the script again after a
change of the national lexicon, of the rules of the two varieties or of the rows.
"""
from __future__ import annotations

import argparse
import json
import sys
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from orthography2ipa import G2P, get  # noqa: E402
from orthography2ipa.lexicon import packaged_fragments  # noqa: E402
from orthography2ipa.pipeline import Pipeline  # noqa: E402

import lexicon_build as lb  # noqa: E402
import o2i_lexicons  # noqa: E402
import word_rows  # noqa: E402
from regional_sounds import RegionalSounds  # noqa: E402

PT_PT = ("acores", "alfena", "algarve", "aveiro", "beira", "coimbra", "lisbon", "madeira", "minho", "sao-miguel",
         "terceira", "tras-os-montes", "viana")
PT_BR = ("bahia", "caipira", "ce", "fluminen", "mg", "paraiba", "pr", "sp", "sul")
#: The varieties that this script builds, with the national variety of each. Every other variety keeps all its
#: readings in its rows: its rules are too far from the national ones, or it does not follow the national dictionary.
NATIONAL = {**{f"pt-PT-x-{name}": "pt-PT" for name in PT_PT}, **{f"pt-BR-x-{name}": "pt-BR" for name in PT_BR},
            **{f"nl-NL-x-{name}": "nl-NL" for name in ("groninge", "limburg", "polder")}}
#: The rules of Terceira have no source for the height of e and o, so the dictionary entry gives it.
KEEP_MID = {"pt-PT-x-terceira"}


def by_the_rules(code: str, words: list[str]) -> dict[str, str]:
    """The reading of each word without a lexicon."""
    try:
        fragments = packaged_fragments(code)
    except LookupError:
        fragments = ()
    engine = G2P(code, pipeline=Pipeline(lexicon={}, fragments=fragments))
    return {word: engine.transcribe_word(word) for word in words}


def readings(code: str) -> tuple[dict[str, str], dict[str, str]]:
    """The regional reading of each word of the national lexicon, and its reading without the regional file."""
    national = word_rows.read_entries(o2i_lexicons.tsv_path(NATIONAL[code]))
    words = list(national)
    region = by_the_rules(code, words)
    sounds = RegionalSounds(by_the_rules(NATIONAL[code], words), region, keep_mid=code in KEEP_MID)
    return ({word: sounds.read(word, entry) for word, entry in national.items()},
            national if get(code).lexicon_base else region)


def build(code: str, rows: dict[str, tuple[str, str, str]]) -> tuple[dict[str, str], dict]:
    computed, without = readings(code)
    own = get(code).word_exceptions or {}  # these win over an inherited entry
    entries = {word: ipa for word, ipa in computed.items() if ipa != without[word] and word not in own}
    meta = o2i_lexicons.load_meta(code)
    meta.pop("word_rows", None)
    engine = version("orthography2ipa")
    meta |= {
        "build_command": f"python scripts/build_regional.py {code}",
        "o2i_version": engine,
        "reasons": {"*": "irregular"},
        "citations": {"*": f"the {NATIONAL[code]} entry with the sounds of {code}, by the rules of orthography2ipa"},
        "reason_basis": {"irregular": word_rows.BASIS["irregular"]},
    }
    word_rows.add(entries, meta, code, rows)
    return dict(sorted(entries.items())), meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("code", choices=sorted(NATIONAL))
    args = ap.parse_args(argv)
    rows = word_rows.read_rows(ROOT / "sources" / args.code / "word_rows.tsv")
    entries, meta = build(args.code, rows)
    path = o2i_lexicons.tsv_path(args.code)
    lb.write_lexicon(path.parent, path.stem, entries, meta)
    print(json.dumps({"code": args.code, "rows in": len(rows), "entries out": len(entries)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())

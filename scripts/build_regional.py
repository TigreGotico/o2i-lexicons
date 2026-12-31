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
from regional_sounds import SOUND, RegionalSounds, align, is_vowel, sounds as sounds_of  # noqa: E402

PT_PT = ("acores", "alfena", "algarve", "aveiro", "beira", "lisbon", "madeira", "minho", "sao-miguel",
         "terceira", "tras-os-montes", "viana")
PT_BR = ("bahia", "caipira", "ce", "fluminen", "mg", "paraiba", "pr", "sp", "sul")
#: The varieties that this script builds, with the national variety of each. Every other variety keeps all its
#: readings in its rows: its rules are too far from the national ones, or it does not follow the national dictionary.
NATIONAL = {**{f"pt-PT-x-{name}": "pt-PT" for name in PT_PT}, **{f"pt-BR-x-{name}": "pt-BR" for name in PT_BR},
            **{f"nl-NL-x-{name}": "nl-NL" for name in ("groninge", "limburg", "polder")},
            "nl-BE-x-antwerp": "nl-BE"}
#: The rules of Terceira have no source for the height of e and o, so the dictionary entry gives it.
KEEP_MID = {"pt-PT-x-terceira"}
#: The vowels that a variety makes long in a stressed syllable only (its spec, ``NL_BE_X_ANTWERP_LONG_STRESSED_I``).
STRESSED_LONG = {"nl-BE-x-antwerp": ("i", "u")}
SIBILANT = {"s", "z", "ʃ", "ʒ", "s̺", "z̺"}
#: The first sound of a member that makes a final sibilant before it voiced.
VOICED_CONSONANT = tuple("bdɡvzʒmnɲɾʁʀlʎɫβðɣ")


def rules_of(code: str) -> G2P:
    """An engine that reads with the rules of *code* and no lexicon."""
    try:
        fragments = packaged_fragments(code)
    except LookupError:
        fragments = ()
    return G2P(code, pipeline=Pipeline(lexicon={}, fragments=fragments))


def by_the_rules(code: str, words: list[str]) -> dict[str, str]:
    """The reading of each word without a lexicon."""
    engine = rules_of(code)
    return {word: engine.transcribe_word(word) for word in words}


def at_members(reading: str, spaced: list[str], finals: dict[int, str]) -> str:
    """*reading* with the sibilant at the end of each named member replaced by that of *finals*; "" removes it.
    A boundary with no sibilant in *reading* keeps none.

    *spaced* is the rule reading of the members written as separate words. It gives the place of each boundary.
    """
    parts = SOUND.findall(reading)
    at = [i for i, part in enumerate(parts) if part not in "ˈˌ "]
    members = [[sound.ipa for sound in sounds_of(word)] for word in spaced]
    pairs = {j: i for i, j in align(sounds_of(reading), sounds_of("".join(spaced))) if j is not None}
    for k, sound in sorted(finals.items(), reverse=True):
        onset = next(n for n, ipa in enumerate(members[k + 1]) if is_vowel(ipa))
        vowel = pairs.get(sum(map(len, members[:k + 1])) + onset)
        if vowel is None:
            continue
        # the variety can put a glide in the onset that the spaced reading lacks, so glides do not count
        first, left = vowel, sum(ipa not in ("w", "j") for ipa in members[k + 1][:onset])
        while first and (left or parts[at[first - 1]] in ("w", "j")):
            first -= 1
            left -= parts[at[first]] not in ("w", "j")
        if first and parts[at[first - 1]] in SIBILANT:
            parts[at[first - 1]] = sound
    return "".join(parts)


def member_finals(code: str, words: list[str]) -> dict[str, tuple[list[str], dict[int, str]]]:
    """For each hyphenated word of *words*: the spaced reading, and the sound that the variety gives a final
    ⟨s z⟩ of a member.

    The sound is that of the member written as a separate word before the next one, with three changes. Before a
    voiced consonant, a voiceless sibilant is [ʒ]: the sandhi rules match [ʃ] only, and an apical variety keeps
    the pt-PT [ʃ ʒ] there. Before [ʒ], the sibilant drops. Before a vowel, a letter that the spec gives [z̺]
    (⟨s⟩ by ``intervocalic_cross_word``, ⟨z⟩ by its value) is [z̺], which the sandhi rules do not give.
    """
    engine = rules_of(code)
    spec = get(code)
    apical = {"s": spec.positional_graphemes["s"]["intervocalic_cross_word"][0] == "z̺",
              "z": spec.graphemes["z"][0] == "z̺"}
    found = {}
    for word in words:
        members = word.split("-")
        if len(members) == 1 or not any(member.endswith(("s", "z")) for member in members[:-1]):
            continue
        spaced = engine.transcribe(" ".join(members)).split(" ")
        if len(spaced) != len(members) or not all(
                any(is_vowel(s.ipa) for s in sounds_of(member)) for member in spaced):
            continue
        finals = {}
        for k, member in enumerate(members[:-1]):
            if not member.endswith(("s", "z")):
                continue
            last, onset = sounds_of(spaced[k])[-1].ipa, sounds_of(spaced[k + 1])[0].ipa
            if onset == "ʒ":
                finals[k] = ""
            elif is_vowel(onset) and apical[member[-1]]:
                finals[k] = "z̺"
            elif onset.startswith(VOICED_CONSONANT) and last in ("s", "s̺", "ʃ"):
                finals[k] = "ʒ"
            elif last in SIBILANT:
                finals[k] = last
        if finals:
            found[word] = spaced, finals
    return found


def readings(code: str) -> tuple[dict[str, str], dict[str, str]]:
    """The regional reading of each word of the national lexicon, and its reading without the regional file."""
    national = word_rows.read_entries(o2i_lexicons.tsv_path(NATIONAL[code]))
    words = list(national)
    region = by_the_rules(code, words)
    sounds = RegionalSounds(by_the_rules(NATIONAL[code], words), region, keep_mid=code in KEEP_MID,
                            stressed_long=STRESSED_LONG.get(code, ()))
    computed = {}
    joined = member_finals(code, words) if NATIONAL[code] == "pt-PT" else {}
    for word, entry in national.items():
        if word not in joined:
            computed[word] = sounds.read(word, entry)
            continue
        # the rules read a member final as [ʃ]: compare the entry with them in that form, then set the sound
        spaced, finals = joined[word]
        computed[word] = at_members(sounds.read(word, at_members(entry, spaced, dict.fromkeys(finals, "ʃ"))),
                                    spaced, finals)
    return computed, national if get(code).lexicon_base else region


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

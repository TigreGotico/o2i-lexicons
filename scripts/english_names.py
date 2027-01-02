"""Write the Dutch reading of English names as word rows.

    python scripts/english_names.py <nl-NL|nl-BE>

``sources/nl-NL/english_names.tsv`` holds each name with the phones of its
CMUdict entry, or with phones that spell the reading of the source that the
row names. The sound table and its sources are in
``docs/languages/nl-english-names.md``. The script replaces the rows of the
names in ``sources/<code>/word_rows.tsv``. Each name also gets its possessive
forms, for example *mikes* and *mike's*, unless another row or the packaged
lexicon has that word.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import word_rows

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "sources"
NAMES = SOURCES / "nl-NL" / "english_names.tsv"
DUTCH_WORDS = {"frans", "laurens"}  # the rules read them right, so no row shows that they are Dutch
NOTE = ", with the sounds of docs/languages/nl-english-names.md"

VOWELS = {"AA": "ɑ", "AE": "ɛ", "AH": "ʏ", "AO": "ɒː", "AW": "ɑu", "AY": "ɑj", "EH": "ɛ", "ER": "ʏɹ", "EY": "ei",
          "IH": "ɪ", "IY": "i", "OW": "ou", "OY": "ɔi", "UH": "u", "UW": "u"}
CONSONANTS = {"B": "b", "CH": "tʃ", "D": "d", "DH": "d", "F": "f", "G": "ɡ", "HH": "ɦ", "JH": "dʒ", "K": "k", "L": "l",
              "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "r", "S": "s", "SH": "ʃ", "T": "t", "TH": "t", "V": "v",
              "W": "ʋ", "Y": "j", "Z": "z", "ZH": "ʒ"}
DEVOICED = {"b": "p", "d": "t", "v": "f", "z": "s", "ɡ": "k", "dʒ": "tʃ", "ʒ": "ʃ"}
ONSETS = {*CONSONANTS} - {"NG"} | {
    "P L", "P R", "B L", "B R", "T R", "T W", "D R", "D W", "K L", "K R", "K W", "G L", "G R", "G W", "F L", "F R",
    "TH R", "SH R", "S P", "S T", "S K", "S M", "S N", "S L", "S W", "S P L", "S P R", "S T R", "S K R", "S K W",
    "HH Y", "K Y", "M Y", "F Y", "B Y", "P Y", "N Y"}


def dutch_reading(name: str, phones: str) -> str:
    units = phones.split()
    vowel = [u[:-1] in VOWELS for u in units]
    stressed = next(i for i, u in enumerate(units) if u.endswith("1"))
    onset = stressed
    while onset and " ".join(units[onset - 1:stressed]) in ONSETS:
        onset -= 1
    letters = re.findall("[aeiouy]+", re.sub("^mc", "mac", name))
    out = []
    for i, unit in enumerate(units):
        if i == onset:
            out.append("ˈ")
        after = units[i + 1] if i + 1 < len(units) else ""
        if vowel[i]:
            spelling = letters[min(sum(vowel[:i]), len(letters) - 1)]
            out.append(_vowel(name, spelling, unit[:-1], unit[-1], after, i + 2 < len(units) and vowel[i + 2]))
        else:
            out.append("ɹ" if unit == "R" and not (after and vowel[i + 1]) else CONSONANTS[unit])
    return _assimilate(out)


def _vowel(name, spelling, sound, stress, after, open_r):
    if sound == "ER":
        r = "r" if after[:-1] in VOWELS else "ɹ"
        return ("ə" if stress == "0" else "ʏ") + r
    if sound == "AH" and stress == "0":
        return "aː" if not after and name.endswith(("a", "ah")) else "ə"
    if sound == "AO" and after == "R":
        return "oᵊ" if open_r else "ɔ"
    if sound == "AA" and after == "R":
        return "ɔ" if open_r else "ɑ"
    if sound == "AA" and (spelling[0] == "o" or "wa" in name):
        return "ɔ"
    if sound in ("AW", "AY") and after == "R" and not open_r:
        return VOWELS[sound] + "ə"
    if after == "R" and not open_r and sound in ("EH", "IH"):
        return {"EH": "ɛː", "IH": "iː"}[sound]
    if after == "R" and sound in ("IH", "IY"):
        return "iː"
    return VOWELS[sound]


def _assimilate(out):
    for i in range(len(out) - 1, -1, -1):
        rest = [u for u in out[i + 1:] if u != "ˈ"]
        if out[i] in DEVOICED and (not rest or rest[0] in {*DEVOICED.values(), "ɦ"}):
            out[i] = DEVOICED[out[i]]
        elif out[i] == "z" and i and out[i - 1] in DEVOICED.values():
            out[i] = "s"
        elif out[i] == "n" and rest and rest[0] in ("p", "b"):
            out[i] = "m"
        elif out[i] == "n" and rest and rest[0] in ("k", "ɡ"):
            out[i] = "ŋ"
    text = "".join(out)
    return re.sub(r"([bdfɡklmnprstvzʋ])(ˈ?)\1", r"\2\1", text)


def possessives(name: str, reading: str) -> dict[str, str]:
    """The forms of *name* in ⟨s⟩ and ⟨'s⟩. A name that ends in a sibilant has none."""
    if reading[-1] in "sʃ":
        return {}
    return {name + "s": reading + "s", name + "'s": reading + "s"}


def belgian(reading: str) -> str:
    """*reading* of nl-NL with the sounds of nl-BE."""
    for dutch, flemish in (("ei", "eː"), ("ou", "oː"), ("oᵊ", "oː"), ("ʋ", "w")):
        reading = reading.replace(dutch, flemish)
    return re.sub("ɹ(?=ˈ?[ptk]|$)", "r̥", reading).replace("ɹ", "r")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("code", choices=["nl-NL", "nl-BE"])
    code = parser.parse_args().code
    path = SOURCES / code / "word_rows.tsv"
    old = word_rows.read_rows(path)
    rows = {word: row for word, row in old.items() if not row[2].endswith(NOTE)}
    taken = word_rows.read_entries(ROOT / "o2i_lexicons" / "data" / code / "ipadict.tsv").keys() - old.keys()
    _, *names = [line.split("\t") for line in NAMES.read_text(encoding="utf-8").splitlines()]
    listed, forms = {}, {}
    for name, phones, source in names:
        reading = dutch_reading(name, phones)
        listed[name] = (reading, source)
        for form, form_reading in possessives(name, reading).items():
            forms[form] = (form_reading, f"possessive of {name}: {source}")
    forms = {form: row for form, row in forms.items() if form not in {*taken, *rows, *DUTCH_WORDS}}
    for word, (reading, source) in {**forms, **listed}.items():
        rows[word] = (belgian(reading) if code == "nl-BE" else reading, "loanword", source + NOTE)
    lines = ["\t".join(word_rows.HEADER), *("\t".join((word, *rows[word])) for word in sorted(rows))]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"names in: {len(names)}, rows out: {len(rows)}")


if __name__ == "__main__":
    main()

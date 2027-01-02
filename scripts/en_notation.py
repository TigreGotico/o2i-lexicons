"""Put the readings of Britfone and CMUdict in the notation of the o2i English specs.

A reading becomes a list of phones and the index of the phone with the primary
stress. Secondary stress is dropped. :func:`to_ipa` writes the list with the
stress mark before the onset of the stressed syllable.
"""
from __future__ import annotations


from orthography2ipa.stress import syllabify_for_mark
from orthography2ipa.types import StressRules

from lexicon_build import IPA_VOWELS

#: ARPABET, without its stress digit, to the en-US spec. The spec writes no
#: length mark (Wells 1982 vol. 3 §6.1.1). AH and ER depend on the stress.
ARPABET = {
    "AA": "ɑ", "AE": "æ", "AH": "ʌ", "AO": "ɔ", "AW": "aʊ", "AY": "aɪ", "EH": "ɛ",
    "ER": "ɝ", "EY": "eɪ", "IH": "ɪ", "IY": "i", "OW": "oʊ", "OY": "ɔɪ", "UH": "ʊ",
    "UW": "u", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "F": "f", "G": "ɡ", "HH": "h",
    "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ", "P": "p", "R": "ɹ",
    "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "V": "v", "W": "w", "Y": "j", "Z": "z",
    "ZH": "ʒ",
}

#: The unstressed AH and ER: the schwa and the r-coloured schwa (en-US spec notes).
UNSTRESSED = {"AH": "ə", "ER": "ɚ"}

#: A stressed close vowel before a coda /r/, as the en-US spec writes NEAR and
#: CURE: here [hɪɹ], cure [kjʊɹ].
BEFORE_CODA_R = {"IY": "ɪ", "UW": "ʊ"}

#: The final letters of a word whose last [ɪə] is the NEAR vowel (atmosphere).
#: Another unstressed [ɪə] is [i] and a schwa, which the en-GB spec writes [iə].
NEAR_SPELLINGS = ("ere", "eer", "ear", "eir", "eres", "eers", "ears", "eare", "shire", "chandelier")

Reading = tuple[list[str], int]


def _is_vowel(phone: str) -> bool:
    return phone[0] in IPA_VOWELS


def britfone_phones(reading: str, word: str = "") -> Reading | None:
    """The Britfone reading (``b ˈʌ t ə n``) of *word*, or ``None`` unless it has one primary stress."""
    phones = reading.replace("g", "ɡ").split()
    stressed = [i for i, p in enumerate(phones) if p.startswith("ˈ")]
    if len(stressed) != 1:
        return None
    near = word.endswith(NEAR_SPELLINGS)
    phones = [p.lstrip("ˈˌ") for p in phones]
    # The spec writes the weak vowel before another vowel as [i]: audience, ratio, bibliography.
    phones = ["i" if p == "ɪ" and i != stressed[0] and i + 1 < len(phones) and _is_vowel(phones[i + 1]) else p
              for i, p in enumerate(phones)]
    return [p if p != "ɪə" or near or i == stressed[0] else "iə" for i, p in enumerate(phones)], stressed[0]


def arpabet_phones(reading: list[str]) -> Reading | None:
    """A CMUdict reading (``B AH1 T AH0 N``), or ``None`` unless it has one primary stress."""
    stressed = [i for i, p in enumerate(reading) if p.endswith("1")]
    if len(stressed) != 1:
        return None
    phones = []
    for i, symbol in enumerate(reading):
        name = symbol.rstrip("012")
        unstressed = symbol.endswith("0")
        coda_r = (i + 1 < len(reading) and reading[i + 1] == "R"
                  and (i + 2 == len(reading) or not reading[i + 2][-1].isdigit()))
        if unstressed and name in UNSTRESSED:
            phones.append(UNSTRESSED[name])
        elif not unstressed and coda_r and name in BEFORE_CODA_R:
            phones.append(BEFORE_CODA_R[name])
        else:
            phones.append(ARPABET[name])
    return phones, stressed[0]


def to_ipa(reading: Reading, rules: StressRules) -> str:
    """*reading* of *word* as one string with its stress mark.

    The mark stands before the longest onset that the o2i stress *rules* accept.
    """
    phones, stressed = list(reading[0]), reading[1]
    start = stressed
    while start and not _is_vowel(phones[start - 1]):
        start -= 1
    if start:
        run = "".join(phones[start:stressed])
        onset = syllabify_for_mark(f"a{run}a", rules)[-1][:-1]
        at = stressed
        while at > start and len("".join(phones[at:stressed])) < len(onset):
            at -= 1
        # A stressed vowel takes the consonant before it, also a velar nasal.
        start = at if at < stressed or not run else stressed - 1
    return "".join(phones[:start]) + "ˈ" + "".join(phones[start:])

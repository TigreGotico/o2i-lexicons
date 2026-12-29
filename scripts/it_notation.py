"""CLIPS, WikiPron and rules readings of the it-IT code, compared sound by sound.

A reading is a list of :class:`Sound`. A geminate is one sound, so that two
notations of one length compare equal. :func:`features` keeps the sounds that
Italian spelling does not fix: the height of ⟨e o⟩, a glide or a vowel for
⟨i u⟩, and [ts] or [dz] for ⟨z⟩. :func:`transfer` puts those values of a
source reading, and its stress, into the reading of the rules.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Optional

STRESS = "ˈ"
VOWELS = frozenset("aeɛioɔu")

_SOUND = re.compile("tː?[ʃs]ː?|dː?[ʒz]ː?|nʲ|.ː?")
_DROP = str.maketrans({"͡": None, "͜": None, "ˌ": None, ".": None, " ": None, "‿": None,
                       "g": "ɡ"})
#: The sounds that two readings can disagree on, folded to one symbol each.
_BASE = {"e": "E", "ɛ": "E", "o": "O", "ɔ": "O", "i": "I", "j": "I", "u": "U", "w": "U",
         "z": "s", "dz": "ts",
         # The spec writes the place of a nasal; the sources write [n].
         "ŋ": "n", "ɱ": "n", "ʲ": "n"}
_SWAP_VOICE = str.maketrans("tsdz", "dzts")
_FEATURES = frozenset({"E", "O", "I", "U", "ts"})
_GLIDES = {"i": "j", "u": "w"}
_BEFORE_J = frozenset("aeɛoɔu")
_BEFORE_W = frozenset("aeɛoɔ")
_SPLIT_AFFRICATE = re.compile("([td])ˈ([ʃʒsz])")


@dataclass
class Sound:
    text: str
    stressed: bool = False

    @property
    def base(self) -> str:
        plain = self.text.replace("ː", "")
        # A geminate holds two written sounds, such as [t] and [ts].
        for last in ("tʃ", "dʒ", "ts", "dz"):
            if plain.endswith(last):
                plain = last
                break
        else:
            plain = plain[-1]
        return _BASE.get(plain, plain)

    @property
    def value(self) -> str:
        """What the sound is, without its length."""
        if self.base == "ts":
            return "dz" if "z" in self.text else "ts"
        return self.text[-1]


def sounds(ipa: str, falling_glides: bool = True) -> list[Sound]:
    """The sounds of *ipa*. With *falling_glides*, an unstressed ⟨i u⟩ after a
    lower vowel takes a glide, as the spec writes it: CLIPS writes mai as ˈmai."""
    ipa = unicodedata.normalize("NFC", ipa).replace("i̯", "j").replace("u̯", "w").translate(_DROP)
    # CLIPS can put the mark inside a long affricate (skjattˈʃato).
    ipa = _SPLIT_AFFRICATE.sub(r"ˈ\1\2", ipa)
    out: list[Sound] = []
    stressed = False
    for token in _SOUND.findall(ipa):
        if token == STRESS:
            stressed = True
            continue
        sound = Sound(token)
        if out and token not in VOWELS:
            before = out[-1].text.replace("ː", "")
            if before == token.replace("ː", "") or before in ("t", "d") and token[0] == before \
                    and len(token) > 1:
                out[-1].text += token
                continue
        if stressed and token[0] in VOWELS:
            sound.stressed, stressed = True, False
        out.append(sound)
    if falling_glides:
        for before, sound in zip(out, out[1:]):
            if not sound.stressed and (sound.text == "i" and before.text in _BEFORE_J
                                       or sound.text == "u" and before.text in _BEFORE_W):
                sound.text = _GLIDES[sound.text]
    return out


def features(reading: list[Sound]) -> tuple[str, ...]:
    return tuple(s.value for s in reading if s.base in _FEATURES)


def agrees(reading: list[Sound], second: str) -> bool:
    """Whether the second source reads *second* with the values of *reading*.
    It marks no stress, so its vowel letter after a vowel is a glide or a vowel:
    baule agrees with a stressed [u], and mai with a glide."""
    values = features(reading)
    both = [features(sounds(second, falling_glides=g)) for g in (True, False)]
    return len(values) == len(both[0]) and all(
        v in pair for v, pair in zip(values, zip(*both)))


def stress_position(reading: list[Sound]) -> Optional[int]:
    """The number of the stressed vowel among the vowels and glides, or ``None``."""
    nuclei = [s for s in reading if s.base in ("a", "E", "O", "I", "U")]
    return next((n for n, s in enumerate(nuclei) if s.stressed), None)


def transfer(rules: list[Sound], source: list[Sound], confirmed: bool) -> Optional[list[Sound]]:
    """*rules* with what the spelling cannot show taken from *source*.

    The heights of ⟨e o⟩ and the stressed vowel always come from *source*. A
    glide or a vowel, and the value of ⟨z⟩, come from it only when a second
    source has confirmed them. Every other sound, [s] and [z] among them, is the
    sound of the rules. ``None`` when the two readings do not align: they may
    differ only in an ⟨i⟩ at or after the stress that the rules take for
    silent (allergia, leggii).
    """
    matcher = SequenceMatcher(a=[s.base for s in rules], b=[s.base for s in source],
                              autojunk=False)
    out: list[Sound] = []
    before: Optional[Sound] = None
    for tag, a1, a2, b1, b2 in matcher.get_opcodes():
        # The rules take the ⟨i⟩ of allergia or leggii for silent.
        if tag == "insert" and b2 - b1 == 1 and source[b1].base == "I" and (
                source[b1].stressed or b1 and source[b1 - 1].base == "I"
                and source[b1 - 1].stressed):
            out.append(Sound("i", source[b1].stressed))
            before = source[b1]
            continue
        if tag != "equal":
            return None
        for mine, theirs in zip(rules[a1:a2], source[b1:b2]):
            text = mine.text
            if mine.base in ("E", "O"):
                text = theirs.text
            elif mine.base in ("I", "U") and (confirmed or theirs.stressed):
                text = theirs.text
            elif mine.base == "ts" and confirmed and mine.value != theirs.value:
                text = text.translate(_SWAP_VOICE)
            # A vowel where the source has a glide, before the stressed vowel,
            # would add a syllable that no source has.
            if theirs.stressed and out and out[-1].text in _GLIDES \
                    and before is not None and before.text in _GLIDES.values():
                return None
            out.append(Sound(text, theirs.stressed))
            before = theirs
    return out

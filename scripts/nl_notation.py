"""INT and WikiPron Dutch readings in the notation of the o2i nl-NL spec.

The engine does not run a lexicon row through its allophone rules, so a row
holds a surface reading, with the voicing and nasal place that INT writes.
"""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

STRESS = "ˈ"
BREAKS = frozenset({".", STRESS})
_UNITS = ("ɛi", "œy", "ɑu", "aː", "eː", "øː", "oː", "iː", "yː", "uː", "ɛː", "ɔː", "œː", "ɒː",
          "eᵊ", "øᵊ", "oᵊ", "ei", "øy", "ou")
_TOKEN = re.compile("|".join(_UNITS) + "|.")
_VOWEL_HEADS = frozenset("aeiouyøœɑɒɔəɛɪʏ")
_SOURCE_SYMBOLS = str.maketrans({"x": "χ", "ɣ": "χ", "h": "ɦ", "ʉ": "ʏ", "͡": None})

#: A tense mid vowel outside the position before ⟨r⟩, and before it
#: (Gussenhoven 1992, p. 46).
_MID = {"eː": ("ei", "eᵊ"), "øː": ("øy", "øᵊ"), "oː": ("ou", "oᵊ")}
_HIGH = {"iː": "i", "yː": "y"}
_WIKIPRON_DIPHTHONGS = (("ɛ i̯", "ɛi"), ("œ y̯", "œy"), ("ɑ u̯", "ɑu"), ("i̯", "j"), ("u̯", "ʋ"),
                        ("y̯", "y"))


def tokens(ipa: str) -> list[str]:
    return _TOKEN.findall(ipa)


def is_vowel(token: str) -> bool:
    return bool(token) and token[0] in _VOWEL_HEADS


def wikipron_string(reading: str) -> str:
    """A space-separated WikiPron reading as one INT-like string."""
    for old, new in _WIKIPRON_DIPHTHONGS:
        reading = reading.replace(old, new)
    return reading.replace(" ", "")


def _neighbour(seq: list[str], i: int, step: int) -> int | None:
    i += step
    while 0 <= i < len(seq):
        if seq[i] not in BREAKS:
            return i
        i += step
    return None


def _at(seq: list[str], i: int | None) -> str:
    return "" if i is None else seq[i]


#: A letter that writes the glide after [i] or [eː] (diejenige, pyjama), and a second
#: ⟨w⟩ after ⟨ou au⟩, the onset of the next word part (bouwwerk).
_WRITTEN_J = re.compile("(?:e[jy]|yj)[aeiouy]")
_WRITTEN_W = re.compile("[ao]uww")


def _drop_hiatus_glides(seq: list[str], word: str) -> list[str]:
    """INT writes a glide in hiatus (via vijaː); the spec writes one only for a letter."""
    out = list(seq)
    for i, token in enumerate(seq):
        before, after = _at(seq, _neighbour(seq, i, -1)), _at(seq, _neighbour(seq, i, 1))
        if token == "ʋ" and before == "ɑu" and is_vowel(after) and _WRITTEN_W.search(word):
            continue
        if (token == "ʋ" and (before == "ɑu" or before in ("u", "uː") and not is_vowel(after))
                or token == "j" and before in ("ɛi", "œy") and is_vowel(after)):
            out[i] = ""
        elif not is_vowel(after):
            continue
        elif token == "j" and before in ("iː", "i", "eː") and not _WRITTEN_J.search(word):
            out[i] = ""
        elif token == "ʋ" and before in ("yː", "y", "uː", "u", "oː") and "w" not in word:
            out[i] = ""
    return [t for t in out if t]


def _vowels_and_r(seq: list[str], word: str) -> list[str]:
    out = list(seq)
    for i, token in enumerate(seq):
        j = _neighbour(seq, i, 1)
        after = _at(seq, j)
        after_is_coda = j is not None and not is_vowel(_at(seq, _neighbour(seq, j, 1)))
        if token == "r":
            out[i] = "r" if is_vowel(after) else "ɹ"
        elif after == "ʋ" and token in ("iː", "i", "eː", "yː", "y"):
            out[i] = _HIGH.get(token, token)
            if after_is_coda:
                out[j] = "u"
                seq = seq[:j] + ["u"] + seq[j + 1:]
        elif after == "j" and token in ("aː", "oː", "uː", "u") and (token != "oː" or "ooi" in word):
            out[i] = "u" if token == "uː" else token
            if after_is_coda:
                out[j] = "i"
                seq = seq[:j] + ["i"] + seq[j + 1:]
        elif after == "j" and token == "ɔ" and after_is_coda:
            out[j] = "i"
            seq = seq[:j] + ["i"] + seq[j + 1:]
        elif token in _MID:
            out[i] = _MID[token][after == "r"]
        elif token in _HIGH:
            out[i] = token if after == "r" else _HIGH[token]
        elif token == "uː":
            out[i] = "u"
    return out


def _sj(seq: list[str], word: str) -> list[str]:
    """⟨sj⟩ is one [ʃ], also where a syllable break falls between the letters."""
    if "sj" not in word:
        return seq
    out = list(seq)
    for i, token in enumerate(seq):
        j = _neighbour(seq, i, 1)
        if token == "s" and _at(seq, j) == "j":
            out[i], out[j] = "", "ʃ"
    return [t for t in out if t]


#: A spelled voiceless consonant before ⟨b d⟩ and the voiced phone INT gives it.
_VOICED = {"k": "ɡ", "p": "b", "t": "d", "s": "z", "f": "v"}


def _assimilation(seq: list[str], word: str) -> list[str]:
    undo = {}
    if re.search("n[bp]", word) and not re.search("m[bp]", word):
        undo.update({("m", "b"): "n", ("m", "p"): "n"})
    for letter, voiced in _VOICED.items():
        for stop in "bd":
            if letter + stop in word:
                undo[(voiced, stop)] = letter
    for cluster in ("std", "stb"):
        if cluster in word:
            undo.update({("z", "d"): "s", ("z", "b"): "s"})
    if "ft" in word:
        undo[("v", "t")] = "f"
    if re.search("st[bd]", word):
        undo[("z", "t")] = "s"
    if re.search("[dt]s[bd]", word):
        undo.update({("z", "b"): "s", ("z", "d"): "s", ("d", "z"): "t", ("d", "s"): "t"})
    if re.search("n(g|ch)", word):
        undo[("ŋ", "χ")] = "n"
    if "nk" in word:
        undo.update({("ŋ", "k"): "n", ("ŋ", "ɡ"): "n"})
    out = list(seq)
    for i in reversed(range(len(out))):
        out[i] = undo.get((out[i], _at(out, _neighbour(out, i, 1))), out[i])
    return out


def _onset_mark(seq: list[str]) -> list[str]:
    """A consonant before a stressed vowel is its onset (waarom [ʋaːˈrɔm]), also
    where INT keeps the syllable break of the morphemes (ʋaːr.ˈɔm)."""
    out = [t for t in seq if t != "."]
    if STRESS in out:
        i = out.index(STRESS)
        if 0 < i < len(out) - 1 and is_vowel(out[i + 1]) and not is_vowel(out[i - 1]) \
                and out[i - 1] != "ŋ":
            out[i - 1], out[i] = STRESS, out[i - 1]
            if out[i] == "ɹ":
                out[i] = "r"
    return out


def _degeminate(seq: list[str]) -> list[str]:
    out = list(seq)
    for i, token in enumerate(seq):
        if token not in BREAKS and not is_vowel(token) and token == _at(seq, _neighbour(seq, i, 1)):
            out[i] = ""
    return [t for t in out if t]


#: The spelled vowels of Dutch, one match for each syllable nucleus.
_NUCLEI = re.compile("aai|ooi|oei|eeu|ieu|aa|ee|oo|uu|ie|oe|eu|ui|ei|ij|ou|au|ai|oi|"
                     "[aeiouyàáâäèéêëíîïóôöúûü]")


def _restore_n(seq: list[str], word: str) -> list[str] | None:
    """INT drops the ⟨n⟩ of ⟨en⟩; the spec writes it (lopen [ˈloupən]).

    The k-th nucleus of the reading is the k-th spelled vowel. ``None`` when the
    two counts differ and an ⟨n⟩ inside the word may be missing. The restored
    ⟨n⟩ is [ŋ] before [k] and [χ], and [n] elsewhere, as the spec writes ⟨en⟩
    (binnenkort [bɪnəŋˈkɔɹt], tegengif [ˈteiχəŋχɪf], openbaar [oupənˈbaːɹ]).
    INT writes that nasal in havengeld /ˈhaː.vəŋ.ɣɛlt/. An ⟨n⟩ that INT writes
    stands after the [ə] of its reading, so it is not added again.
    """
    spelled = list(_NUCLEI.finditer(word))
    nuclei = [i for i, t in enumerate(seq) if is_vowel(t)]
    lacks = {i for i in nuclei
             if seq[i] == "ə" and _at(seq, _neighbour(seq, i, 1)) not in ("n", "m", "ŋ")}
    before_m = {i for i in nuclei if seq[i] == "ə" and _at(seq, _neighbour(seq, i, 1)) == "m"}
    en = [m.group() == "e" and word.startswith("n", m.end()) for m in spelled]
    if len(spelled) == len(nuclei):
        add = {i for i, has_n, m in zip(nuclei, en, spelled)
               if has_n and (i in lacks or i in before_m and word.startswith("nm", m.end()))}
    else:
        add = {nuclei[-1]} & lacks if word.endswith("en") else set()
        inside = any(has_n and m.end() + 1 < len(word) for m, has_n in zip(spelled, en))
        if inside and lacks - add:
            return None
    out = []
    for i, token in enumerate(seq):
        out.append(token)
        if i in add:
            after = _at(seq, _neighbour(seq, i, 1))
            velar = after == "k" and "nk" in word or after == "χ" and ("ng" in word or "nch" in word)
            out.append("ŋ" if velar else "n")
    return out


def to_spec(reading: str, word: str) -> str:
    """The *reading* of *word* in spec notation, or ``""`` when an ⟨n⟩ cannot be placed.

    *reading* is an INT reading (with ``.`` and ``ˈ``) or a
    :func:`wikipron_string`.
    """
    seq = tokens(unicodedata.normalize("NFC", reading.strip("/")).translate(_SOURCE_SYMBOLS))
    seq = _restore_n(seq, word)
    if seq is None:
        return ""
    seq = _drop_hiatus_glides(seq, word)
    seq = _vowels_and_r(seq, word)
    seq = _sj(seq, word)
    seq = _degeminate(seq)
    return "".join(_onset_mark(seq))


def segments(ipa: str) -> str:
    """*ipa* without what the two sources can write differently for one reading:
    stress, the variant of ⟨r⟩ and the length of a high vowel."""
    ipa = ipa.replace(STRESS, "").replace("ˌ", "").replace("ɹ", "r")
    return re.sub("(?<=[iyu])ː", "", ipa)


def underlying(ipa: str, word: str) -> str:
    """*ipa* without the assimilations that WikiPron leaves out of a compound.

    Only to compare the two sources: a row keeps the assimilated form.
    """
    return "".join(_degeminate(_assimilation(tokens(ipa), word)))


#: Each voiced obstruent as its voiceless partner, each nasal as [n].
_VOICE_AND_PLACE = str.maketrans("bdɡvzʒmŋ", "ptkfsʃnn")
_CONSONANTS = frozenset("pbtdkɡfvszʃʒmnŋ")


def stressless(ipa: str) -> tuple[str, int]:
    """*ipa* without the place of its stress mark: its sounds and the number of
    vowels before the stressed one."""
    before = ipa.partition(STRESS)[0]
    return ipa.replace(STRESS, ""), sum(map(is_vowel, tokens(before)))


def _fold(ipa: str) -> tuple[str, int]:
    sounds, stressed = stressless(ipa)
    return sounds.translate(_VOICE_AND_PLACE), stressed


def against_source(row: str, rules: str, reading: str) -> bool:
    """Whether *row* differs from *rules* only by voicing or nasal place, and
    does so where the INT *reading* does not."""
    if stressless(row) == stressless(rules) or _fold(row) != _fold(rules):
        return False
    ours, theirs, source = ([t for t in tokens(x.translate(_SOURCE_SYMBOLS)) if t in _CONSONANTS]
                            for x in (row, rules, reading))
    matched = SequenceMatcher(None, "".join(source).translate(_VOICE_AND_PLACE),
                              "".join(ours).translate(_VOICE_AND_PLACE), autojunk=False)
    at = {m.b + k: source[m.a + k] for m in matched.get_matching_blocks() for k in range(m.size)}
    return any(a != b and at.get(i) != a for i, (a, b) in enumerate(zip(ours, theirs)))

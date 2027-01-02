"""The pure steps of a lexicon build: select, classify, group, write.

Nothing here loads a gold file or runs the engine. ``build_lexicon.py`` does
that and passes the results in, so each step can be tested on its own.
"""
from __future__ import annotations

import functools
import json
import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Callable, Iterable, Optional

from o2i_lexicons.schema import STRESS_MARKS, outside_inventory

#: A headword the lexicon can hold: letters, with optional internal apostrophes.
#: A space, a hyphen, a digit or an edge apostrophe makes the source entry a
#: phrase, a compound or a clipping that the engine tokenises differently.
WORD_RE = re.compile(r"^[^\W\d_]+(?:['’][^\W\d_]+)*$")

#: The evidence for each reason class that the build assigns. Every other
#: word is ``unclassified``: the data alone claims no linguistic fact.
REASON_BASIS = {
    "acronym": "The source headword is written in capitals only.",
    "proper_noun": "The source headword starts with a capital letter, is not "
                   "written in capitals only, and is not the English pronoun I "
                   "or a contraction of it (I'm, I'll, I'd, I've). Neither "
                   "WikiPron nor Britfone gives a part of speech, so the class "
                   "rests on the capital. Known misses: a capitalised word that "
                   "is not a name, such as a proper adjective or the name of a "
                   "language (English, French), takes this class.",
}

#: The evidence for the reason classes that a code's kind rules assign
#: (``entry_kinds.pt_reason``), and that replace the basis above for that code.
_LOANWORD_BASIS = ("The spelling of the word is outside the native system "
                   "(entry_kinds.LOAN_SPELLING): it has ⟨k⟩, ⟨w⟩ or ⟨y⟩, a doubled ⟨b g p t "
                   "z⟩, ⟨ee⟩ not before ⟨m⟩, ⟨sh⟩, an initial ⟨s⟩ before a consonant, a final "
                   "⟨ng⟩, or a final ⟨b c d f g k p t⟩.")
REASON_BASIS_BY_CODE = {
    "pt-PT": {
        "loanword": _LOANWORD_BASIS,
        "proper_noun": "The Infopédia headword starts with a capital letter and is not "
                       "written in capitals only. The class rests on the capital.",
        "irregular": "The entry is an exception: its citation names the page or section "
                     "of a source that states its class (docs/kinds.md). The spelling "
                     "does not show the reading in that class: the height of a stressed "
                     "mid vowel, the value of ⟨x⟩, ⟨qu gu⟩ with [w], an unstressed "
                     "initial ⟨e⟩ or ⟨o⟩, or an unstressed vowel where AO90 dropped a "
                     "mute ⟨c p⟩.",
    },
    "pt-BR": {
        "loanword": _LOANWORD_BASIS,
        "proper_noun": "Every line of the word in the NILC file carries the DELAF tag "
                       "N+Pr, a proper noun.",
        "irregular": "The entry is an exception: its citation names a source that states "
                     "its class (docs/kinds.md). Cunha & Cintra p. 40 covers the height of "
                     "a stressed mid vowel, and AO90 Base III with Ciberdúvidas 4068 covers "
                     "the value of ⟨x⟩. The spelling does not show the reading in that "
                     "class.",
    },
}


def reason_basis(code: str, reason: str) -> str:
    """The evidence for *reason* in a file of *code*."""
    return REASON_BASIS_BY_CODE.get(code, {}).get(reason) or REASON_BASIS[reason]


#: The English pronoun I and its contractions. Each is written with a capital
#: and is no name.
PRONOUN_I_RE = re.compile(r"I(?:['’][a-z]+)*")


@dataclass(frozen=True)
class Candidate:
    """A source word that the rules get wrong."""
    headword: str          # as the source writes it
    word: str              # the lexicon key: NFC, lowercase
    hyp: str               # the engine output, normalised as the board does
    gold: str              # the chosen gold reading, normalised as the board does
    ipa: str               # the chosen gold reading, as the TSV stores it


@dataclass
class Lead:
    """Words that share a spelling pattern and the same error at that pattern.

    A lead is a question for the literature, never a rule.
    """
    pattern: str           # e.g. "ough"
    position: str          # "initial", "final" or "any"
    engine: str            # what the engine wrote at the pattern
    gold: str              # what the gold has there
    words: list[str] = field(default_factory=list)

    @property
    def key(self) -> tuple[str, str, str, str]:
        return (self.pattern, self.position, self.engine, self.gold)


def lexicon_key(headword: str) -> str:
    return unicodedata.normalize("NFC", headword).lower()


#: The vowel letters of the IPA chart, with the r-coloured vowels.
IPA_VOWELS = frozenset("iyɨʉɯuɪʏʊeøɘɵɤoəɛœɜɞʌɔæɐaɶɑɒᵻᵿɚɝ")

#: The /r/ sounds of a reading, the tap among them, and the marks of an
#: r-coloured vowel.
R_SOUNDS = frozenset("ɹɻrɾ")
R_COLOUR = frozenset("ɚɝ˞ʴ")


def rhotic_segment(reading: str) -> Optional[str]:
    """The first segment of *reading*, a WikiPron reading with one space
    between segments, that a non-rhotic accent does not have, or ``None``.

    Received Pronunciation is non-rhotic. Its vowel inventory has no
    r-coloured vowel (Roach 2004, JIPA 34(2), p. 243), and its /r/ stands
    only before a vowel: the phonemic transcription of p. 244 has north
    [nɔːθ], warm [wɔːm], first [fɜːst], hard [hɑːd], more [mɔː] and stronger
    [strɒŋɡə] before a pause, and [r] before a vowel only (around [əraʊnd],
    stronger of [strɒŋɡr̩ əv]). A syllabic /r/ is one of the syllabic
    sonorants of p. 241, so it follows the same rule. An r-coloured vowel,
    and an /r/ before a consonant or at the end of the word, are rhotic.
    """
    segments = reading.split()
    for i, segment in enumerate(segments):
        if R_COLOUR.intersection(segment):
            return segment
        if segment[0] in R_SOUNDS and (
                i + 1 == len(segments) or segments[i + 1][0] not in IPA_VOWELS):
            return segment
    return None


#: The tie bars. The board scoring drops them as notation, and a spec may
#: write an affricate without one.
TIE_BARS = "\u0361\u035c"


def storage_ipa(gold: str) -> str:
    """The gold reading without the phone-separating spaces of the source."""
    return unicodedata.normalize("NFC", "".join(gold.split()))


def storage_forms(gold: str, notation: str = TIE_BARS) -> list[str]:
    """The storage form of *gold*, then the same form without the marks of
    *notation*: the tie bars, and any mark that the source of a code writes
    as notation only."""
    ipa = storage_ipa(gold)
    plain = "".join(c for c in ipa if c not in notation)
    return [ipa] if plain == ipa else [ipa, plain]


def reason_for(headword: str) -> str:
    """The reason class that the source spelling itself supports."""
    letters = [c for c in headword if c.isalpha()]
    if len(letters) >= 2 and all(c.isupper() for c in letters):
        return "acronym"
    if headword[:1].isupper() and not PRONOUN_I_RE.fullmatch(headword):
        return "proper_noun"
    return "unclassified"


#: The vowels of Received Pronunciation (Roach 2004, JIPA 34(2), p. 243):
#: the short vowels, the long vowels, the diphthongs, and the weak close
#: vowels [i] (happy) and [u] (throughout). DRESS is [e] there; a reading that
#: writes [ɛ] is folded to [e] by ``rp_form`` before this test.
RP_VOWELS = ("eɪ", "aɪ", "ɔɪ", "əʊ", "aʊ", "ɪə", "eə", "ʊə",
             "iː", "ɑː", "ɔː", "uː", "ɜː",
             "ɪ", "e", "æ", "ʌ", "ɒ", "ʊ", "ə", "i", "u")

#: The syllabic mark, and the mark of a non-syllabic vowel.
SYLLABIC = "\u0329"
NON_SYLLABIC = "\u032f"

#: The marks that ``rp_form`` drops: stress, syllable break, tie bars and the
#: non-syllabic mark. A diphthong is one vowel whether or not its second part
#: carries the mark (WikiPron writes [a ɪ̯] and [a ɪ]).
_RP_FORM_DROP = set("ˈˌ. ") | set(TIE_BARS) | {NON_SYLLABIC}

_SYLLABIC_RE = re.compile(f"(.){SYLLABIC}")


def rp_form(reading: str) -> str:
    """*reading* in one RP phonemic notation, to compare two sources.

    The form drops the stress marks, the spaces between phones, the tie bars
    and the non-syllabic mark. It writes DRESS and the start of SQUARE as [e],
    as Roach (2004, p. 243) does, where WikiPron and Britfone write [ɛ]. It
    writes a syllabic consonant as [ə] and the consonant: Roach (p. 241) says
    that /m n ŋ l r/ "may be pronounced as syllabic consonants in place of a
    weak syllable containing a vowel", so [bɒtl̩] and [bɒtəl] are one word.
    It writes the ASCII ⟨g⟩ of Britfone as [ɡ]. It keeps every other symbol,
    so a length mark, a weak [i] and a vowel outside RP still tell readings
    apart.
    """
    text = unicodedata.normalize("NFD", reading)
    text = "".join(c for c in text if c not in _RP_FORM_DROP)
    text = _SYLLABIC_RE.sub(r"ə\1", text)
    text = text.replace("ɛ", "e").replace("g", "ɡ")
    return unicodedata.normalize("NFC", text)


def rp_vowel_outside(reading: str) -> Optional[str]:
    """The first vowel of *reading* that is not an RP vowel (``RP_VOWELS``),
    or ``None``.

    The test reads ``rp_form(reading)``. A short [ɑ] (default [diːfɑlt]), a
    monophthong [ɛː] or [a], a nasal vowel or a vowel with any other mark is
    outside RP.
    """
    text = unicodedata.normalize("NFD", rp_form(reading))
    i = 0
    while i < len(text):
        if text[i] not in IPA_VOWELS:
            i += 1
            continue
        match = next((v for v in RP_VOWELS if text.startswith(v, i)), None)
        end = i + len(match) if match else i + 1
        if match is None or (end < len(text) and unicodedata.combining(text[end])
                             or text.startswith("ː", end)):
            while end < len(text) and (unicodedata.combining(text[end]) or text[end] == "ː"):
                end += 1
            return unicodedata.normalize("NFC", text[i:end])
        i = end
    return None


#: The most letters per phone that a reading may have. Britfone 3.0.1 has no
#: single word above 4: heir [ˈɛə] has four letters and one phone, and the
#: next words (though, owe, eye) have three letters per phone.
MAX_LETTERS_PER_PHONE = 4

#: The phones of length two or more, as ``rp_form`` writes them.
_LONG_PHONES = sorted({*RP_VOWELS, "tʃ", "dʒ"}, key=len, reverse=True)


def phones(reading: str) -> list[str]:
    """The phones of *reading*, in ``rp_form``: a diphthong, a long vowel and
    an affricate count as one phone."""
    text = unicodedata.normalize("NFD", rp_form(reading))
    out: list[str] = []
    i = 0
    while i < len(text):
        unit = next((p for p in _LONG_PHONES if text.startswith(p, i)), text[i])
        if out and len(unit) == 1 and (unicodedata.combining(unit) or unit == "ː"):
            out[-1] += unit
        else:
            out.append(unit)
        i += len(unit)
    return out


def truncated(headword: str, reading: str) -> bool:
    """True when *reading* has too few phones for the letters of *headword*:
    more than ``MAX_LETTERS_PER_PHONE`` letters per phone (aussie [s])."""
    letters = sum(c.isalpha() for c in headword)
    return letters > MAX_LETTERS_PER_PHONE * len(phones(reading))


def britfone_readings(text: str) -> dict[str, list[str]]:
    """word -> the readings of the word in a Britfone main file, in file order.

    A line is ``WORD, p h o n e s`` or ``WORD(2), ...``. A multi-word entry
    (``COSTA_RICA``) is left out. A reading with no primary stress mark is a
    weak form (you [jə], into [ɪntə]) and is left out: a lexicon entry is the
    reading of the word said on its own, and Britfone marks the primary
    stress of every other reading. A word that has only weak forms maps to an
    empty list, so the word still counts as one that Britfone holds. Britfone
    writes STRUT as [ɐ] "instead of traditional /ʌ/" (its README), so the
    reading takes [ʌ], the symbol of Roach (2004, p. 243) and of WikiPron.
    """
    out: dict[str, list[str]] = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        head, _, reading = line.partition(", ")
        word = re.sub(r"\(\d+\)$", "", head.strip())
        if "_" in word:
            continue
        readings = out.setdefault(lexicon_key(word), [])
        if "ˈ" in reading:
            readings.append(reading.strip().replace("ɐ", "ʌ"))
    return out


#: The weak vowels that a reading may write for an unstressed weak vowel of
#: Britfone. Britfone says of its weak vowels that "there's some
#: inconsistency in how weak vowels are transcribed, though in most cases /ɪ/
#: is used", and that it writes happy with [i] where most dictionaries write
#: [ɪ] (README, Issues and remarks). Roach (2004, p. 243) writes the weak
#: close vowels [i] (happy) and [u] (throughout), and [ə] in India [ˈɪndiə],
#: where Britfone writes an unstressed [ɪə]. A full vowel, a stressed vowel
#: and a consonant must match.
WEAK_VOWELS = {"ɪ": ("ɪ", "ə", "i"), "ə": ("ə", "ɪ"), "i": ("i", "ɪ"), "ʊ": ("ʊ", "u"),
               "ɪə": ("ɪə", "iə")}


@functools.lru_cache(maxsize=None)
def britfone_pattern(reference: str) -> re.Pattern:
    """The ``rp_form`` readings that agree with the Britfone *reference*, a
    reading with one space between phones and the stress mark on its vowel.
    An unstressed weak vowel of *reference* takes any of its ``WEAK_VOWELS``."""
    parts = []
    for phone in reference.split():
        core = rp_form(phone)
        if phone[0] not in "ˈˌ" and core in WEAK_VOWELS:
            parts.append("(?:" + "|".join(map(re.escape, WEAK_VOWELS[core])) + ")")
        else:
            parts.append(re.escape(core))
    return re.compile("".join(parts))


def agrees(reading: str, reference: str) -> bool:
    """True when *reading* is the Britfone *reference* in ``rp_form``, up to
    the ``WEAK_VOWELS`` of its unstressed weak vowels."""
    return britfone_pattern(reference).fullmatch(rp_form(reading)) is not None


def agreeing_reading(readings: list[str], references: list[str],
                     usable: Callable[[str], Optional[str]]) -> Optional[str]:
    """The storage form of the first reading of *readings* that ``agrees``
    with a reference reading, or ``None``.

    The references are tried in their own order, so the order of the second
    source decides between two readings that both agree, and the code-point
    order of the first source never does. *usable* returns the storage form
    of a reading, or ``None`` to refuse it.
    """
    for reference in references:
        for reading in readings:
            if agrees(reading, reference) and (ipa := usable(reading)) is not None:
                return ipa
    return None


def error_chunks(gold: str, hyp: str, align: Callable) -> list[tuple[str, str, float, float]]:
    """The runs of disagreement between *gold* and *hyp*.

    Each run is ``(engine_text, gold_text, start, end)``, where start and end
    are fractions of the length of *gold*. *align* is the character alignment
    of the board harness.
    """
    chunks = []
    pos = 0
    run_gold, run_hyp, run_start = "", "", None
    for g, h in align(gold, hyp) + [("\0", "\0")]:
        if g == h:
            if run_start is not None:
                chunks.append((run_hyp, run_gold, run_start / len(gold),
                               max(pos, run_start + 1) / len(gold)))
                run_gold, run_hyp, run_start = "", "", None
        else:
            if run_start is None:
                run_start = pos
            run_gold += g or ""
            run_hyp += h or ""
        if g and g != "\0":
            pos += 1
    return chunks


def spelling_patterns(word: str, sizes: Iterable[int] = (2, 3, 4)):
    """Yield ``(pattern, position, start, end)`` for the letter n-grams of *word*.

    Each n-gram is yielded with position ``any``, and again as ``initial`` or
    ``final`` at the edges. Start and end are fractions of the word length.
    """
    n = len(word)
    for size in sizes:
        for i in range(n - size + 1):
            gram = word[i:i + size]
            if not gram.isalpha():
                continue
            span = (i / n, (i + size) / n)
            yield gram, "any", *span
            if i == 0:
                yield gram, "initial", *span
            if i + size == n:
                yield gram, "final", *span


def find_leads(candidates: list[Candidate], align: Callable, min_size: int,
               tolerance: float = 0.2, overlap: float = 0.8) -> list[Lead]:
    """Group candidates by spelling pattern and by the error at that pattern.

    An error belongs to a pattern when their relative spans overlap, within
    *tolerance*. A group of at least *min_size* words is a lead. Of several
    leads with the same error whose word sets overlap by *overlap* or more
    (intersection over union), only the most specific pattern is kept: the
    longest one, and an edge position before ``any``.
    """
    groups: dict[tuple, set[str]] = defaultdict(set)
    for cand in candidates:
        chunks = error_chunks(cand.gold, cand.hyp, align)
        for pattern, position, p0, p1 in spelling_patterns(cand.word):
            for engine, gold, c0, c1 in chunks:
                if c0 <= p1 + tolerance and p0 - tolerance <= c1:
                    groups[(pattern, position, engine, gold)].add(cand.word)
    big = {k: v for k, v in groups.items() if len(v) >= min_size}
    # Most specific first: the longest pattern, an edge before "any", then
    # the larger group. A lead is dropped when a kept lead with the same
    # error covers nearly the same words.
    order = sorted(big, key=lambda k: (-len(k[0]), k[1] == "any", -len(big[k]), k))
    kept: dict[tuple[str, str], list[set[str]]] = defaultdict(list)
    leads = []
    for key in order:
        words = big[key]
        same_error = kept[(key[2], key[3])]
        if any(len(words & other) >= overlap * len(words | other) for other in same_error):
            continue
        same_error.append(words)
        leads.append(Lead(*key, words=sorted(words)))
    leads.sort(key=lambda lead: (-len(lead.words), lead.key))
    return leads


def held_out_words(leads: list[Lead]) -> set[str]:
    return {w for lead in leads for w in lead.words}


#: The end of the source of a row that waits for a rule of orthography2ipa.
PT_PT_PENDING = "; rule pending in orthography2ipa"
PT_PT_HEIGHT_SOURCE = "stressed mid vowel: Infopédia"
#: Cunha & Cintra p. 198 (7th edition) list these nouns as keeping the close [o] in the plural;
#: Ciberdúvidas 12697 quotes the list from p. 184 of the 1995 edition. The class holds each noun
#: and its plural whose stressed vowel the rules read open.
PT_PT_CLOSE_O_SOURCE = "close stressed o: Cunha & Cintra, Nova Gramática do Português Contemporâneo, p. 198"
PT_PT_CLOSE_O_URL = "https://ciberduvidas.iscte-iul.pt/consultorio/perguntas/polvos/12697"
PT_PT_CLOSE_O_NOUNS = frozenset(
    "acordo adorno bojo bolo cachorro coco colmo consolo dorso encosto engodo estojo ferrolho globo "
    "golfo gosto lobo logro moço molho morro mosto namoro piloto piolho poldro polvo potro reboco repolho "
    "restolho rolo rosto sopro suborno topo".split())
PT_PT_PLURAL = re.compile(r"regular plural of (\S+): Infopédia" + re.escape(PT_PT_PENDING))


def pt_pt_row_class(source: str) -> str:
    """The class of a row of the pt-PT input, from its source."""
    if source == PT_PT_HEIGHT_SOURCE:
        return "stressed mid vowel"
    if PT_PT_PLURAL.fullmatch(source):
        return "regular plural"
    if source == PT_PT_CLOSE_O_SOURCE:
        return "close stressed o"
    for cls in ("value of x", "initial ex"):
        if source == f"{cls}: Infopédia{PT_PT_PENDING}":
            return cls
    raise ValueError(source)


def write_lexicon(out_dir: Path, source: str, entries: dict[str, str],
                  meta: dict) -> tuple[Path, Path]:
    """Write ``<source>.tsv`` (sorted) and ``<source>.meta.json`` into *out_dir*."""
    out_dir.mkdir(parents=True, exist_ok=True)
    tsv = out_dir / f"{source}.tsv"
    tsv.write_text("".join(f"{w}\t{entries[w]}\n" for w in sorted(entries)),
                   encoding="utf-8")
    meta_file = out_dir / f"{source}.meta.json"
    meta_file.write_text(json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                         encoding="utf-8")
    return tsv, meta_file


#: Infopédia symbol -> the pt-PT spec's symbol for the same sound. Infopédia
#: writes the reduced vowel [ə], the tap [r] and the strong rhotic [ʀ]; the
#: spec writes [ɨ] (with [ə] as its allophone), [ɾ] and [ʁ].
INFOPEDIA_NOTATION = {"ə": "ɨ", "r": "ɾ", "ʀ": "ʁ"}

#: A spelling position where European Portuguese has the strong rhotic: a
#: word-initial ⟨r⟩, ⟨rr⟩, and ⟨r⟩ after ⟨n⟩, ⟨l⟩ or ⟨s⟩.
STRONG_R_RE = re.compile(r"(?<![^\W\d_])r|rr|(?<=[nls])r")


#: The nucleus of a nasal diphthong that Infopédia writes oral: it marks the
#: nasality once, on the glide (trem ˈtɾɐj̃, tensão tẽˈsɐw̃).
INFOPEDIA_ORAL_NASAL_NUCLEUS_RE = re.compile("ɐ(?=[jw]\u0303)")


def infopedia_to_spec(reading: str) -> str:
    """An Infopédia reading in the symbols of the pt-PT spec.

    The spec writes the nasal diphthongs [ɐ̃j̃] and [ɐ̃w̃] with a nasal nucleus
    (Mateus & d'Andrade 2000: ch.4 'The nasal diphthongs'), so an [ɐ] before a
    nasal glide takes the nasal mark too.
    """
    reading = "".join(INFOPEDIA_NOTATION.get(c, c) for c in reading)
    return INFOPEDIA_ORAL_NASAL_NUCLEUS_RE.sub("ɐ\u0303", reading)


#: Spellings whose [ɐj] is not the Lisbon diphthong: an unstressed ⟨ai⟩ or
#: ⟨ay⟩, which pt-PT writes [ɐj] too, and ⟨a⟩ before the consonant ⟨j⟩.
PT_PT_AJ_RE = re.compile(r"[aâ][iyj]")

#: The Lisbon [ɐj] as Infopédia writes it: oral, not the nasal [ɐ̃j̃].
LISBON_AJ_RE = re.compile("ɐj(?!\u0303)")


#: The rules' readings of a vowel spelled ⟨e ê ei ey⟩, and of a vowel spelled ⟨a⟩.
RULES_E = frozenset("eɛɨ")
RULES_A = frozenset("aɐ")


def lisbon_to_pt_pt(word: str, reading: str, rules: str, align: Callable) -> str:
    """*reading* with the Lisbon [ɐj] in the pt-PT norm [ej].

    Infopédia writes the Lisbon (Estremenho) [ɐj] of ⟨ei⟩, of ⟨e⟩ before
    ⟨x⟩ and of the English [eɪ] of a loanword. The pt-PT spec writes [ej]: the
    pt-PT-x-lisbon notes list "<ei> -> [ɐj]" as a Lisbon delta "where more
    conservative/Northern EP keeps [ej]", and pt-PT gives leite ˈlejtɨ.

    The rules' reading *rules* tells which vowel each [ɐj] spells. Where the
    rules read [e], [ɛ] or the reduced [ɨ], the vowel is ⟨e ê ei ey⟩. Where the
    rules read only [a] or [ɐ], with no glide, it is the English [eɪ] spelled
    ⟨a⟩ (basebol). Any other [ɐj] stays (rugby, where it spells ⟨u⟩). A word
    spelled with ⟨ai⟩, ⟨ay⟩ or ⟨aj⟩ keeps its reading, because there [ɐj] is
    the unstressed ⟨a⟩ of pt-PT, or a misread ⟨j⟩.
    """
    if PT_PT_AJ_RE.search(lexicon_key(word)) or not LISBON_AJ_RE.search(reading):
        return reading
    kept = [i for i, ch in enumerate(reading) if ch not in STRESS_MARKS]
    bare = "".join(reading[i] for i in kept)
    aligned: dict[int, Optional[str]] = {}
    k = 0
    for g, h in align(bare, "".join(ch for ch in rules if ch not in STRESS_MARKS)):
        if g is not None:
            aligned[k] = h
            k += 1
    out = list(reading)
    for m in LISBON_AJ_RE.finditer(bare):
        # The alignment may pair the rules' vowel with [ɐ] or with [j], and the
        # other half with a gap or a neighbouring consonant.
        rules_part = {aligned.get(m.start()), aligned.get(m.start() + 1)} & (VOWELS | GLIDES)
        if rules_part & RULES_E or (rules_part and rules_part <= RULES_A):
            out[kept[m.start()]] = "e"
    return "".join(out)


def lisbon_aj_left(word: str, reading: str) -> bool:
    """Whether *reading* keeps a Lisbon [ɐj] that ``lisbon_to_pt_pt`` could not
    put in the pt-PT norm."""
    return not PT_PT_AJ_RE.search(lexicon_key(word)) and bool(LISBON_AJ_RE.search(reading))


#: The palatal consonants before which Lisbon centralises a stressed ⟨e⟩.
PALATALS = frozenset("ʎɲʃʒ")


def lisbon_prepalatal_vowel(rules: str, reading: str, align: Callable) -> bool:
    """Whether *reading* has the Lisbon [ɐ] where the rules have the pt-PT
    [e] or [ɛ] before a palatal consonant (espelho [ɨʃˈpɐʎu]).

    The pt-PT-x-lisbon notes give this centralisation as a Lisbon delta: "The
    conservative/central (Coimbra-type = pt-PT base) norm keeps [e]/[ɛ] here".
    The pt-PT vowel is lexical [e] or [ɛ], so the reading cannot be mapped.
    """
    pairs = align(reading, rules)
    for i, (g, h) in enumerate(pairs):
        if g == "ɐ" and h in ("e", "ɛ"):
            after = next((p[0] for p in pairs[i + 1:] if p[0] is not None), None)
            if after in PALATALS:
                return True
    return False


#: The symbols of the NILC Aeiouadô converter (``_conv2ipa`` of aeiouado_g2p), in
#: the order that it applies them, with the glides and [ã] in the spec's symbols.
NILC_SYMBOLS = (
    ("P", "p"), ("B", "b"), ("T", "t"), ("D", "d"), ("K", "k"), ("G", "ɡ"),
    ("7", "t͡ʃ"), ("8", "d͡ʒ"), ("M", "m"), ("Ñ", "ɲ"), ("N", "n"), ("F", "f"),
    ("V", "v"), ("S", "s"), ("Z", "z"), ("X", "ʃ"), ("J", "ʒ"), ("Ĺ", "ʎ"),
    ("L", "l"), ("Ŕ", "ɾ"), ("H", "ʁ"), ("R", "ʁ"), ("Q", "ks"), ("Ŵ", "w̃"),
    ("W", "w"), ("Ỹ", "j̃"), ("Y", "j"), ("Á", "a"), ("6", "ə"), ("É", "ɛ"),
    ("Ê", "e"), ("Ý", "i"), ("Í", "i"), ("I", "i"), ("Ó", "ɔ"), ("Ô", "o"),
    ("Ú", "u"), ("U", "u"), ("Ã", "ɐ̃"), ("Ẽ", "ẽ"), ("Ĩ", "ĩ"), ("Õ", "õ"),
    ("Ũ", "ũ"),
)


def nilc_to_ipa(transcription: str) -> str:
    """A NILC transcription in the symbols of the pt-BR spec, with ``.`` between
    syllables and ``ˈ`` before the stressed one.

    The file's final [ɪ ʊ] are the spec's [i u]. Its [x] and [ɣ] are one
    posterior rhotic, which the spec writes [ʁ], in the onset and in the coda.
    """
    text = unicodedata.normalize("NFC", transcription)
    for symbol, ipa in NILC_SYMBOLS:
        text = text.replace(symbol, ipa)
    return text.replace("-@", "ˈ").replace("@", "ˈ").replace("-", ".")


#: A syllable boundary or the end of the reading, after a coda consonant.
_CODA_END = r"(?=[.ˈ]|$)"

#: A stop or a labial fricative that closes a syllable. The pt-BR spec writes an
#: epenthetic [i] after it, and the NILC file leaves it in the coda.
_STOP_CODA_RE = re.compile(rf"(?<=[aɐeɛioɔu\u0303jw])(t͡ʃ|d͡ʒ|[pbkɡfv]){_CODA_END}")

#: A stressed oral vowel and the nasal vowel that pt-BR writes for it before an
#: onset ⟨m n nh⟩. The open vowels stay oral: homem [ˈɔmẽj̃].
_STRESSED_NASAL = {"a": "ɐ̃", "e": "ẽ", "i": "ĩ", "o": "õ", "u": "ũ"}
_STRESSED_BEFORE_NASAL_RE = re.compile(r"(ˈ[^.ˈaeiou]*)([aeiou])(\.)(?=[mnɲ])")

#: Unstressed vowels of the file and the vowel the spec writes for them. pt-BR
#: writes pretonic [e o] with no harmony raising, and no open vowel outside the
#: stress.
_UNSTRESSED_FOLD = {("i", "e"), ("u", "o"), ("ɛ", "e"), ("ɔ", "o")}

#: Nasal vowels of the file before an onset nasal. pt-BR keeps an unstressed
#: vowel oral there.
_UNSTRESSED_NASAL_FOLD = {("õ", "o"), ("ẽ", "e"), ("ĩ", "i"), ("ũ", "u")}

_NASAL_ONSETS = frozenset("mnɲ")
_READING_VOWELS = frozenset("aɐeɛioɔu")


def _fold_to_rules(reading: str, rules: str, align: Callable) -> str:
    """*reading* with the allophones that the spec does not write in the
    segment that the rules read at that place.

    The file's word-internal coda rhotic is a fricative, and the spec's is the
    tap. An unstressed vowel of ``_UNSTRESSED_FOLD`` takes the rules' vowel, and so does a nasal
    vowel of ``_UNSTRESSED_NASAL_FOLD`` before an onset nasal.
    """
    letters, stressed_at, stressed = [], [], False
    for i, ch in enumerate(reading):
        if ch == "ˈ":
            stressed = True
        elif ch == ".":
            stressed = False
        else:
            letters.append(i)
            stressed_at.append(stressed)
    bare = "".join(reading[i] for i in letters)
    out = list(reading)
    k = 0
    for g, h in align(bare, "".join(c for c in rules if c not in STRESS_MARKS)):
        if g is None:
            continue
        after = bare[k + 1] if k + 1 < len(bare) else ""
        coda = after not in _READING_VOWELS
        coda_tap = g == "ʁ" and coda and h == "ɾ"
        unstressed = not stressed_at[k] and ((g, h) in _UNSTRESSED_FOLD or (
            (g, h) in _UNSTRESSED_NASAL_FOLD and after in _NASAL_ONSETS))
        if coda_tap or unstressed:
            out[letters[k]] = h
        k += 1
    return "".join(out)


def nilc_to_pt_br(word: str, reading: str, rules: str, align: Callable) -> str:
    """A NILC reading (``nilc_to_ipa``) in the norm of the pt-BR spec.

    The file transcribes São Paulo city speech. Each step writes one of its
    choices as the spec does (``docs/languages/pt-BR.md`` of orthography2ipa):

    - A word-initial pretonic ⟨es⟩ before a coda sibilant is [is], and ⟨en em⟩
      is [ĩ], where the file has [es ẽ] (``BR_INITIAL_ES_RAISE``,
      ``BR_INITIAL_EN_RAISE``).
    - A stop that closes a syllable takes the epenthetic [i], where the file
      keeps it in the coda: advogado [ad͡ʒivoˈɡadu].
    - A coda sibilant stays alveolar before [t͡ʃ d͡ʒ], where the file has
      [ʃt͡ʃ ʒd͡ʒ].
    - A stressed vowel before an onset nasal is nasal (``BR_NASAL_STRESSED_*``).
    - The file's [ə] is [ɐ] at the end of a word and [a] elsewhere.
    - A word-final sibilant is [s], where the file has [z] for ⟨z⟩: a citation
      form stands before a pause.
    - A word-final rhotic is [ɾ] where the rules keep it, and goes where the
      rules have no final rhotic.
    - The word-internal coda rhotic and the unstressed vowels follow
      ``_fold_to_rules``.

    The result has no syllable marks.
    """
    spelling = lexicon_key(word)
    if spelling.startswith("es"):
        reading = re.sub(rf"^e(?=[szʃʒ]{_CODA_END})", "i", reading)
    if re.match("e[nm]", spelling):
        reading = re.sub(rf"^ẽ{_CODA_END}", "ĩ", reading)
    reading = re.sub(r"ʃ(?=[.ˈ]?t͡ʃ)", "s", reading)
    reading = re.sub(r"ʒ(?=[.ˈ]?d͡ʒ)", "z", reading)
    reading = _STOP_CODA_RE.sub(r"\1i", reading)
    reading = _STRESSED_BEFORE_NASAL_RE.sub(
        lambda m: m[1] + _STRESSED_NASAL[m[2]] + m[3], reading)
    reading = re.sub(r"ə(?=s?$)", "ɐ", reading).replace("ə", "a")
    reading = re.sub(r"z$", "s", reading)
    if reading.endswith("ʁ"):
        reading = reading[:-1] + ("ɾ" if rules.endswith("ɾ") else "")
    reading = _fold_to_rules(reading, rules, align)
    return unicodedata.normalize("NFC", reading.replace(".", ""))


#: The notation that differs between the Brazilian sources and carries no
#: lexical fact: the unstressed [a ɐ] of a broad transcription, the near-close
#: vowels, and every posterior rhotic.
_BR_FOLD = {"ɐ": "a", "ə": "a", "ɪ": "i", "ʊ": "u", "x": "ʁ", "ɣ": "ʁ", "h": "ʁ",
            "ɦ": "ʁ", "χ": "ʁ", "r": "ʁ", "y": "j"}
_BR_CODA_TAP_RE = re.compile(r"ɾ(?=[^aeiouɛɔ\u0303ˈ.]|$)")


def pt_br_form(ipa: str) -> str:
    """*ipa* for a comparison between Brazilian sources, with the stress kept.

    The sources write the coda rhotic by accent, so a coda tap counts as the
    rhotic. A nasal glide counts as a glide, because the nasal vowel before it
    already shows the nasality.
    """
    text = unicodedata.normalize("NFD", ipa.replace("'", "ˈ"))
    text = "".join(_BR_FOLD.get(c, c) for c in text if c not in TIE_BARS and c != ".")
    text = _BR_CODA_TAP_RE.sub("ʁ", text)
    return unicodedata.normalize("NFC", text.replace("j\u0303", "j").replace("w\u0303", "w"))


#: The vowels whose quality Michaelis shows and the letter they fold to when a
#: comparison asks what else differs.
MID_VOWEL_FOLD = {"ɛ": "e", "ɔ": "o"}


#: One letter per vowel notation of the Brazilian sources, with the height kept.
_VOWEL_NOTATION = {"ɐ": "a", "ə": "a", "ʌ": "a", "ɪ": "i", "ʊ": "u", "ɨ": "i"}


def stressed_vowel(ipa: str) -> Optional[str]:
    """The letter of the stressed vowel of *ipa*, without nasality, or ``None``."""
    marked = False
    for ch in unicodedata.normalize("NFD", ipa):
        if ch == "ˈ":
            marked = True
        elif marked and ch in VOWELS:
            return _VOWEL_NOTATION.get(ch, ch)
    return None


def _sounds(ipa: str) -> tuple[list[str], Optional[int]]:
    """The sounds of *ipa*, and the index of its stressed vowel or ``None``.

    Combining marks drop, a tie bar keeps an affricate as one sound, and vowel
    height folds, because this comparison asks where the stress falls.
    """
    out: list[str] = []
    stressed, marked, tied = None, False, False
    for ch in unicodedata.normalize("NFD", ipa):
        if ch == "ˈ":
            marked = True
        elif ch in TIE_BARS:
            tied = True
        elif not unicodedata.combining(ch) and ch != ".":
            if tied:
                out[-1] += ch
                tied = False
                continue
            letter = _VOWEL_NOTATION.get(ch, ch)
            out.append(MID_VOWEL_FOLD.get(letter, letter))
            if marked and ch in VOWELS:
                stressed, marked = len(out) - 1, False
    return out, stressed


def _pair_cost(a: str, b: str) -> float:
    """A vowel pairs with a vowel or a glide, and a consonant with a consonant.
    A vowel against a consonant costs more than two gaps, so it never pairs."""
    if a == b:
        return 0.0
    vocalic = VOWELS | GLIDES
    return 0.5 if (a in vocalic) == (b in vocalic) else 3.0


def _alignment_cost(a: list[str], b: list[str]) -> float:
    row = [float(j) for j in range(len(b) + 1)]
    for i, x in enumerate(a, 1):
        last, row[0] = row[0], float(i)
        for j, y in enumerate(b, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + _pair_cost(x, y))
    return row[-1]


def same_stress(left: str, right: str) -> bool:
    """Whether two readings put the stress on the same vowel of the word.

    The sources differ in notation after the stress: a glide against a hiatus
    (vácuo [ˈvakwu], [ˈvakuu]), an epenthetic [i] (pacto [ˈpaktu], [ˈpakitu]), a
    missing final rhotic. A count of nuclei reads each of those as a stress
    difference. So the readings are aligned sound by sound, and the stress
    agrees when a cheapest alignment pairs the two stressed vowels.
    """
    a, i = _sounds(left)
    b, j = _sounds(right)
    if i is None or j is None:
        return False
    through = (_alignment_cost(a[:i], b[:j]) + _pair_cost(a[i], b[j])
               + _alignment_cost(a[i + 1:], b[j + 1:]))
    return through <= _alignment_cost(a, b)


def same_stressed_vowel(left: str, right: str) -> bool:
    """Whether two readings stress the same vowel, and with the same height."""
    return same_stress(left, right) and stressed_vowel(left) == stressed_vowel(right)


def _plain(ipa: str) -> str:
    return pt_br_form(ipa).replace("ˈ", "")


def michaelis_can_show(rules: str, entry: str) -> bool:
    """Whether *entry* differs from *rules* only in the stress or the quality of
    a mid vowel, the two features of the Michaelis notation."""
    def bare(ipa: str) -> str:
        return "".join(MID_VOWEL_FOLD.get(c, c) for c in _plain(ipa))
    return bare(rules) == bare(entry)


def michaelis_agrees(rules: str, entry: str, readings: Iterable[str]) -> bool:
    """Whether a Michaelis reading stresses the vowel that *entry* stresses, with
    the same height, for an entry whose correction Michaelis can show."""
    return michaelis_can_show(rules, entry) and any(
        same_stressed_vowel(entry, r) for r in readings)


#: A ⟨qu gu⟩ before ⟨e i⟩, where the spelling cannot show whether [w] follows.
_QU_GU_RE = re.compile(r"[qg][uü][eiéíêî]")

#: An ⟨x⟩ before a vowel letter or at the end of the word. Before a consonant
#: ⟨x⟩ is a coda sibilant, which a rule reads.
_X_BEFORE_VOWEL_RE = re.compile(r"x(?=[aeiouáéíóúâêôãõày]|$)")

#: The ``(rules, entry)`` pairs of ⟨x⟩ values that are lexical. In pt-BR it is
#: [ks] where the rules read [ʃ] (táxi, fixo). In pt-PT any of the four values
#: [ʃ ks z s] can stand for the other (xadrez, táxi, exame, próximo).
PT_BR_X_VALUES = frozenset({("ʃ", "ks")})
PT_PT_X_VALUES = frozenset((a, b) for a in ("ʃ", "ks", "z", "s")
                           for b in ("ʃ", "ks", "z", "s") if a != b)


def _fold_stressed_mid_vowel(ipa: str) -> str:
    """*ipa* with the height of its stressed mid vowel folded, and no stress mark."""
    out, marked = [], False
    for ch in unicodedata.normalize("NFD", ipa):
        if ch == "ˈ":
            marked = True
            continue
        if marked and ch in VOWELS:
            ch, marked = MID_VOWEL_FOLD.get(ch, ch), False
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


@dataclass(frozen=True)
class VowelSlot:
    """An unstressed vowel of the rules' reading whose value the spelling does
    not show. *start* and *end* index the reading without stress marks, in the
    notation of the comparison. *values* holds the other readings of the vowel
    that the slot admits."""
    start: int
    end: int
    name: str
    values: frozenset[str]


#: The vowel letters of a spelling. Every other letter is a consonant letter.
VOWEL_LETTERS = frozenset("aeiouyáéíóúâêôãõàü")

#: The readings of an unstressed word-initial ⟨o⟩ and ⟨e⟩, as the pt-PT rules
#: rank them (orthography2ipa#2204, #2206, #2208).
INITIAL_VOWEL_VALUES = {"o": frozenset("ɔou"), "e": frozenset("ieɛ")}

#: The full and the reduced readings of an unstressed ⟨a e o⟩.
VOWEL_LETTER_VALUES = {"a": frozenset("aɐ"), "e": frozenset("ɛeɨ"), "o": frozenset("oɔu")}

#: The stop letters, and the letters after a stop that make an onset cluster
#: or a digraph with it.
STOP_LETTERS = frozenset("pbtdcgk")
_ONSET_AFTER_STOP = frozenset("lrh")

#: The letters that AO90 removed after a vowel, and the letters before which
#: it removed them (acção ação, adopção adoção, actor ator).
AO90_SILENT_LETTERS = "cp"
_AO90_NEXT_RE = re.compile(r"[tç]|c(?=[ei])")


def _consonant_letter(ch: str) -> bool:
    return ch.isalpha() and ch not in VOWEL_LETTERS


def ao90_dropped_consonant(word: str, end: int, pre_ao90: frozenset[str]) -> bool:
    """Whether AO90 dropped a silent ⟨c p⟩ at *end* of *word*.

    The pre-AO90 spelling with the letter put back must be in *pre_ao90*.
    *word* itself must not be in *pre_ao90*, where it is a word of its own and
    not a new spelling (pato beside pacto, fato beside facto). A headword of
    the source can still spell the letter: Infopédia keeps the pre-AO90
    spelling of a word as a headword of its own (afectar beside afetar), and
    AO90 Base IV 1.º b) names afetivo among the words whose ⟨c⟩ is mute, and
    1.º c) names receção among the words whose ⟨p⟩ is optional.
    """
    if word in pre_ao90 or not _AO90_NEXT_RE.match(word, end):
        return False
    return any(form in pre_ao90
               for form in (word[:end] + letter + word[end:] for letter in AO90_SILENT_LETTERS))


def vowel_slot_name(word: str, start: int, end: int,
                    learned: Callable[[str, int], bool]) -> Optional[str]:
    """The class of the unstressed vowel spelled ``word[start:end]``, or ``None``.

    - An initial ⟨o e⟩, or one after an initial ⟨h⟩, before a consonant letter:
      the rules rank its readings, and the word decides (orelha [o], horror [u],
      erguer [e]).
    - An ⟨a e o⟩ before a coda ⟨l⟩: the rules give the full vowel (Cunha &
      Cintra p. 53), and some words keep [ɐ ɨ u ɔ] (golpear [ɔ], polvorosa [u]).
    - An ⟨a e o⟩ before a stop that closes the syllable (pacto, infetar): no
      source gives the vowel.
    - An ⟨a e o⟩ where AO90 dropped a silent ⟨c p⟩ (*learned*): Cunha & Cintra
      p. 53 keep the vowel of a learned word unreduced (ator [a], direção [ɛ],
      adoção [ɔ]), and no letter shows it now.
    """
    letter = word[start:end]
    after, second = word[end:end + 1], word[end + 1:end + 2]
    if letter in INITIAL_VOWEL_VALUES and word[:start] in ("", "h") and _consonant_letter(after):
        return f"unstressed initial ⟨{letter}⟩"
    if letter not in VOWEL_LETTER_VALUES:
        return None
    if after == "l" and (not second or (_consonant_letter(second) and second != "h")):
        return "unstressed vowel before a coda ⟨l⟩"
    if after in STOP_LETTERS and _consonant_letter(second) and second not in _ONSET_AFTER_STOP:
        return "unstressed vowel before a coda stop"
    if learned(word, end):
        return "unreduced learned vowel"
    return None


def _stressed_index(marked: str) -> Optional[int]:
    """The index of the stressed vowel of *marked* once its stress marks are
    gone, or ``None`` when it marks no stress."""
    text = marked.replace("ˌ", "")
    mark = text.find("ˈ")
    if mark < 0:
        return None
    rest = text[mark + 1:]
    at = next((i for i, ch in enumerate(rest)
               if unicodedata.normalize("NFD", ch)[0] in VOWELS), None)
    return None if at is None else mark + at


def vowel_slots(word: str, rules: str, lattice: list[tuple[int, int, list[str]]],
                form: Callable[[str], str],
                learned: Callable[[str, int], bool]) -> list[VowelSlot]:
    """The unstressed vowel slots of the rules' reading *rules* of *word*.

    *lattice* holds ``(start, end, readings)`` per grapheme of the engine's
    lattice: the span of the grapheme in *word* and its readings in rank
    order, the rules' reading first. A slot admits only the readings of its
    vowel letter that the lattice also ranks there. When the first readings
    do not spell *rules*, the graphemes cannot be placed, and there is no slot.
    """
    marked = form(rules)
    stressed = _stressed_index(marked)
    bare = unicodedata.normalize("NFC", marked.replace("ˈ", "").replace("ˌ", ""))
    # A grapheme can read as a lone combining mark (the nasal tilde of ⟨in⟩),
    # so each span is measured on the composed text up to its grapheme.
    pieces, text, at = [], "", 0
    for start, end, readings in lattice:
        readings = [form(r) for r in readings]
        text += readings[0] if readings else ""
        end_at = len(unicodedata.normalize("NFC", text))
        pieces.append((start, end, readings, (at, end_at)))
        at = end_at
    if stressed is None or unicodedata.normalize("NFC", text) != bare:
        return []
    slots = []
    for start, end, readings, span in pieces:
        top = readings[0] if readings else ""
        if len(top) != 1 or bare[span[0]:span[1]] != top or span[0] == stressed:
            continue
        name = vowel_slot_name(word, start, end, learned)
        if name is None:
            continue
        letter = word[start:end]
        allowed = (INITIAL_VOWEL_VALUES[letter] if name.startswith("unstressed initial")
                   else VOWEL_LETTER_VALUES[letter])
        if top in allowed:
            slots.append(VowelSlot(*span, name, frozenset(readings[1:]) & allowed - {top}))
    return slots


def lexical_class(word: str, rules: str, entry: str,
                  form: Callable[[str], str] = pt_br_form,
                  x_values: frozenset[tuple[str, str]] = PT_BR_X_VALUES,
                  slots: Iterable[VowelSlot] = ()) -> Optional[str]:
    """The classes of lexical fact that alone separate *entry* from *rules*, or
    ``None`` when anything else differs.

    The spelling does not show the height of a stressed mid vowel (o2i#1824),
    the value of an ⟨x⟩ before a vowel (táxi, fixo), or whether ⟨qu gu⟩ before
    ⟨e i⟩ has [w] (frequente). So a word that differs in these only is a
    residual word and not a rule lead. *form* puts a reading in the notation
    of the comparison, with the stress mark kept, and *x_values* holds the
    ``(rules, entry)`` pairs of ⟨x⟩ values that the language reads by word.
    Each changed ⟨x⟩ value needs its own ⟨x⟩ in the spelling.

    *slots* are the unstressed vowels of *rules* whose value is lexical
    (``vowel_slots``). A change of one such vowel to a value its slot admits
    is the class of the slot. A reading with two primary stress marks
    (ˈlũpɛktuˈmiɐ) shows no single stressed vowel, so it has no class.
    """
    def plain(ipa: str) -> str:
        return form(ipa).replace("ˈ", "")

    def bare(ipa: str) -> tuple[str, list[int]]:
        """The compared text, and the index of each of its letters in the
        reading without stress marks."""
        text = _fold_stressed_mid_vowel(form(ipa))
        kept = list(range(len(text)))
        if _QU_GU_RE.search(word):
            kept = [i for i in kept if not (text[i] == "w" and i and text[i - 1] in "kɡ")]
        return "".join(text[i] for i in kept), kept

    def slot_class(i1: int, i2: int, j1: int, j2: int) -> Optional[str]:
        if i2 - i1 != 1 or j2 - j1 != 1:
            return None
        at = where[i1]
        return next((s.name for s in slots if s.start <= at < s.end and b[j1] in s.values), None)

    if form(entry).count("ˈ") > 1 or not same_stress(rules, entry):
        return None
    (a, where), (b, _) = bare(rules), bare(entry)
    slots = list(slots)
    changes, slotted = [], set()
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        name = slot_class(i1, i2, j1, j2) if op == "replace" else None
        if name is None:
            changes.append((a[i1:i2], b[j1:j2]))
        else:
            slotted.add(name)
    if (any(change not in x_values for change in changes)
            or len(changes) > len(_X_BEFORE_VOWEL_RE.findall(word))):
        return None
    classes = []
    if stressed_vowel(rules) != stressed_vowel(entry):
        classes.append("stressed mid vowel")
    classes += sorted({f"⟨x⟩ as [{value}]" for _, value in changes})
    if re.findall("[kɡ]w", plain(entry)) != re.findall("[kɡ]w", plain(rules)):
        classes.append("⟨qu gu⟩ with [w]")
    classes += sorted(slotted)
    return "+".join(classes) or None


def cited_rule_reason(word: str, entry: str, listed: frozenset[str],
                      nasal_closes: bool = True) -> Optional[str]:
    """The cited rule that decides the height of the stressed vowel of *word*,
    or ``None``. *listed* holds the words of the height rules ``PT_LEX_CLOSE_*``
    and ``PT_LEX_OPEN_*``. *nasal_closes* is true for pt-BR, where
    ``BR_NASAL_STRESSED`` closes a stressed vowel before a nasal. pt-PT has no
    such rule (fome [ˈfɔmɨ]).

    A word under such a rule stays a lead: the spec settles it, so a source
    that disagrees is a question for the spec and not an entry.
    """
    if lexicon_key(word) in listed:
        return "a PT_LEX height rule lists the word"
    if re.search("[éêóô]", word):
        return "a written accent gives the height"
    if nasal_closes and re.search("[ɛɔ](?:[mnɲ]|\u0303)", unicodedata.normalize("NFD", entry)):
        return "BR_NASAL_STRESSED closes a vowel before a nasal"
    return None


#: The rhizotonic present forms of the first and second conjugations: the
#: infinitive ending, and the endings of the present indicative and subjunctive
#: whose stress falls on the stem.
RHIZOTONIC_ENDINGS = (
    ("ar", ("as", "am", "es", "em", "o", "a", "e")),    # levo, leve
    ("er", ("as", "am", "es", "em", "o", "a", "e")),    # devo, deves, deva
    ("ir", ("es", "em", "e")),                           # serves, serve, servem
)

#: The endings of the present forms that a verb of ``D_STEM_VERBS`` has on the stem
#: besides those of its conjugation: meço, meça (the d of the stem is spelled ⟨ç⟩).
D_STEM_ENDINGS = ("o", "a", "as", "am")

#: Third-conjugation verbs whose stem vowel is [ɛ] in every rhizotonic present form, the
#: first person singular and the subjunctive too (peço, peça). Cunha & Cintra p. 434,
#: exception a), names medir, pedir, despedir and impedir. P. 452, Observações, conjugates
#: desmedir like medir, and expedir, desimpedir and reexpedir like pedir. The height of
#: the model verb carries over to them.
D_STEM_MODEL_VERBS = frozenset({"medir", "pedir", "despedir", "impedir"})
D_STEM_VERBS = D_STEM_MODEL_VERBS | {"desmedir", "expedir", "desimpedir", "reexpedir"}

#: A stem before the ending and the infinitive stem it is spelled from, per
#: infinitive ending: rogue, toque, comece (rogar, tocar, começar); conheço,
#: proteja (conhecer, proteger). The forms of a verb in -ir keep the stem.
STEM_SPELLINGS = {
    "ar": (("qu", "c"), ("gu", "g"), ("c", "ç")),
    "er": (("ç", "c"), ("j", "g")),
    "ir": (),
}

#: The last vowel letter of a stem, and the consonants after it. A stem can
#: end in its vowel: voo, of voar. The letter before it can be the u of qu or
#: gu, or a vowel in hiatus: etiqueta, arieta, priora.
_STEM_VOWEL_RE = re.compile(r"([aeiouáéíóúâêôãõ])[^aeiouáéíóúâêôãõ]*$")


def rhizotonic_verb_form(word: str, headwords: frozenset[str]) -> Optional[str]:
    """The infinitive of which *word* is a rhizotonic present form, when the
    stressed stem vowel is a single ⟨e⟩ or ⟨o⟩, or ``None``.

    Cunha & Cintra (pp. 429-433) give that vowel for every verb of the first
    and second conjugations. It is open in each rhizotonic form of the models
    levar and lograr (levo [ɛ], logro [ɔ]). In the models dever and mover it is
    close in the first person singular and in the subjunctive (devo, deva) and
    open in the other forms (deves, move). The exceptions are stated by class.
    A noun or an adjective with the same spelling can have the other height
    (rogo, gosto), so a lexicon entry cannot stand for every use of the word.
    *headwords* holds the headwords of the source, the infinitives among them.
    """
    return next(iter(rhizotonic_verb_forms(word, headwords)), None)


def rhizotonic_verb_forms(word: str, headwords: frozenset[str]) -> list[str]:
    """Every infinitive of which *word* is a rhizotonic present form
    (``rhizotonic_verb_form``): coma is a form of comar and of comer."""
    found = []
    for infinitive, endings in RHIZOTONIC_ENDINGS:
        for ending in endings:
            stem = word[:-len(ending)]
            if not word.endswith(ending) or len(stem) < 2:
                continue
            stems = [stem] + [stem[:-len(spelled)] + base
                              for spelled, base in STEM_SPELLINGS[infinitive]
                              if stem.endswith(spelled)]
            for base in stems:
                vowel = _STEM_VOWEL_RE.search(base)
                if (vowel and vowel[1] in ("e", "o") and base + infinitive in headwords
                        and base + infinitive not in found and base + infinitive not in U_FORM_VERBS):
                    found.append(base + infinitive)
    for ending in D_STEM_ENDINGS:
        if word.endswith(ending) and word[:-len(ending)].endswith("ç"):
            infinitive = word[:-len(ending) - 1] + "dir"
            if infinitive in D_STEM_VERBS and infinitive in headwords and infinitive not in found:
                found.append(infinitive)
    for ending in ("es", "em", "e"):
        stem = word[:-len(ending)]
        at = stem.rfind("o")
        if word.endswith(ending) and at >= 0 and not _STEM_VOWEL_RE.search(stem[at + 1:]):
            infinitive = stem[:at] + "u" + stem[at + 1:] + "ir"
            if infinitive in U_STEM_VERBS and infinitive in headwords and infinitive not in found:
                found.append(infinitive)
    return found


#: The stressed stem vowel of a rhizotonic form, the consonants after it, and the
#: ending. ⟨qu⟩ and ⟨gu⟩ before the ending spell a stem in c or g (toque, entregue).
_VERB_ENDING_RE = re.compile(r"([eo])((?:qu|gu|[^aeiouáéíóúâêôãõ])*?)(?:u(?=e))?(?:as|am|es|em|o|a|e)$")


#: Third-conjugation verbs with ⟨u⟩ in the infinitive whose forms in -es, -e and -em have
#: ⟨o⟩ (acodes, foge, sobem) and follow dormir; Cunha & Cintra pp. 435-436, model acudir.
U_STEM_VERBS = frozenset({"acudir", "bulir", "consumir", "cuspir", "desentupir", "entupir",
                          "escapulir", "fugir", "sacudir", "subir", "sumir"})


#: Third-conjugation verbs with ⟨e⟩ in the infinitive whose present forms have [i]
#: (agrido, agride); Cunha & Cintra p. 434.
I_FORM_VERBS = frozenset({"agredir", "denegrir", "prevenir", "progredir", "regredir", "transgredir"})


#: Third-conjugation verbs with ⟨o⟩ in the infinitive whose rhizotonic forms have [u]
#: (pulo, pules; surto, surtes); Cunha & Cintra p. 434. A form with ⟨o⟩ is not theirs.
U_FORM_VERBS = frozenset({"polir", "sortir"})


#: First-conjugation verbs with ⟨e⟩ before a palatal consonant whose forms are open; p. 431.
PALATAL_OPEN_VERBS = frozenset({"invejar", "embrechar", "frechar", "vexar"})


def verb_form_height(word: str, infinitive: str) -> Optional[str]:
    """``close`` or ``open``: the stressed stem vowel of the rhizotonic form *word* of
    *infinitive*, as Cunha & Cintra pp. 430-434 give it, or ``None`` when the pages do not decide.

    In a first-conjugation verb the vowel is open, but close for ⟨e⟩ before a palatal
    (ch, lh, j), close in chegar and its compounds, and close in a verb in -oar (p. 431,
    Observações 1 to 3); invejar, embrechar, frechar and vexar are open. In a
    second-conjugation verb it is close in the forms in -o, -a, -as, -am and open in -e,
    -es, -em. In a third-conjugation verb (servir, dormir; p. 433) the forms in -es, -e and
    -em are open, and in all forms of the four verbs of ``D_STEM_VERBS``. Before a nasal consonant letter the height is not decided in any
    conjugation, and before ⟨x⟩ in the first: for Portugal p. 431 gives tomo and remo as
    close, p. 85 obs. 1 gives both heights, and Infopédia reads toma open. The six verbs of
    ``I_FORM_VERBS`` write the forms with ⟨i⟩.
    """
    match = _VERB_ENDING_RE.search(word)
    if not match:
        return None
    vowel, consonants = match.groups()
    if infinitive in PALATAL_OPEN_VERBS:
        return "open"
    if infinitive.endswith("ar"):
        if infinitive.endswith("oar"):
            return "close"
        if consonants[:1] in ("m", "n"):
            return None
        if vowel == "e" and (consonants in ("ch", "lh") or consonants.startswith("j")):
            return "close"
        if consonants == "x":    # [ʃ] or [ks]: the page names no ⟨x⟩ verb
            return None
        return "close" if infinitive.endswith("chegar") else "open"
    if infinitive.endswith("er") and consonants[:1] not in ("m", "n"):
        return "close" if re.search(r"(o|a|as|am)$", word) else "open"
    if infinitive in D_STEM_VERBS:
        return "open"
    if (infinitive.endswith("ir") and infinitive not in I_FORM_VERBS and consonants[:1] not in ("m", "n")
            and re.search(r"(es|em|e)$", word)):
        return "open"
    return None


HOMOGRAPH_REASONS = ("in the bifonia list", "verb form with another height",
                     "verb form that the pages do not decide",
                     "first person plural of a first-conjugation verb")


def homograph_reason(word: str, ipa: str, bifonia: frozenset[str],
                     infinitives: frozenset[str]) -> Optional[tuple[str, Optional[str]]]:
    """``(reason, infinitive)`` when *word* has a homograph, or ``None``.

    A word has a homograph when it is in the bifonia list, or it is the present
    subjunctive in -emos of a first-conjugation verb, or it is a rhizotonic
    present form of a verb and the row's stressed mid vowel has another height than
    the form of the verb (``verb_form_height``) or the pages do not decide it.
    """
    if word in bifonia:
        return HOMOGRAPH_REASONS[0], None
    if word.endswith("emos") and word[:-4] + "ar" in infinitives:
        return HOMOGRAPH_REASONS[3], word[:-4] + "ar"
    vowel = stressed_vowel(ipa)
    if vowel not in ("e", "ɛ", "o", "ɔ"):
        return None
    for infinitive in rhizotonic_verb_forms(word, infinitives):
        height = verb_form_height(word, infinitive)
        if height is None:
            return HOMOGRAPH_REASONS[2], infinitive
        if height != ("close" if vowel in ("e", "o") else "open"):
            return HOMOGRAPH_REASONS[1], infinitive
    return None


def with_stressed_vowel(rules: str, vowel: str) -> str:
    """*rules* with *vowel* as the letter of its stressed mid vowel."""
    mark = rules.index("ˈ")
    at = next(i for i in range(mark, len(rules)) if rules[i] in VOWELS)
    return rules[:at] + vowel + rules[at + 1:]


def wiktionary_to_ipa(reading: str) -> str:
    """A hand-typed pt.wiktionary reading without its typing variants: the
    apostrophe for the stress mark, the secondary stress, optional sounds in
    brackets, and the letter ⟨g⟩."""
    text = re.sub(r"\([^)]*\)", "", reading).replace("'", "ˈ").replace("ˌ", "")
    return text.replace("g", "ɡ")


def misplaced_stress(ipa: str) -> bool:
    """Whether a stress mark stands between a consonant and the vowel after it.

    A consonant before a vowel is the onset of that vowel's syllable, so the
    mark goes before the consonant: jaˈkuzɐ, not jakˈuzɐ.
    """
    before = None
    for i, ch in enumerate(ipa):
        if ch in "ˈˌ":
            after = ipa[i + 1] if i + 1 < len(ipa) else ""
            if before is not None and before not in VOWELS | GLIDES and after in VOWELS:
                return True
        elif ch == ".":
            before = None
        elif not unicodedata.combining(ch) and ch not in "ːˑ":
            before = ch
    return False


def _units(ipa: str) -> list[str]:
    """*ipa* cut into units: a letter with its combining and length marks, or a mark."""
    units: list[str] = []
    for ch in ipa:
        if units and (unicodedata.combining(ch) or ch in "ːˑ"):
            units[-1] += ch
        else:
            units.append(ch)
    return units


def _is_nucleus(unit: str) -> bool:
    return unicodedata.normalize("NFD", unit)[0] in VOWELS and NON_SYLLABIC not in unit


#: The obstruent + liquid clusters that Cunha & Cintra (7th ed., p. 64) list
#: as inseparable, in the spec's symbols. Mateus & d'Andrade (1998, D.E.L.T.A.
#: 14(1), pp. 14-15, examples (2)) list the same fourteen as the onset clusters
#: of European Portuguese.
ONSET_CLUSTERS = frozenset({"bl", "bɾ", "kl", "kɾ", "dɾ", "fl", "fɾ", "ɡl", "ɡɾ",
                            "pl", "pɾ", "tl", "tɾ", "vɾ"})

#: The affricates of loanwords, which the spec writes with or without the tie
#: bar. An affricate is one consonant (ketchup kɛˈtʃɐp, hadji aˈdʒi, ɐpˈt͡ʃu).
AFFRICATES = frozenset({"tʃ", "dʒ", "ts", "dz"})


def _plain_unit(unit: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFC", unit) if ch not in TIE_BARS)


def _consonants(units: list[str]) -> list[list[str]]:
    """*units* grouped into consonants: an affricate is one group."""
    groups: list[list[str]] = []
    for unit in units:
        if groups and len(groups[-1]) == 1 and _plain_unit(groups[-1][0] + unit) in AFFRICATES:
            groups[-1].append(unit)
        else:
            groups.append([unit])
    return groups


def _is_glide(unit: str) -> bool:
    return _plain_unit(unit)[:1] in GLIDES


def _onset_size(run: list[str]) -> int:
    """How many units at the end of *run* are the onset of the syllable after it.

    *run* is the sequence between two vowels, with a consonant in it. A glide
    after a consonant goes with the vowel after it, so the onset ends before
    it: anguífero ɐ̃ˈɡwifɨɾu, axioma ɐkˈsjomɐ. The onset is then the longest
    legal sequence of consonants at the end: one consonant, or a cluster of
    ``ONSET_CLUSTERS``. A glide after a vowel closes the syllable before
    (auxina awkˈsinɐ).
    """
    glide = int(len(run) > 1 and _is_glide(run[-1]) and not _is_glide(run[-2]))
    groups = _consonants(run[:len(run) - glide])
    if _is_glide(groups[-1][0]):
        return glide
    size = len(groups[-1])
    if len(groups) > 1 and _plain_unit("".join(groups[-2] + groups[-1])) in ONSET_CLUSTERS:
        size += len(groups[-2])
    return size + glide


def onset_stress(entry: str, seam: Optional[int] = None) -> Optional[str]:
    """*entry* with its primary stress mark before the onset of the stressed
    syllable, or ``None``.

    The onset is the longest sequence before the stressed vowel that a
    Portuguese syllable can open with (``_onset_size``). Cunha & Cintra (7th
    ed., p. 64) list the obstruent + liquid clusters as inseparable, and say
    that gn, pn, ps, pt, tm inside a word can stand in one syllable or in two.
    Mateus & d'Andrade (1998, D.E.L.T.A. 14(1)) decide this for European
    Portuguese. The clusters of their example (1), [ɡn pt ks tm] among them, "do
    not belong to the same syllable" (p. 15). They "hypothesise ... the existence
    of an empty nucleus between the consonants ... and we propose that this
    nucleus is not filled at the phonetic level in EP" (pp. 17-18). So a
    consonant before the onset opens a syllable of its own with an empty
    nucleus, and the mark goes after it: agnelo ɐɡˈnelu, afixar ɐfikˈsaɾ, but
    atleta ɐˈtlɛtɐ.

    Between two vowels with no consonant, the mark stays where *entry* has it.
    A glide there closes a diphthong and "can associate with the onset of the
    following syllable ... and it becomes then ambisyllabic" (Mateus &
    d'Andrade 1998, p. 29), so both places are right: gaiolo ɡajˈolu, kilowatt
    kilɔˈwɔt. A hiatus has no onset to place: saúde sɐˈudɨ.

    At the start of a word the whole sequence before the first vowel is the
    onset: Cunha & Cintra (p. 64) say that an initial gn, pn, ps is
    inseparable (gno-mo, psi-có-lo-go), so gnomo stays ˈɡnomu.

    *seam* is the index of the vowel, counted from 0, that a live prefix seam
    stands before (sub.lo.car, ``build_lexicon.prefix_seam``). A morpheme
    boundary outranks the onset rule, so when the stressed vowel is that vowel
    the entry keeps its mark and the result is ``None``.

    The result differs from *entry* only in the place of the mark, and keeps
    its stressed vowel. ``None`` also means that *entry* has no single primary
    mark or no vowel after it.
    """
    units = _units(entry)
    if units.count("ˈ") != 1:
        return None
    mark = units.index("ˈ")
    sounds = units[:mark] + units[mark + 1:]
    end = next((i for i in range(mark, len(sounds)) if _is_nucleus(sounds[i])), None)
    if end is None:
        return None
    nuclei = [i for i in range(end) if _is_nucleus(sounds[i])]
    if seam is not None and seam == len(nuclei):
        return None
    if not nuclei:
        at = 0
    else:
        run = sounds[nuclei[-1] + 1:end]
        if all(_is_glide(unit) for unit in run):
            return entry
        at = end - _onset_size(run)
    return "".join(sounds[:at] + ["ˈ"] + sounds[at:])


def strong_r_is_ambiguous(word: str, reading: str) -> bool:
    """Whether *reading* writes [r] where the spelling of *word* has the strong
    rhotic, so that its [r] cannot be read as the tap."""
    return len(STRONG_R_RE.findall(word.lower())) > reading.count("ʀ")


def full_form_first(readings: list[str]) -> list[str]:
    """*readings* with the full form of each optional [ə] first.

    Infopédia writes an optional vowel as ``(ə)``, and the dataset gives the
    short form and the full form as two readings, the short one first. The
    spec writes the vowel, so the full form leads its pair. Other readings
    keep their source order.
    """
    groups: dict[str, list[str]] = {}
    for reading in readings:
        groups.setdefault(reading.replace("ə", ""), []).append(reading)
    return [r for group in groups.values()
            for r in sorted(group, key=lambda r: -r.count("ə"))]


#: The vowel letters of the readings, each a syllable nucleus unless a
#: non-syllabic mark follows it.
VOWELS = frozenset("aɐeɛəɨioɔuʊɪæyʏøœɑɒʌɜɘɯɚɝ")
GLIDES = frozenset("jwɥ")


#: The vowels that European Portuguese deletes ([ɨ], [u]) or turns into a
#: glide ([i], [u]) in unstressed syllables.
REDUCIBLE = frozenset("ɨəiu")
#: Consonants that one Portuguese spelling stands for in different positions
#: share a class: ⟨s x z⟩ read [s z ʃ ʒ] by position, ⟨r⟩ reads the tap or
#: the strong rhotic and its allophones, ⟨l⟩ is [l] or [ɫ], and a stop has a
#: spirant allophone. A consonant outside the map is its own class.
CONSONANT_CLASS = {
    **dict.fromkeys("szʃʒ", "S"), **dict.fromkeys("ɾrʁʀhɦχ", "R"),
    **dict.fromkeys("lɫʎ", "L"), **dict.fromkeys("mnɲŋ", "N"),
    **dict.fromkeys("pbβ", "P"), **dict.fromkeys("tdð", "T"),
    **dict.fromkeys("kɡgɣx", "K"), **dict.fromkeys("fvɸ", "F"),
}
_SKIP = set("ˈˌːˑ.·‿") | set(TIE_BARS)


def segments(ipa: str) -> list[tuple[str, str]]:
    """``(kind, letter)`` per segment of *ipa*: kind ``V`` for a nucleus,
    ``G`` for a glide, ``C`` for a consonant. Stress, length and the other
    combining marks are not segments."""
    out: list[tuple[str, str]] = []
    for ch in unicodedata.normalize("NFD", ipa):
        if ch in _SKIP:
            continue
        if unicodedata.combining(ch):
            if ch == NON_SYLLABIC and out and out[-1][0] == "V":
                out[-1] = ("G", out[-1][1])
            continue
        kind = "V" if ch in VOWELS else "G" if ch in GLIDES else "C"
        out.append((kind, ch))
    return out


def skeleton(segs: list[tuple[str, str]]) -> list[str]:
    """The consonant classes of *segs*, in order."""
    return [CONSONANT_CLASS.get(c, c) for kind, c in segs if kind == "C"]


def edit_distance(a: list[str], b: list[str]) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def onset_class(segs: list[tuple[str, str]]) -> Optional[str]:
    """The class of the first consonant before the first nucleus, if any."""
    for kind, c in segs:
        if kind == "V":
            return None
        if kind == "C":
            return CONSONANT_CLASS.get(c, c)
    return None


def other_reading_reason(rules: str, reading: str) -> Optional[str]:
    """Why *reading* is not a correction of the rules' reading *rules* of the
    same headword, or ``None`` when it can be one.

    A correction changes how the rules read a few graphemes. It keeps the
    word's consonants, its syllables and its end:

    1. The first syllable starts with a consonant of the same class, or both
       start with a vowel. The consonant classes differ by at most one edit
       plus one per four consonants: a misread grapheme costs one edit (a
       substitution, the extra [k] of ⟨x⟩ = [ks], a silent letter), and a
       long word may hold a second one.
    2. The number of nuclei is equal, or differs by one where the longer
       reading has a vowel that deletes or turns into a glide, or where the
       shorter one has more glides.
    3. The reading ends on the same consonant class as the rules' reading,
       and keeps a final coda when the rules' reading has one.
    """
    r_segs, g_segs = segments(rules), segments(reading)
    if onset_class(r_segs) != onset_class(g_segs):
        return "first-syllable onset"
    r_skel, g_skel = skeleton(r_segs), skeleton(g_segs)
    if edit_distance(r_skel, g_skel) > 1 + max(len(r_skel), len(g_skel)) // 4:
        return "consonant skeleton"
    (long_nuclei, long_glides), (short_nuclei, short_glides) = sorted(
        (([c for k, c in s if k == "V"], sum(k == "G" for k, _ in s))
         for s in (r_segs, g_segs)),
        key=lambda pair: -len(pair[0]))
    diff = len(long_nuclei) - len(short_nuclei)
    if diff > 1 or (diff == 1 and short_glides <= long_glides
                    and not REDUCIBLE & set(long_nuclei)):
        return "syllable count"
    if r_skel[-1:] != g_skel[-1:] or (
            r_segs and r_segs[-1][0] == "C" and (not g_segs or g_segs[-1][0] != "C")):
        return "truncated end"
    return None


#: The Universal Dependencies closed-class tags that portuguese_unified writes,
#: and its tag for a contraction (do = de + o).
CLOSED_CLASS_POS = frozenset({"ADP", "CONJ", "CCONJ", "SCONJ", "DET", "PRON", "CONTR"})

#: The demonstrative pronouns of Portuguese and their contractions with ⟨de em
#: a⟩, and mesmo, which Cunha & Cintra name as a demonstrative too (p. 343).
#: No row of portuguese_unified tags some of them.
_DEMONSTRATIVES = ("este", "estes", "esta", "estas", "isto", "esse", "esses", "essa",
                   "essas", "isso", "aquele", "aqueles", "aquela", "aquelas", "aquilo")
PT_DEMONSTRATIVES = frozenset(
    [prefix + word for word in _DEMONSTRATIVES for prefix in ("", "d", "n")]
    + ["à" + word[1:] for word in _DEMONSTRATIVES if word.startswith("a")]
    + ["mesmo", "mesma", "mesmos", "mesmas"])

#: An interjection spelled as a vowel letter and a silent ⟨h⟩ (ah, eh, oh): the
#: source reads it as the name of the letter.
LETTER_INTERJECTION_RE = re.compile(r"[aeiou]h")


def closed_class_reason(headword: str, closed_words: frozenset[str]) -> Optional[str]:
    """Why *headword* must not take a citation reading, or ``None``.

    A dictionary reads a one-letter headword as the letter name, and a
    function word in its stressed citation form. In a sentence the same
    spelling is an article, a preposition or a clitic with a reduced vowel,
    so the dictionary reading would override the rules in every sentence.
    """
    word = lexicon_key(headword)
    if len(word) == 1:
        return "one letter"
    if LETTER_INTERJECTION_RE.fullmatch(word):
        return "interjection spelled as a letter"
    if word in closed_words:
        return "closed class"
    return None


#: The open orthography2ipa issues on a pt-PT rule, as a fix of the rules'
#: output: issue -> (the spelling the defect needs, the substitutions in order).
OPEN_RULE_BUGS = {
    "pt-PT": {
        # ⟨ã⟩ reads [ã]; the nasal vowel is central [ɐ̃].
        2046: (re.compile("ã"), ((re.compile("ã"), "ɐ̃"),)),
        # A word-internal coda sibilant voices before a voiced consonant, and
        # deletes before /ʒ/ (Cruz-Ferreira 1999: 128).
        2041: (re.compile(r"[sxz](?=[bdgvjmnlr])"),
               ((re.compile(r"ʃ(?=[ˈˌ]?ʒ)"), ""),
                (re.compile(r"ʃ(?=[ˈˌ]?[bdɡgvzmnɲlɫʎɾʁ])"), "ʒ"))),
    },
}


def open_rule_bugs(code: str, headword: str, rules: str, reading: str,
                   same: Callable[[str, str], bool]) -> list[int]:
    """The open issues whose fix makes the rules read *reading*, or ``[]``.

    A residual entry for such a word only hides the open defect: once the
    issue is fixed, the rules are right and the build drops the word.
    """
    spelling = lexicon_key(headword)
    fixed, issues = rules, []
    for issue, (needs, substitutions) in OPEN_RULE_BUGS.get(code, {}).items():
        if not needs.search(spelling):
            continue
        out = fixed
        for pattern, replacement in substitutions:
            out = pattern.sub(replacement, out)
        if out != fixed:
            issues.append(issue)
            fixed = out
    return issues if issues and same(fixed, reading) else []


def stress_on_nucleus(ipa: str) -> str:
    """*ipa* with each primary stress mark just before the vowel it stresses,
    and no secondary stress.

    Sources write the mark in different places for the same stress:
    Infopédia before the syllable (ˈkazɐ), the Portal before the vowel
    (kˈazɐ).
    """
    out, pending = [], False
    for ch in ipa.replace("'", "ˈ"):
        if ch == "ˈ":
            pending = True
        elif ch != "ˌ":
            if pending and ch in VOWELS:
                out.append("ˈ")
                pending = False
            out.append(ch)
    return "".join(out)


def readings_agree(a: str, b: str, form: Callable[[str], str]) -> bool:
    """Whether two readings are the same after *form*. The stress is compared
    only when both readings mark it: WikiPron, for one, writes no stress."""
    fa, fb = stress_on_nucleus(form(a)), stress_on_nucleus(form(b))
    if "ˈ" not in fa or "ˈ" not in fb:
        fa, fb = fa.replace("ˈ", ""), fb.replace("ˈ", "")
    return fa == fb


def corroborating_sources(word: str, reading: str, references: dict[str, dict[str, list[str]]],
                          form: Callable[[str], str]) -> list[str]:
    """The reference sources that give *word* the reading *reading*.

    *references* maps a source name to its readings per lexicon key.
    """
    return [name for name, readings in references.items()
            if any(readings_agree(reading, r, form) for r in readings.get(word, ()))]


#: The sources whose agreement keeps an entry. The Portal Lisbon readings are
#: generator output, a comparison and not a gold. A row that portuguese_unified
#: merged from Infopédia and pt.wiktionary (``merged``) repeats the Infopédia
#: reading, so it is not independent. Their agreement is recorded, but it keeps
#: no entry on its own.
CORROBORATING_SOURCES = frozenset({"wikipron", "wiktionary"})

#: The sources whose agreement keeps a pt-BR entry. WikiPron pt-BR is template
#: output too, so it counts only as it does for pt-PT. The Aeiouadô lexicon is
#: machine-generated and never counts.
PT_BR_CORROBORATING_SOURCES = CORROBORATING_SOURCES | {"michaelis"}


def single_readings(readings: dict[str, list[str]]) -> dict[str, list[str]]:
    """The words of *readings* that have exactly one distinct reading.

    WikiPron pt comes from the en.wiktionary ``{{pt-IPA}}`` template, which
    lists several variants for many words (cupé: [kupe] and [kupɛ]). A match
    against one of several variants is no evidence for the reading.
    """
    return {word: rs for word, rs in readings.items() if len(set(rs)) == 1}


#: Headwords with two readings by sense, per language: headword -> the senses.
#: A lexicon entry cannot choose by context, so the rules keep the word.
_ENGLISH_HOMOGRAPHS = {
    "a": "the article [ə] and the name of the letter [eɪ] (en.wiktionary: a)",
    "an": "the weak form [ən] and the strong form [æn] of the article (en.wiktionary: an)",
    "read": "the present [ɹiːd] and the past [ɹɛd] (en.wiktionary: read)",
    "lead": "the verb [liːd] and the metal [lɛd] (en.wiktionary: lead)",
    "live": "the verb [lɪv] and the adjective [laɪv] (en.wiktionary: live)",
    "wind": "moving air [wɪnd] and the verb to turn [waɪnd] (en.wiktionary: wind)",
    "tear": "the drop from the eye [tɪə] and the verb to rip [tɛə] (en.wiktionary: tear)",
    "bow": "the weapon and the knot [bəʊ] and the verb to bend [baʊ] (en.wiktionary: bow)",
    "row": "the line [ɹəʊ] and the quarrel [ɹaʊ] (en.wiktionary: row)",
    "close": "the adjective [kləʊs] and the verb [kləʊz] (en.wiktionary: close)",
    "use": "the noun [juːs] and the verb [juːz] (en.wiktionary: use)",
    "record": "the noun, stressed on the first syllable, and the verb, stressed on the second (en.wiktionary: record)",
    "present": "the noun and adjective, stressed on the first syllable, and the verb, stressed on the second (en.wiktionary: present)",
    "house": "the noun [haʊs] and the verb [haʊz] (en.wiktionary: house)",
    "mouth": "the noun [maʊθ] and the verb [maʊð] (en.wiktionary: mouth)",
    "entrance": "the way in [ˈɛntɹəns] and the verb to delight [ɪnˈtɹɑːns] (en.wiktionary: entrance)",
    "sewer": "the drain [ˈsuːə] and one who sews [ˈsəʊə] (en.wiktionary: sewer)",
}

HOMOGRAPHS = {
    "en-US": _ENGLISH_HOMOGRAPHS,
    "fr-FR": {
        "logos": "the noun of philosophy [lɔɡɔs] (TLFi, s.v. logos) and the plural of logo [loɡo] "
                 "(French Wiktionary, entry logos, revision 39837594)",
        "pub": "the bar [pœb] and the short form of publicité [pyb] (TLFi has an entry for each; WikiPron has both)",
        "pubs": "the plural of pub",
    },
    "pt-PT": {
        "pola": "the archaic contraction of por + a [pulɐ] and the noun [ˈpɔlɐ] "
                "(pt.wiktionary: Contração (ô), Substantivo 2 (ó))",
        "fragueiro": "Priberam has two entries: «fragueiro 1» (fraga + -eiro) with no mark on the u, "
                     "and «fragueiro 2 |güei|» (frágua + -eiro) (priberam_dlpo_fragueiro.html)",
    },
    "en-GB": {
        **_ENGLISH_HOMOGRAPHS,
        "axes": "the plural of axe [ˈæksɪz] and of axis [ˈæksiːz] "
                "(en.wiktionary: Etymology 1, Etymology 3)",
        "bases": "the plural of base [ˈbeɪsɪz] and of basis [ˈbeɪsiːz] "
                 "(en.wiktionary: Etymology 1, Etymology 2)",
        "closer": "the comparative of close [ˈkləʊsə] and one that closes [ˈkləʊzə] "
                  "(en.wiktionary: Etymology 1, Etymology 2)",
        "corps": "the singular [kɔː] and the plural [kɔːz] (en.wiktionary: RP)",
        "drawer": "the box [dɹɔː] and one who draws [ˈdɹɔːə] (en.wiktionary: box, person)",
        "duplicate": "the noun and adjective [ˈdjuːplɪkət] and the verb [ˈdjuːplɪkeɪt] "
                     "(en.wiktionary: RP)",
    },
}

#: Source readings that a hand check found wrong, or that a second dictionary
#: does not support while the rules read the word as that dictionary implies,
#: per language: headword -> the defect. Each is a candidate for the orthography2ipa corrections overlay.
KNOWN_SOURCE_DEFECTS = {
    "pt-PT": {
        "armazém": "intervocalic ⟨z⟩ is [z], not [ʒ]",
        "cupé": "the acute marks [ɛ], not [e]",
        "deve": "the final [ɨ] is dropped",
        "bajulação": "⟨j⟩ is [ʒ], not the glide [j]",
        "bombardeiro": "⟨om⟩ before a consonant is the nasal [õ]",
        "enquete": "Priberam prints «enquete ( en·que·te )» and «Origem: francês enquête» with no mark of "
                   "a pronounced u (priberam_dlpo_enquete.html); the rules read [ẽˈkɛtɨ], not [ẽˈkwɛtɨ]",
    },
}


def first_usable(golds: list[str], usable: Callable[[str], Optional[str]]) -> Optional[str]:
    """The first gold reading, in source order, that *usable* accepts.

    *usable* returns the storage form of a reading, or ``None`` to refuse it.
    """
    for gold in golds:
        ipa = usable(gold)
        if ipa is not None:
            return ipa
    return None

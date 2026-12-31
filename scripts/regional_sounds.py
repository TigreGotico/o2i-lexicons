"""Give a national lexicon entry the sounds of a regional variety.

Three readings of a word are known: the entry of the national lexicon, the
reading of the national rules and the reading of the regional rules. The two
rule readings show what the variety does to the word. ``RegionalSounds`` makes
the same change in the entry, which can have another vowel or another stress
than the rules give.

A sound of the entry that agrees with the national rules, neighbours included,
becomes what the regional rules have in its place. Where the entry differs from
the rules, the change comes from the other words: what the variety makes of the
sound between the same neighbours, in at least 90 % of four or more places.
Neighbours alone never add or drop a sound.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import NamedTuple, Optional

SOUND = re.compile("ɛi|œy|ɑu|øy|ei|ou|eᵊ|oᵊ|øᵊ|aːi|aːu|ɑy|t͡ʃ|d͡ʒ|tʃ|dʒ|[ˈˌ ]|[^ˈˌ ][\u0300-\u036fːʲʰʷᵊ]*")
VOWEL = re.compile("[ẽõĩũãỹaeiouyøæɐɑɒɔəɛɜɪʊʌɨʏœɵ]")
GLIDE_VOWEL = {"j": "i", "w": "u", "j̃": "ĩ", "w̃": "ũ"}
VOWEL_GLIDE = {vowel: glide for glide, vowel in GLIDE_VOWEL.items()}
MID_VOWELS = ({"e", "ɛ"}, {"o", "ɔ"})
GAP = 1.4
EDGE = "#"


class Sound(NamedTuple):
    ipa: str
    stressed: bool
    marks: str  #: the stress marks and spaces in front of it


def is_vowel(ipa: str) -> bool:
    return bool(VOWEL.match(ipa))


def kind(ipa: str):
    return ipa if ipa == EDGE else is_vowel(ipa)


def sounds(reading: str) -> list[Sound]:
    """The sounds of *reading*; the first vowel after a primary stress mark is the stressed one."""
    found, marks, stress = [], "", False
    for part in SOUND.findall(reading):
        if part in "ˈˌ ":
            marks += part
            stress = stress or part == "ˈ"
            continue
        found.append(Sound(part, stress and is_vowel(part), marks))
        marks, stress = "", stress and not is_vowel(part)
    return found


def cost(a: str, b: str) -> float:
    if a == b:
        return 0
    return 1 if is_vowel(a) == is_vowel(b) or GLIDE_VOWEL.get(a) == b or GLIDE_VOWEL.get(b) == a else 5


def align(a: list[Sound], b: list[Sound]) -> list[tuple[Optional[int], Optional[int]]]:
    """The pairs of positions of the cheapest alignment; ``None`` marks a sound that the other side lacks."""
    table = [[0.0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            steps = []
            if i and j:
                steps.append(table[i - 1][j - 1] + cost(a[i - 1].ipa, b[j - 1].ipa))
            if i:
                steps.append(table[i - 1][j] + GAP)
            if j:
                steps.append(table[i][j - 1] + GAP)
            table[i][j] = min(steps, default=0)
    pairs, i, j = [], len(a), len(b)
    while i or j:
        if i and j and table[i][j] == table[i - 1][j - 1] + cost(a[i - 1].ipa, b[j - 1].ipa):
            i, j = i - 1, j - 1
            pairs.append((i, j))
        elif i and table[i][j] == table[i - 1][j] + GAP:
            i -= 1
            pairs.append((i, None))
        else:
            j -= 1
            pairs.append((None, j))
    return pairs[::-1]


def replacements(a: list[Sound], b: list[Sound]) -> list[str]:
    """What *b* has in place of each sound of *a*. An added sound goes with the sound before it."""
    found, first, last = [""] * len(a), "", None
    for i, j in align(a, b):
        if i is not None:
            found[i], first, last = first + (b[j].ipa if j is not None else ""), "", i
        elif last is None:
            first += b[j].ipa
        else:
            found[last] += b[j].ipa
    return found


def neighbour(word: list[Sound], i: int) -> str:
    return word[i].ipa if 0 <= i < len(word) else EDGE


def contexts(word: list[Sound], i: int) -> tuple:
    """The places that sound *i* is an example of, the narrowest first."""
    this, before, after = word[i][:2], neighbour(word, i - 1), neighbour(word, i + 1)
    return ((this, neighbour(word, i - 2), before, after, neighbour(word, i + 2)), (this, before, after),
            (this, ">", after), (this, "<", before), (this,))


def added(sound: str, replacement: str) -> tuple[str, str]:
    """The sounds that *replacement* has before and after *sound* itself."""
    parts = SOUND.findall(replacement)
    if sound not in parts:
        return "", ""
    at = parts.index(sound)
    return "".join(parts[:at]), "".join(parts[at + 1:])


class RegionalSounds:
    """*nation* and *region* hold the rule reading of each word, without the lexicon. With *keep_mid* each
    e and o of an entry stays open or close, because the rules of the variety do not know it. *stressed_long*
    names the vowels that the variety makes long under stress and only there."""

    def __init__(self, nation: dict[str, str], region: dict[str, str], keep_mid: bool = False,
                 stressed_long: tuple[str, ...] = ()):
        self.nation, self.region, self.keep_mid, self.stressed_long = nation, region, keep_mid, stressed_long
        self.seen: defaultdict = defaultdict(Counter)
        for word, reading in nation.items():
            national = sounds(reading)
            for i, replacement in enumerate(replacements(national, sounds(region[word]))):
                for context in contexts(national, i):
                    self.seen[context][replacement] += 1

    def usual(self, context) -> Optional[str]:
        counts = self.seen.get(context)
        if counts and (total := sum(counts.values())) >= 4:
            replacement, count = counts.most_common(1)[0]
            if count >= .9 * total:
                return replacement
        return None

    def learned(self, word: list[Sound], i: int, change: Optional[str]) -> Optional[str]:
        """What the variety makes of sound *i* in the other words. The words with the same neighbours on both
        sides decide first. Then a *change* that the rules make in this word wins over one common neighbour."""
        *narrow, after, before, anywhere = map(self.usual, contexts(word, i))
        for replacement in (*narrow, change if change != word[i].ipa else None):
            if replacement is not None:
                return replacement
        found = {after, before, anywhere} - {None}
        return found.pop() if len(found) == 1 and (after is not None or anywhere is not None) else change

    def replacement(self, entry: list[Sound], i: int, rules: list[Sound], j: Optional[int], change: str,
                    next_is_aligned: bool) -> str:
        """What sound *i* of the entry becomes; the national rules have it at *j*, and the region *change* there."""
        sound = entry[i].ipa
        around = [(neighbour(entry, i + d), neighbour(rules, j + d)) for d in (-1, 1)] if j is not None else []
        same = j is not None and rules[j].ipa == sound
        if same and sound in self.stressed_long and entry[i].stressed != rules[j].stressed:
            return sound + "ː" if entry[i].stressed else sound
        if same and all(a == b for a, b in around):
            return change
        alike = same and all(kind(a) == kind(b) for a, b in around)
        count = len(SOUND.findall(change))
        # At the end of a word the next sound is certain, so a sound can also drop there.
        if alike and around[1][0] == around[1][1] and (count == 1 or not count and around[1][0] == EDGE):
            return change
        learned = self.learned(entry, i, change if alike and count == 1 else None)
        if (learned is None or len(SOUND.findall(learned)) != 1
                or learned in (GLIDE_VOWEL.get(sound), VOWEL_GLIDE.get(sound)) and not (alike and learned == change)):
            learned = sound
        if j is not None and kind(rules[j].ipa) == kind(sound) and next_is_aligned:
            before, after = added(rules[j].ipa, change)
            if learned not in (before, after):
                return before + learned + after
        return learned

    def read(self, word: str, entry: str) -> str:
        """The regional reading of *word*, whose national lexicon entry is *entry*."""
        national, rules = sounds(entry), sounds(self.nation[word])
        changes = replacements(rules, sounds(self.region[word]))
        at = {i: j for i, j in align(national, rules) if i is not None and j is not None}
        reading, marks, mark_end, last = "", "", None, ""
        for i, sound in enumerate(national):
            marks += sound.marks
            j = at.get(i)
            new = self.replacement(national, i, rules, j, changes[j] if j is not None else "",
                                   i + 1 == len(national) or i + 1 in at)
            if self.keep_mid and {sound.ipa, new} in MID_VOWELS:
                new = sound.ipa
            if not new:
                continue
            if i and new == last and national[i - 1].ipa != sound.ipa and not is_vowel(new):
                reading = reading[:-len(last)]
            reading += marks
            if "ˈ" in marks or "ˌ" in marks:
                mark_end = len(reading)
            marks = ""
            if mark_end is not None and is_vowel(sound.ipa):
                reading = move_mark(reading, mark_end)
                mark_end = None
            reading += new
            last = (SOUND.findall(new) or [""])[-1]
        return reading


def move_mark(reading: str, end: int) -> str:
    """Put the stress mark that ends at *end* after the last vowel that follows it.

    A glide of the entry that is a vowel in the variety is a syllable of its own (acorˈdjão, acordeˈão)."""
    *_, vowel = [None, *re.finditer(VOWEL.pattern + "[\u0300-\u036fː]*", reading[end:])]
    if vowel is None:
        return reading
    cut = end + vowel.end()
    return reading[:end - 1] + reading[end:cut] + reading[end - 1] + reading[cut:]

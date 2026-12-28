"""Check that a dictionary supports each word row.

    python scripts/check_citations.py <code> <dictionary folder> [--drop]

The folder holds the files that ``FILES`` names. A row passes when a
dictionary has the word and agrees with its reading. When no dictionary has the
word, it passes when it is an inflected form of a dictionary word and keeps its
sounds, or when it is a compound of two dictionary words. A row with the
citation ``UNSUPPORTED`` or ``CHANGED`` claims no source and also passes. ``--drop`` rewrites
``word_rows.tsv``: each row that passes gets its citation, and the others leave.

Two readings agree when their consonants are equal, their stressed vowels are
of one class and their stress is on one syllable. English compares each full
vowel too, and Italian each vowel without the height of an unstressed e or o.
"""
from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

import word_rows as wr  # noqa: E402

FILES = {
    "en-GB": (("Britfone", "britfone.main.3.0.1.csv"), ("en.wiktionary, by WikiPron (eng_latn_uk_broad, no stress marks)",
              "eng_latn_uk_broad.tsv"), ("CMUdict, with the vowels of this accent", "cmudict.dict")),
    "en-US": (("CMUdict", "cmudict.dict"), ("en.wiktionary, by WikiPron (eng_latn_us_broad, no stress marks)", "eng_latn_us_broad.tsv")),
    "it-IT": (("CLIPS", "clips_it.tsv"), ("en.wiktionary, by WikiPron (ita_latn_broad, no stress marks)", "ita_latn_broad.tsv")),
    "nl-NL": (("INT pronunciation data (ipa-dict nl.txt)", "nl.txt"),
              ("en.wiktionary, by WikiPron (nld_latn_broad, no stress marks)", "nld_latn_broad.tsv")),
}
#: A dictionary of another accent supports a word only when no dictionary of the accent has it.
OTHER_ACCENT = ("CMUdict, with the vowels of this accent",)
ARPA = {"AA": "ɑː", "AE": "æ", "AH": "ʌ", "AO": "ɔː", "AW": "aʊ", "AY": "aɪ", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð",
        "EH": "ɛ", "ER": "ɜːɹ", "EY": "eɪ", "F": "f", "G": "ɡ", "HH": "h", "IH": "ɪ", "IY": "iː", "JH": "dʒ", "K": "k",
        "L": "l", "M": "m", "N": "n", "NG": "ŋ", "OW": "əʊ", "OY": "ɔɪ", "P": "p", "R": "ɹ", "S": "s", "SH": "ʃ",
        "T": "t", "TH": "θ", "UH": "ʊ", "UW": "uː", "V": "v", "W": "w", "Y": "j", "Z": "z", "ZH": "ʒ"}
#: Stressed vowels that two dictionaries or accents write for one lexical set.
CLASSES = {
    "en": ["iː i ɪə", "ɪ ɪə i", "ɛ ɛə", "æ ɑː ɑ a", "ɒ ɑː ɔː ɑ ɔ", "ʌ ə", "ʊ uː u ʊə ɔː", "ɜː ʌ ə ɜ", "eɪ", "əʊ oʊ",
           "aɪ", "aʊ", "ɔɪ", "ɛə æ", "ʊə ɔː uː", "ɒ ʌ"],
    "it": ["e", "ɛ", "o", "ɔ", "a", "i", "u"],
    "nl": ["ei eː e", "ou oː o", "aː a", "ɑ", "ɛ", "ɛi", "ɔ ʊ", "ɪ", "i iː", "y yː", "u uː", "ʏ ʉ œ", "øː øy ø øi", "œy",
           "ɑu ʌu", "ə", "ɛː ɛ", "ɔː ɔ", "œː ʏ"],
}
VOWEL = {
    "en": re.compile("aɪ|aʊ|eɪ|ɔɪ|əʊ|oʊ|ɪə|ɛə|ʊə|[iuɑɔɜæɒ]ː|[iuɑɔɜæɒaɛɪʊʌəɚɝe]"),
    "it": re.compile("[aeɛioɔu]"),
    "nl": re.compile("ɛi|œy|øy|øi|ɑu|ʌu|ei|ou|[aeoiyuøɛɔœ]ː|[aeoiyuøɛɔœɑɪʏʉʊə]"),
}
EN_SUFFIXES = {"s": "", "es": "", "'s": "", "ed": "", "d": "", "ing": "ɪŋ ɹɪŋ", "ly": "li", "ness": "nəs nɪs",
               "er": "ə ɚ ɹə ɹɚ", "r": "ə ɚ ɹə ɹɚ", "ers": "əz ɚz ɹəz ɹɚz", "less": "ləs lɪs", "ful": "fəl",
               "able": "əbəl ɹəbəl"}


#: The first parts of three letters or fewer, and the first parts of an Italian compound. Two halves
#: of any other word can be dictionary words by chance (taliban is not tal + iban).
FIRST_PARTS = {
    "en": "bi dis ex mis non sub un uni".split(),
    "nl": "gen hiv top vak bel wit".split(),
    "it": """acqua aero allo anti auto beta cefalo chilo cine contro crono eco endo etto extra filo flebo
        foto genio glosso inter iso maxi meso milli mille mini mio morfo moto multi nano neo normo orto para piro poli
        porno proto quadri quarto radio rock sacro saccaro semi socio sotto sovra spettro super tele tri vetro video
        xeno xero ultra vice pre""".split(),
}


CLITIC = re.compile("(.*?[aeior])(?:mi|ti|ci|vi|si|lo|la|li|le|gli|ne|(?:me|te|ce|ve|se|glie)(?:lo|la|li|le|ne))$")
DUTCH_ENDING = re.compile("(?:e|n|en|nd|nde|s|'s|es|t|te|ten|d|de|den|er|ers|ere|st|ste|sten|end|ende|"
                          "je|jes|tje|tjes|eren|eerde|eerd)?$")


def shared_letters(a: str, b: str) -> int:
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))


def related_dutch(word: str, base: str) -> bool:
    """Whether *word* and *base* differ only in a Dutch ending. A closed syllable writes a long
    vowel with two letters and an open one with one: tomaat, tomaten; leef, leven."""
    def spellings(form: str) -> set[str]:
        return {form, re.sub(r"([aeou])\1(?=[^aeiou]+$)", r"\1", form)}

    def ending(form: str, shared: int) -> bool:
        rest = form[shared:]
        if rest and (rest[0] == form[shared - 1] and rest[0] not in "aeiou" or rest[0] in "vzfs" and len(rest) != 1
                     or rest in ("f", "s")):
            rest = rest[1:]
        return DUTCH_ENDING.match(rest) is not None or DUTCH_ENDING.match(form[shared:]) is not None

    for a in spellings(word.replace("ë", "e").replace("’", "'")):
        for b in spellings(base):
            shared = shared_letters(a, b)
            if (shared >= 4 or a.startswith(b + "'")) and len(b) - shared <= 3 and ending(a, shared) and ending(b, shared):
                return True
    return False


def related_italian(word: str, base: str) -> bool:
    """Whether *word* is a form of *base*: another ending vowel, or a verb form with a pronoun."""
    verb = CLITIC.match(word)
    stem = verb.group(1).rstrip("aeior") if verb else ""
    if len(stem) >= 3 and re.fullmatch(re.escape(stem) + "r?(?:[aeio]|[aeio]no|[aeio]?re)", base):
        return True
    word, base = (re.sub("(h?[aeio]+|(?<=[aeo])no)$", "", form) for form in (word, base))
    return len(word) >= 3 and word == base


def fold(ipa: str, language: str) -> str:
    """*ipa* with the notation differences of the dictionaries removed; stress stays as ``ˈ``."""
    text = ipa.replace("ˌ", "").replace(".", "").replace("͡", "").replace("g", "ɡ").replace("'", "ˈ").strip("/ ")
    for c in "lmn":
        text = text.replace(c + "̩", "ə" + c)
    if language == "en":
        text = text.replace("ɐ", "ʌ").replace("ɚ", "əɹ").replace("ɝ", "ɜːɹ").replace("oʊ", "əʊ").replace("ʌɪ", "aɪ").replace("ɛː", "ɛə")
        text = text.replace("iːɹ", "ɪɹ").replace("dj", "dʒ").replace("tj", "tʃ")
        text = re.sub("ɹ(?=ˈ?[^aeiouæɑɒɔəɛɜɪʊʌˈ]|$)", "", re.sub("a(?![ɪʊ])", "æ", text))
        text = re.sub("ɛ?ɪ̯", "ɪ", text).replace("ɫ", "l").replace("ᵻ", "ɪ").replace("əː", "ɜː")
        text = re.sub("iʊ(?=z?$)|ɪəʊ", "iəʊ", text)
        return re.sub("[̃̆̈̚ʔʰᵻ]", "", text)
    if language == "it":
        text = re.sub("ˈ([^aeɛioɔujw]*[jw])", r"\1ˈ", re.sub("[ːʲ͈̯̪]", "", text)).replace("j", "i").replace("w", "u").replace("ŋ", "n").replace("ɱ", "n")
        text = re.sub(r"([^aeɛioɔu])(ˈ?)\1", r"\2\1", text)
        text = re.sub("s(?=ˈ?[bdɡvmnlr])", "z", text)
        # CLIPS writes [s] between vowels where the spec writes the [z] of the north.
        return re.sub("(?<=[aeɛioɔu])(ˈ?)s(?=[aeɛioɔu])", r"\1z", text)
    text = re.sub("[χxɣʝ]", "x", text.replace("̯", "")).replace("ɒː", "oː").replace("ɹ", "r").replace("ʀ", "r").replace("ʁ", "r").replace("ɾ", "r")
    text = re.sub("ŋ(?=ˈ?[xk])|m(?=ˈ?[pb])", "n", text)
    return text.replace("ʋ", "w").replace("ɦ", "h").replace("ᵊ", "").replace("eɪ", "ei").replace("oʊ", "ou")


AFFRICATES = {"en": ("tʃ", "dʒ"), "it": ("tʃ", "dʒ", "ts", "dz"), "nl": ()}


@lru_cache(maxsize=None)
def syllables(ipa: str, language: str) -> tuple[tuple[str, ...], tuple[int, ...]]:
    """The segments of a folded reading, and the index of each vowel with a primary stress."""
    segments, stressed, mark, i = [], [], False, 0
    while i < len(ipa):
        if ipa[i] == "ˈ":
            mark, i = True, i + 1
            continue
        vowel = VOWEL[language].match(ipa, i)
        size = vowel.end() - i if vowel else 2 if ipa[i:i + 2] in AFFRICATES[language] else 1
        if vowel and mark:
            mark = stressed.append(len(segments))
        segments.append(ipa[i:i + size])
        i += size
    return tuple(segments), tuple(stressed)


def is_vowel(segment: str, language: str) -> bool:
    return VOWEL[language].fullmatch(segment) is not None


def same_vowel(a: str, b: str, language: str) -> bool:
    return a == b or any(a in c.split() and b in c.split() for c in CLASSES[language])


#: The citation of a reading that no dictionary supports. Such a row keeps a reading that an earlier
#: release gave, so that the word does not change without a source.
UNSUPPORTED = "no dictionary supports this; the reading of orthography2ipa 11.12"
#: The same, for a corrected reading.
CHANGED = "no dictionary supports this; changed from the reading of orthography2ipa 11.12"
#: The start of a citation that explains its own reading; these rows are read by hand.
BY_HAND = ("DìPIn", "INT pronunciation data has a slip", "the stem of architect", "the letter names of",
           "Britfone has a slip", "CMUdict has a slip", "CMUdict writes", "CLIPS writes")


#: Unstressed vowels that English dictionaries write for one weak syllable.
WEAK = {"ə", "ɪ", "i", "iː", "ʊ", "u", "uː"}


def agree(row: str, source: str, language: str, ending: int | None = None) -> bool:
    """Whether *source* supports *row*. With *ending*, the last *ending* sounds of the row are free after the stressed vowel."""
    a, x = syllables(fold(row, language), language)
    b, y = syllables(fold(source, language), language)
    free = {"en": ("j",), "it": (), "nl": ("ə", "t", "n", "j")}[language]
    nuclei = [i for i, s in enumerate(a) if is_vowel(s, language)]
    x = x[0] if x else nuclei[0] if len(nuclei) == 1 else -1
    prefix = ending is not None
    if prefix:
        # A final Dutch [t] is [d] before an ending: ongekend, ongekende.
        a = a[:max(x + 1, len(a) - ending - (language == "nl"))]

    def loose(segments, i):
        """A sound that one dictionary writes and another leaves out."""
        # A syllabic consonant, or the glide to a schwa: [bɒtl̩] and [bɒtəl], [faɪə] and [faɪ].
        weak = language == "en" and segments[i] == "ə" and (
            i + 1 < len(segments) and segments[i + 1] in ("l", "m", "n", "ɹ") or i and is_vowel(segments[i - 1], "en"))
        return weak or segments[i] in free

    @lru_cache(maxsize=None)
    def match(i: int, j: int) -> bool:
        if i == len(a) and (prefix or j == len(b)):
            return True
        if i < len(a) and j < len(b):
            p, q = a[i], b[j]
            vowels = is_vowel(p, language), is_vowel(q, language)
            if all(vowels):
                stress = not y or (j in y if i == x else j not in y or len(y) > 1)
                if i == x or language == "nl":
                    same = i != x or same_vowel(p, q, language)
                elif language == "it":
                    same = p.translate(EO) == q.translate(EO)
                else:
                    same = (same_vowel(p, q, language) and "ə" not in (p, q) or p == q or {p, q} <= WEAK
                            or {p, q} in ({"ɪ", "ɛ"}, {"ʌ", "ə"}, {"ɜː", "ə"}) or i < x and {p, q} == {"ə", "əʊ"})
                if stress and same and match(i + 1, j + 1):
                    return True
            elif not any(vowels) and p == q and match(i + 1, j + 1):
                return True
        return (i < len(a) and i != x and loose(a, i) and match(i + 1, j)
                or j < len(b) and j not in y and loose(b, j) and match(i, j + 1))

    return match(0, 0)


EO = str.maketrans("ɛɔ", "eo")


def load(path: Path) -> dict[str, list[str]]:
    words = defaultdict(list)
    for line in path.read_text(encoding="utf-8").splitlines():
        if path.suffix == ".csv":
            word, reading = line.split(", ", 1)
            word, reading = re.sub(r"\(\d\)$", "", word), reading.replace(" ", "")
        elif path.suffix == ".dict":
            word, *phones = line.split("#")[0].split()
            word, marked = re.sub(r"\(\d\)$", "", word), any(p.endswith("1") for p in phones)
            reading = "".join(("ˈ" if p.endswith("1") and marked else "") + (
                "ə" if p == "AH0" else "əɹ" if p == "ER0" else ARPA[p.rstrip("012")]) for p in phones)
        else:
            word, reading = line.split("\t")[:2]
            if reading == "ipa":
                continue
            reading = reading.replace(" ", "")
            if path.name == "nl.txt":
                import nl_notation
                words[word.lower()] += [nl_notation.to_spec(r.strip(), word) or r.strip() for r in line.split("\t")[1].split(",")]
                continue
        words[word.lower()].append(reading)
    return words


def american_spelling(word: str) -> str:
    word = re.sub("(?<=[a-z]{2})(i|y)s(e[ds]?|ers?|ing|ations?)$", r"\1z\2", word)
    return re.sub("ll(ed|ing|er|ers)$", r"l\1", word.replace("our", "or").replace("ae", "e").replace("oeu", "eu"))


def suffix_sounds(reading: str, suffix: str) -> list[str]:
    """The sounds of *suffix* after *reading*: the endings -s and -ed take the voice of the last sound."""
    if EN_SUFFIXES[suffix]:
        return EN_SUFFIXES[suffix].split()
    if suffix.endswith("s"):
        return ["ɪz", "əz"] if reading[-1] in "szʃʒ" else ["s"] if reading[-1] in "ptkfθ" else ["z"]
    return ["ɪd", "əd"] if reading[-1] in "td" else ["t"] if reading[-1] in "pkfθsʃ" else ["d"]


def english_bases(word: str):
    """Each ``(base, suffix)`` that English spelling allows for *word*."""
    for suffix in EN_SUFFIXES:
        stem = word.removesuffix(suffix)
        if stem != word and len(stem) > 1 and (suffix not in ("d", "r") or stem.endswith("e")):
            yield stem, suffix
            if suffix in ("ed", "ing", "er", "ers", "able", "es"):
                yield stem + "e", suffix
                if len(stem) > 3 and stem[-1] == stem[-2]:
                    yield stem[:-1], suffix
            if stem.endswith("i") and suffix != "s":
                yield stem[:-1] + "y", suffix


class Checker:
    def __init__(self, code: str, folder: Path, rows: dict[str, tuple[str, str, str]]):
        self.language = code[:2]
        self.dictionaries = [(name, load(folder / file)) for name, file in FILES[code]]
        withheld = ROOT / "sources" / code / "withheld.tsv"
        if withheld.exists():
            for line in withheld.read_text(encoding="utf-8").splitlines():
                self.dictionaries[0][1].pop(line.split("\t")[0], None)
        by_hand = {word: [ipa] for word, (ipa, _, source) in rows.items() if source.startswith(BY_HAND)}
        self.dictionaries.insert(0, ("this lexicon", by_hand))
        self.sources = {word: rows[word][2] for word in by_hand}
        self.by_stem = defaultdict(list)
        for name, words in self.dictionaries:
            for word in words:
                self.by_stem[word[:3]].append((name, word, words))

    def direct(self, word: str, ipa: str) -> tuple[bool, str | None]:
        """Whether a dictionary has *word*, and the citation of the first one that agrees."""
        listed = False
        if self.language == "nl" and not any(word in words for _, words in self.dictionaries):
            # INT writes no accent on a loan: communique.
            word = "".join(c for c in unicodedata.normalize("NFD", word) if not unicodedata.combining(c))
        for name, words in self.dictionaries:
            if word not in words or listed and name in OTHER_ACCENT:
                continue
            if any(agree(ipa, r, self.language) for r in words[word]):
                return True, f"{name}: {word}" + self.other_stress(word, ipa, name)
            listed = listed or name not in OTHER_ACCENT
        return listed, None

    def other_stress(self, word: str, ipa: str, source: str) -> str:
        """A note when *source* marks no stress and a dictionary that does stresses another syllable."""
        def after(reading):
            segments, stressed = syllables(fold(reading, self.language), self.language)
            return {sum(is_vowel(s, self.language) for s in part) for i in stressed for part in (segments[:i], segments[i:])}
        if "no stress marks" in source:
            for name, words in self.dictionaries:
                marked = [r for r in words.get(word, ()) if "ˈ" in r and "no stress marks" not in name]
                if marked and after(ipa) and not any(after(ipa) & after(r) for r in marked):
                    return f"; {name.split(',')[0]} has another stress"
        return ""

    def readings(self, word: str) -> tuple[str, list[str]]:
        return next(((name, words[word]) for name, words in self.dictionaries if word in words), ("", []))

    def ending(self, word: str, base: str) -> int:
        """The number of sounds that *word* has after the letters that it shares with *base*."""
        rest = word[shared_letters(word, base):]
        return len(re.sub("gl(?=i)|gn|ch|gh|sc(?=[ei])", "-", rest) if self.language == "it" else rest)

    def form(self, word: str, ipa: str) -> str | None:
        if self.language == "en":
            for base, suffix in english_bases(word):
                name, readings = self.readings(base)
                if word == base + suffix and suffix in ("ed", "er", "ers", "ing") and self.readings(base + "e")[1]:
                    continue
                if any(agree(ipa, r + s, "en") for r in readings for s in suffix_sounds(r, suffix)):
                    return f"form of {base}: {name}"
            return None
        if self.language == "nl" and word.startswith("ge") and ipa.startswith("χə"):
            stem = self.direct(word[2:], ipa[2:])[1] or self.form(word[2:], ipa[2:])
            if stem:
                return f"participle with ge-, {stem}"
        found, related = [], related_dutch if self.language == "nl" else related_italian
        for name, base, words in self.by_stem.get(word[:3], ()):
            if name == "this lexicon" or not related(word, base):
                continue
            if any("ˈ" in r and agree(ipa, r, self.language, ending=self.ending(word, base)) for r in words[base]):
                found.append((abs(len(word) - len(base)), base, name))
        return "form of {1}: {2}".format(*min(found)) if found else None

    def ends(self, ipa: str, second: str) -> bool:
        """Whether *ipa* keeps the full vowel that has the stress in *second*."""
        part, stressed = syllables(fold(second, self.language), self.language)
        whole, _ = syllables(fold(ipa, self.language), self.language)
        nucleus = stressed[0] if stressed else next(i for i, s in enumerate(part) if is_vowel(s, self.language))
        vowels = [s for s in whole if is_vowel(s, self.language)]
        after = sum(is_vowel(s, self.language) for s in part[nucleus:])
        return len(vowels) >= after and same_vowel(vowels[-after], part[nucleus], self.language)

    def compound(self, word: str, ipa: str) -> str | None:
        for cut in range(2, len(word) - 2):
            for link in ("", "-", "s") if self.language == "nl" else ("", "-"):
                first, second = word[:cut], word[cut:]
                if not second.startswith(link) or len(second) - len(link) < (3 if self.language == "nl" else 4):
                    continue
                if first not in FIRST_PARTS[self.language] and (self.language == "it" or len(first) < 4 and link != "-"):
                    continue
                second = second[len(link):]
                (n1, a), (n2, b) = self.readings(first), self.readings(second)
                for p in a:
                    for q in b:
                        middle = "s" if link == "s" else ""
                        if (agree(ipa, p + middle + q.replace("ˈ", ""), self.language)
                                or agree(ipa, p.replace("ˈ", "") + middle + q, self.language)) and self.ends(ipa, q):
                            return f"compound of {first} + {second}: {n1}" + (f", {n2}" if n2 != n1 else "")
        return None

    def citation(self, word: str, ipa: str) -> str | None:
        """The citation of a dictionary that supports the reading, or None."""
        if word in self.sources:
            return self.sources[word]
        listed, source = self.direct(word, ipa)
        if listed:
            return source
        if self.language == "en" and (american := american_spelling(word)) != word:
            source = self.direct(american, ipa)[1] or self.form(american, ipa)
            if source:
                return f"the spelling {american}: {source}"
        return self.form(word, ipa) or self.compound(word, ipa)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("code", choices=sorted(FILES))
    ap.add_argument("folder", type=Path)
    ap.add_argument("--drop", action="store_true", help="rewrite the citations and drop the rows with no support")
    args = ap.parse_args(argv)
    path = ROOT / "sources" / args.code / "word_rows.tsv"
    rows = wr.read_rows(path)
    checker = Checker(args.code, args.folder, rows)
    cited = {word: checker.citation(word, ipa) for word, (ipa, _, _) in rows.items()}
    failed = [word for word, source in cited.items() if source is None and rows[word][2] not in (UNSUPPORTED, CHANGED)]
    for word in failed:
        print(word, *rows[word], sep="\t")
    print(len(rows), "rows,", len(failed), "without support;",
          dict(Counter(re.sub(":.*|(form|compound) of .*?: .*", r"\1", s) for s in cited.values() if s)),
          sum(source is None for source in cited.values()) - len(failed), "marked as unsupported", file=sys.stderr)
    if args.drop:
        kept = {w: (ipa, reason, cited[w] or old) for w, (ipa, reason, old) in rows.items() if w not in failed}
        path.write_text("\t".join(wr.HEADER) + "\n" + "".join(
            "\t".join((w, *kept[w])) + "\n" for w in sorted(kept)), encoding="utf-8")
    return 1 if failed and not args.drop else 0


if __name__ == "__main__":
    sys.exit(main())

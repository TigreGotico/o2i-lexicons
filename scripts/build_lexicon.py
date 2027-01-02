"""Build the residual lexicon of one language from one gold.

    python scripts/build_lexicon.py en-GB wikipron --cache .cache \\
        --britfone britfone.main.3.0.1.csv --report build-report.json
    python scripts/build_lexicon.py pt-PT infopedia --homographs heterophonic_homographs.csv \\
        --preao preao_words.txt --report build-report.json
    python scripts/build_lexicon.py pt-BR nilc --nilc unitex_sample_transcribed.txt \\
        --michaelis michaelis-snapshot.jsonl --homographs heterophonic_homographs.csv \\
        --report build-report.json

The script runs the installed orthography2ipa over every word of the gold. It
keeps a word only when the rules get it wrong under the board's own scoring:
the PER against every gold reading of the word is above zero, after the
board's broad, stress-free normalisation. The comparison ignores stress on
purpose: some source stress marks contradict the spelling (Infopédia câmera
[kɐˈmɨɾɐ], NILC caiu [ˈkaiw]), and WikiPron, the second source of most such
words, writes no stress, so a source stress mark alone never overrides the
rules (``prune_check.py`` still compares the stress of an entry). The entry is
the first gold reading, in the order the loader of the source gives, that is
IPA-only and inside the spec's phoneme inventory.

A spec that models one accent takes its entry only from a reading in that
accent (``ACCENT_SCREENS``). The en-GB spec models Received Pronunciation. An
en-GB reading is out when it is rhotic (``lexicon_build.rhotic_segment``), when
it has a vowel outside the RP vowels of Roach (2004)
(``lexicon_build.rp_vowel_outside``), or when it has too few phones for its
spelling (``lexicon_build.truncated``). A word whose every reading fails a
screen leaves the lexicon, and ``--excluded`` lists it with its readings.

A code can have a second source that chooses among the readings of the gold
(``AGREEMENT_SOURCES``). When WikiPron gives an en-GB word more than one
reading, the entry is the reading that agrees with a stressed Britfone
reading of the word (``lexicon_build.agrees``), and the Britfone order
decides between two that agree. When WikiPron gives the word one reading and
Britfone has no line for it, there is no choice to make, and the reading is
the entry when it passes the screens. A word whose readings all disagree with
Britfone leaves the lexicon, and so does a word with several readings that
Britfone does not hold: no entry is better than a guess, because an entry
overrides the rules. Such a word still counts toward a lead. The sidecar
field ``confirmation`` names the basis of each entry (``CONFIRMATIONS``). A
word whose rules output agrees with Britfone needs no entry, and a homograph
of ``lexicon_build.HOMOGRAPHS`` gets none, because an entry cannot choose by
sense.

Words that share a spelling pattern and the same error at it form a lead. A
lead is a question for the linguistic literature, not a rule. Its words stay
out of the lexicon until a cited source settles the pattern, and the build
report lists every lead.

A source can screen the words that pass the leads (``screen_infopedia``).
An Infopédia entry must pass four tests, in this order:

1. It reads the same headword as the rules: the same first onset, nearly the
   same consonants, the same number of syllables up to one deleted vowel or
   formed glide, and the same end (``lexicon_build.other_reading_reason``).
2. It is not a closed-class word or a one-letter headword, whose dictionary
   reading is a citation form or a letter name
   (``lexicon_build.closed_class_reason``).
3. It is not a homograph with two readings by sense
   (``lexicon_build.HOMOGRAPHS`` and the bifonia list that ``--homographs``
   names), and it carries no Lisbon-only feature that
   cannot be put in the pt-PT norm (``lexicon_build.lisbon_prepalatal_vowel``).
   The build writes the Lisbon [ɐj] as [ej] before it compares the rules
   (``lexicon_build.lisbon_to_pt_pt``). Its only difference from the rules is
   not an open orthography2ipa rule defect (``lexicon_build.OPEN_RULE_BUGS``),
   and a hand check did not find the reading wrong, and no second dictionary
   fails to support it while the rules read the word as that dictionary
   implies (``lexicon_build.KNOWN_SOURCE_DEFECTS``).
4. A second source gives the same reading: a hand-typed pt.wiktionary
   reading, or WikiPron pt-PT where it gives the word one reading. The Portal
   da Língua Portuguesa Lisbon reading and a row merged from Infopédia and
   pt.wiktionary are recorded, but they keep no entry on their own.

A word that differs from the rules only in a fact that the spelling cannot show
never joins a lead and needs no second source (``infopedia_residual``). The
sources that agree with it are still recorded. An unstressed vowel in a slot of
``lexicon_build.vowel_slots`` is such a fact. The slot of a vowel where AO90
dropped a silent consonant needs ``--preao``, a word list in the spelling before
AO90 (``lexicon_build.ao90_dropped_consonant``).

``--screened`` lists every word that reaches the screen, with the test it
fails, or ``kept`` and the sources that agree with it.

A reading with a stress mark between a consonant and the vowel after it
places the mark inside the onset (jakˈuzɐ for jaˈkuzɐ). The build takes the
next reading of the word, or leaves the word out.

An entry's primary stress mark stands before the onset of the stressed
syllable (``lexicon_build.onset_stress``). The onset is one consonant or an
obstruent + liquid cluster that Cunha & Cintra (7th ed., p. 64) list as
inseparable. Mateus & d'Andrade (1998, D.E.L.T.A. 14(1), pp. 14-18) give any
consonant before it an empty nucleus of its own in European Portuguese. So
Infopédia's ɐˈɡnelu and ɐfiˈksaɾ become ɐɡˈnelu and ɐfikˈsaɾ, and ɐˈtlɔjdɨ
stays. A cluster at the start of a word stays whole (ˈɡnomu). The mark never
moves across a live prefix seam of ``silabificador.morphology``
(``prefix_seam``). Only the mark moves: the sounds and the stressed vowel stay,
and the build report counts each case.

A NILC entry passes the same screen (``screen_nilc``). Its reading is first put
in the pt-BR norm (``lexicon_build.nilc_to_pt_br``). Its second source is a
hand-typed pt.wiktionary Brazil line, Michaelis where the correction is one that
its notation shows, or WikiPron pt-BR where it gives the word one reading. A word
that differs from the rules only in a fact that the spelling cannot show never
joins a lead (``lexicon_build.lexical_class``). ``mine_wiktionary`` adds the words
of Michaelis and pt.wiktionary that the file lacks.

The gold must sit on a tier that can gate a quality decision in
orthography2ipa. A silver set or a competitor's output is refused.

The build sorts each entry into an exception or a patch (``entry_kinds``) and
writes the exceptions under ``<out>/<code>/`` and the patches under
``<out>/patches/<code>/``. Each kind gets a file, which can be empty.
"""
from __future__ import annotations

import argparse
import csv
import functools
import hashlib
import itertools
import json
import re
import shlex
import sys
from collections import Counter
from pathlib import Path
from typing import Callable, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orthography2ipa
from orthography2ipa.inventory import phoneme_inventory, tokenize as inventory_tokenize
from orthography2ipa.lexicon import is_ipa_string
from orthography2ipa.version import VERSION_STR
import silabificador
from silabificador import graphemes as silabificador_graphemes
from silabificador import morphology as silabificador_morphology

import entry_kinds as ek
import lexicon_build as lb
import o2i_harness
import pt_br_infopedia_assumed as pia
import pt_br_open_forms as pof
import pt_br_verb_forms as pvf
import strong_preterite_rows as spr

ROOT = Path(__file__).resolve().parent.parent
PACKAGED_PT_BR = ROOT / "o2i_lexicons" / "data" / "pt-BR"
sys.path.insert(0, str(ROOT))
from o2i_lexicons import PATCH_DIR  # noqa: E402
from o2i_lexicons.schema import ALLOWED_TIERS, STRESS_MARKS  # noqa: E402

#: The sources of the portuguese_unified gold that are Infopédia rows: an
#: Infopédia entry, and an entry with the same reading in Infopédia and in
#: Wiktionary.
INFOPEDIA_SOURCES = {"infopedia", "infopedia+wiktionary"}


#: The portuguese_unified region of the Portal readings that can corroborate
#: a pt-PT entry: the Portal's Lisbon standard.
PORTAL_LISBON = "pt-PT-x-lisboa"

#: The regions of the pt.wiktionary readings that can corroborate a pt-PT
#: entry: European Portuguese, and a reading with no region qualifier.
WIKTIONARY_REGIONS = {"pt-PT", "pt"}


#: The regions of the pt.wiktionary readings that can corroborate a pt-BR entry.
#: A row with no region is not a Brazil line.
WIKTIONARY_BR_REGIONS = {"pt-BR", "pt-BR-x-paulistano", "pt-BR-x-paulista"}

#: The NILC tags of a closed-class word (DELAF), and of a line that spells out
#: an abbreviation or an acronym or lists a prefix.
NILC_CLOSED_TAGS = ("PREP", "CONJ", "DET", "PRO")
NILC_SPELLED_TAGS = ("SIGL", "ABREV", "PFX")

#: The tag of a verb form, and of the noun or adjective a verb form may share a
#: spelling with.
NILC_VERB_TAG = "V"
NILC_PROPER_NOUN_TAG = "N+Pr"
NILC_NOMINAL_TAGS = ("N", "A")

NILC_URL = ("https://github.com/dash219/aeiouado_g2p/blob/"
            "92055ad7844ad7713bc115db4e6baec071ce7a9b/etc/unitex_sample_transcribed.txt")


def load_wikipron(bench, code: str, inputs: dict[str, Path]):
    return bench.load_wikipron(code, sys.maxsize), []


def load_infopedia(bench, code: str, inputs: dict[str, Path]):
    """The ``(headword, reading)`` pairs of the Infopédia rows of the
    portuguese_unified gold, and the ``(headword, reason, reading)`` rows of
    the readings left out.

    Infopédia transcribes the European Portuguese standard, so only pt-PT
    takes them. A row that the board's corrections overlay lists is left out:
    its reading contradicts a written accent, lacks the stress mark, or
    transcribes another headword. A row with several readings, separated by
    commas, gives each of them in order. Each reading is put in the spec's
    symbols (``lexicon_build.INFOPEDIA_NOTATION``), except one that writes
    [r] where the spelling has the strong rhotic: there [r] is not the tap.
    """
    if code != "pt-PT":
        raise SystemExit(f"Infopédia transcribes European Portuguese; {code} cannot take it")
    region = bench._PT_UNIFIED_REGIONS[code]
    overlay = {(r["word"], r["source"], r["pos"], r["original_reading"])
               for r in bench.read_pt_unified_corrections()
               if r["region"] == region and r["field"] == "ipa_narrow"}
    text = bench._fetch(bench._PT_UNIFIED_URL, "portuguese_pronunciation_lexicon.jsonl")
    readings: dict[str, list[str]] = {}
    excluded: list[tuple[str, str, str]] = []
    for line in text.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        source = bench.pt_unified_source(row)
        if row.get("region") != region or source not in INFOPEDIA_SOURCES:
            continue
        word, ipa = row["word"], (row.get("ipa_narrow") or "").strip()
        if not word or not ipa:
            continue
        if (word, source, row.get("pos") or "", row.get("ipa_narrow")) in overlay:
            excluded.append((word, "listed by the board's corrections overlay", ipa))
            continue
        for reading in filter(None, (r.strip() for r in ipa.split(","))):
            if lb.strong_r_is_ambiguous(word, reading):
                excluded.append((word, "[r] where the spelling has the strong rhotic",
                                 reading))
                continue
            readings.setdefault(word, []).append(reading)
    pairs = [(word, lb.infopedia_to_spec(reading)) for word, group in readings.items()
             for reading in lb.full_form_first(group)]
    return pairs, excluded


def infopedia_references(bench, engine, code: str):
    """The closed-class words of the language, and the readings of the
    sources that can corroborate an Infopédia reading, per lexicon key.

    WikiPron corroborates only the words for which it gives one reading. A
    row that is in Infopédia and in pt.wiktionary goes under ``merged``: it
    repeats the Infopédia reading. A closed-class word is one that the spec reads unstressed
    (``stress.cliticless_words``), or that a portuguese_unified row tags with
    a closed-class part of speech (``lexicon_build.CLOSED_CLASS_POS``), or a
    demonstrative (``lexicon_build.PT_DEMONSTRATIVES``).
    """
    region = bench._PT_UNIFIED_REGIONS[code]
    closed = {lb.lexicon_key(w) for w in engine.spec.stress.cliticless_words}
    closed |= lb.PT_DEMONSTRATIVES
    references: dict[str, dict[str, list[str]]] = {
        "wikipron": {}, "wiktionary": {}, "merged": {}, "portal_lisbon": {}}
    text = bench._fetch(bench._PT_UNIFIED_URL, "portuguese_pronunciation_lexicon.jsonl")
    for line in text.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        word = lb.lexicon_key(row["word"])
        if row.get("pos") in lb.CLOSED_CLASS_POS:
            closed.add(word)
        source, where = bench.pt_unified_source(row), row.get("region")
        readings = [r.strip() for r in (row.get("ipa_narrow") or "").split(",") if r.strip()]
        if source == "infopedia+wiktionary" and where == region:
            readings, name = [lb.infopedia_to_spec(r) for r in readings], "merged"
        elif source == "wiktionary" and where in WIKTIONARY_REGIONS:
            name = "wiktionary"
        elif source == "portal" and where == PORTAL_LISBON:
            name = "portal_lisbon"
        else:
            continue
        references[name].setdefault(word, []).extend(readings)
    wikipron: dict[str, list[str]] = {}
    for word, ipa in bench.load_wikipron(code, sys.maxsize):
        wikipron.setdefault(lb.lexicon_key(word), []).append("".join(ipa.split()))
    references["wikipron"] = lb.single_readings(wikipron)
    return frozenset(closed), references


def screen_infopedia(bench, engine, code: str, kept: list[lb.Candidate],
                     norm: Callable[[str], str], inputs: dict[str, Path],
                     lexical: dict[str, str]):
    """The Infopédia words that pass the four tests of the module docstring,
    and one ``(candidate, rules, stage, reason)`` row per screened word.

    A word of *lexical* needs no second source. The sources that agree with it
    are still recorded.
    """
    if "homographs" not in inputs:
        raise SystemExit("the pt-PT build needs --homographs, the bifonia homograph list")
    closed, references = infopedia_references(bench, engine, code)
    listed_homographs = read_homographs(inputs["homographs"])

    def same(a: str, b: str) -> bool:
        return norm(a) == norm(b)

    def form(ipa: str) -> str:
        return bench.normalize(ipa, strip_stress=False, broad=True)

    defects = lb.KNOWN_SOURCE_DEFECTS.get(code, {})
    homographs = lb.HOMOGRAPHS.get(code, {})
    passed, screened = [], []
    for c in kept:
        rules = engine.transcribe_word(c.headword)
        issues = lb.open_rule_bugs(code, c.headword, rules, c.ipa, same)
        mapped = {name: {c.word: [lb.lisbon_to_pt_pt(c.word, r, rules, bench.align)
                                  for r in by_word.get(c.word, ())]}
                  for name, by_word in references.items()}
        sources = lb.corroborating_sources(c.word, c.ipa, mapped, form)
        for stage, reason in (
                ("same headword", lb.other_reading_reason(rules, c.ipa)),
                ("closed class", lb.closed_class_reason(c.headword, closed)),
                ("homograph", homographs.get(c.word) or (
                    "the homograph list holds the word" if c.word in listed_homographs else None)),
                ("Lisbon-only feature",
                 "[ɐ] before a palatal" if lb.lisbon_prepalatal_vowel(
                     norm(rules), norm(c.ipa), bench.align)
                 else "[ɐj] for a vowel not spelled ⟨e ê ei⟩ or an English [eɪ]"
                 if lb.lisbon_aj_left(c.word, c.ipa) else None),
                ("open rule bug", ", ".join(f"o2i#{n}" for n in issues) or None),
                ("known source defect", defects.get(c.word)),
                ("conflict-removed", None if c.word not in lexical or sources else "; ".join(
                     f"{name} {r}" for name in sorted(lb.CORROBORATING_SOURCES)
                     for r in mapped[name][c.word] if lb.readings_agree(rules, r, form))
                 or None),
                ("uncorroborated", None if c.word in lexical
                 or lb.CORROBORATING_SOURCES & set(sources)
                 else "only " + "+".join(sources) if sources
                 else "no second source agrees")):
            if reason is not None:
                screened.append((c, rules, stage, reason))
                break
        else:
            passed.append(c)
            screened.append((c, rules, "kept", "+".join(sources) or "no second source"))
    return passed, screened


@functools.cache
def pt_pt_headwords(bench) -> frozenset[str]:
    """The lexicon keys of the pt-PT rows of portuguese_unified, the
    infinitives among them."""
    region = bench._PT_UNIFIED_REGIONS["pt-PT"]
    text = bench._fetch(bench._PT_UNIFIED_URL, "portuguese_pronunciation_lexicon.jsonl")
    rows = (json.loads(line) for line in text.splitlines() if line.strip())
    return frozenset(lb.lexicon_key(row["word"]) for row in rows if row.get("region") == region)


@functools.cache
def read_pre_ao90(path: Path) -> frozenset[str]:
    """The lexicon keys of a word list in the spelling before AO90."""
    return frozenset(lb.lexicon_key(line.strip())
                     for line in path.read_text(encoding="utf-8").splitlines() if line.strip())


def infopedia_residual(bench, engine, c: lb.Candidate, listed: frozenset[str],
                       inputs: dict[str, Path]):
    """``(class, cited rule)`` of an Infopédia candidate, as ``nilc_residual``.

    The comparison keeps every difference that the board scores. A stressed
    height that a cited rule decides keeps the word a lead: a word that a
    ``PT_LEX`` height rule lists, a written accent, and a rhizotonic form of a
    verb of the first or second conjugation
    (``lexicon_build.rhizotonic_verb_form``).

    The unstressed vowels that the spelling does not show come from the
    engine's lattice (``lexicon_build.vowel_slots``). A vowel where AO90
    dropped a silent consonant needs the pre-AO90 word list that ``--preao``
    names.
    """
    def form(ipa: str) -> str:
        return bench.normalize(ipa, strip_stress=False, broad=True).replace("ˌ", "")

    if "preao" not in inputs:
        raise SystemExit("the pt-PT build needs --preao, a word list in the spelling before AO90")
    pre_ao90 = read_pre_ao90(inputs["preao"])

    def learned(word: str, end: int) -> bool:
        return lb.ao90_dropped_consonant(word, end, pre_ao90)

    rules = engine.transcribe_word(c.headword)
    lattice = [(slot.span[0], slot.span[1], [cand.ipa for cand in slot.candidates])
               for slot in engine.ipa_lattice(c.headword)]
    slots = lb.vowel_slots(c.word, rules, lattice, form, learned)
    found = lb.lexical_class(c.word, rules, c.ipa, form, lb.PT_PT_X_VALUES, slots)
    if found is None or "stressed mid vowel" not in found:
        return found, None
    verb = lb.rhizotonic_verb_form(c.word, pt_pt_headwords(bench))
    return found, (lb.cited_rule_reason(c.word, c.ipa, listed, nasal_closes=False)
                   or (f"a rhizotonic form of {verb}: Cunha & Cintra pp. 429-433 give its vowel"
                       if verb else None))


def infopedia_norm(bench, headword: str, reading: str, rules: str) -> str:
    """An Infopédia reading in the pt-PT norm, given the rules' reading."""
    return lb.lisbon_to_pt_pt(headword, reading, rules, bench.align)


def nilc_tag(entry: str) -> str:
    """The DELAF tag of a ``lemma.TAG:flexion`` entry, without the flexion."""
    return entry.rpartition(".")[2].partition(":")[0]


def read_nilc(path: Path) -> dict[str, dict[str, set[str]]]:
    """word -> NILC reading -> the tags of its lines."""
    words: dict[str, dict[str, set[str]]] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        head, _, transcription = line.rpartition(";")
        surface, _, entry = head.partition(",")
        if transcription:
            word = lb.lexicon_key(surface)
            words.setdefault(word, {}).setdefault(lb.nilc_to_ipa(transcription), set()).add(
                nilc_tag(entry))
    return words


def nilc_verb_tenses(path: Path) -> dict[str, frozenset[str]]:
    """word -> the DELAF tense codes of its lines, for each word that every
    line of the NILC file tags as a verb (``erar.V:P3p`` gives ``P``)."""
    tenses: dict[str, set[str]] = {}
    nominal: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        head, _, transcription = line.rpartition(";")
        surface, _, entry = head.partition(",")
        if not transcription:
            continue
        word = lb.lexicon_key(surface)
        tag, _, flexions = entry.rpartition(".")[2].partition(":")
        if tag != NILC_VERB_TAG:
            nominal.add(word)
            continue
        tenses.setdefault(word, set()).update(f[0] for f in flexions.split(":") if f)
    return {w: frozenset(t) for w, t in tenses.items() if w not in nominal and t}


def nilc_proper_nouns(path: Path) -> frozenset[str]:
    """The words that every line of the NILC file tags as a proper noun
    (``teodoro.N+Pr``)."""
    proper: set[str] = set()
    other: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        head, _, transcription = line.rpartition(";")
        surface, _, entry = head.partition(",")
        if not transcription:
            continue
        tag = entry.rpartition(".")[2].partition(":")[0]
        (proper if tag == NILC_PROPER_NOUN_TAG else other).add(lb.lexicon_key(surface))
    return frozenset(proper - other)


def pt_reasons(code: str, reasons: dict[str, str], kinds: dict[str, tuple[str, str]],
               inputs: dict[str, Path]) -> dict[str, str]:
    """The reason class of each pt-PT or pt-BR word (``entry_kinds.pt_reason``),
    from its kind and, for pt-BR, the proper nouns of the NILC file."""
    names = nilc_proper_nouns(inputs["nilc"]) if code == "pt-BR" else frozenset()
    return {w: ek.pt_reason(code, w, r, kinds[w][0], w in names) for w, r in reasons.items()}


def load_nilc(bench, code: str, inputs: dict[str, Path]):
    """The ``(headword, reading)`` pairs of the NILC training file, and the
    ``(headword, reason, reading)`` rows of the readings left out.

    An abbreviation, an acronym and a prefix are spelled out or bound, so they
    are not word readings. Lines repeat per dictionary entry, so each word and
    reading comes once.
    """
    if code != "pt-BR":
        raise SystemExit(f"the NILC build keys its entries to pt-BR; {code} cannot take them")
    pairs, excluded = [], []
    for word, readings in read_nilc(inputs["nilc"]).items():
        for reading, tags in readings.items():
            spelled = [t for t in tags if t.startswith(NILC_SPELLED_TAGS)]
            if spelled:
                excluded.append((word, f"tagged {spelled[0]}", reading))
            else:
                pairs.append((word, reading))
    return pairs, excluded


def read_michaelis(path: Path | None) -> dict[str, list[str]]:
    """The one-word headwords that Michaelis transcribes, and their readings."""
    words: dict[str, list[str]] = {}
    if path is None:
        return words
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        headword, ipa = row.get("headword") or "", row.get("ipa")
        if row.get("status") == "found" and ipa and lb.WORD_RE.match(headword):
            found = words.setdefault(lb.lexicon_key(headword), [])
            if ipa not in found:
                found.append(ipa)
    return words


def nilc_references(bench, code: str, inputs: dict[str, Path]):
    """The sources that can corroborate a NILC reading, per lexicon key.

    WikiPron pt-BR is the output of the en.wiktionary ``{{pt-IPA}}`` template, so
    it corroborates only the words for which it gives one reading. The Aeiouadô
    lexicon is machine-generated and never takes part.
    """
    wiktionary: dict[str, list[str]] = {}
    closed: set[str] = set()
    text = bench._fetch(bench._PT_UNIFIED_URL, "portuguese_pronunciation_lexicon.jsonl")
    for line in text.splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        word = lb.lexicon_key(row["word"])
        if row.get("pos") in lb.CLOSED_CLASS_POS:
            closed.add(word)
        if (bench.pt_unified_source(row) == "wiktionary"
                and row.get("region") in WIKTIONARY_BR_REGIONS):
            wiktionary.setdefault(word, []).extend(
                r.strip() for r in (row.get("ipa_narrow") or "").split(",") if r.strip())
    wikipron: dict[str, list[str]] = {}
    for word, ipa in bench.load_wikipron(code, sys.maxsize):
        wikipron.setdefault(lb.lexicon_key(word), []).append("".join(ipa.split()))
    return closed, {"wikipron": lb.single_readings(wikipron), "wiktionary": wiktionary}


def read_homographs(path: Path | None) -> frozenset[str]:
    """The words of a heterophonic homograph list (bifonia), by lexicon key."""
    if path is None:
        return frozenset()
    with path.open(encoding="utf-8", newline="") as f:
        return frozenset(lb.lexicon_key(row["word"]) for row in csv.DictReader(f))


def nilc_homograph(word: str, tags: set[str], readings: list[str], others: list[str],
                   entry: str, listed: frozenset[str]) -> str | None:
    """Why a lexicon entry cannot stand for every use of the word, or ``None``.

    A verb form and a noun or adjective with one spelling can differ in the
    stressed mid vowel (gosto [ɔ] and [o]). A homograph list can say so, and so
    can two readings of the file or of another source (*others*).
    """
    mid = lb.stressed_vowel(entry) in tuple("eɛoɔ")
    if mid and NILC_VERB_TAG in tags and tags & set(NILC_NOMINAL_TAGS):
        return "a verb form and a noun or adjective share the spelling"
    if mid and word in listed:
        return "the homograph list holds the word"
    for name, found in (("NILC", readings), ("other source", others)):
        if any(not lb.same_stressed_vowel(found[0], r) for r in found[1:]):
            return f"two {name} readings differ in the stress or the stressed vowel"
    return None


def nilc_residual(bench, engine, c: lb.Candidate, listed: frozenset[str],
                  inputs: dict[str, Path]):
    """``(class, cited rule)`` of a candidate. A class names the lexical facts
    that alone separate it from the rules. A cited rule keeps it a lead."""
    rules = engine.transcribe_word(c.headword)
    found = lb.lexical_class(c.word, rules, c.ipa)
    if found is None or "stressed mid vowel" not in found:
        return found, None
    return found, lb.cited_rule_reason(c.word, c.ipa, listed)


def spec_listed_words(engine) -> frozenset[str]:
    """The words that the stressed-height rules of the spec name."""
    return frozenset(lb.lexicon_key(w) for rule in engine.spec.allophone_rules
                     if rule.id.startswith(("PT_LEX_CLOSE", "PT_LEX_OPEN")) for w in rule.word)


def mine_wiktionary(engine, words: Iterable[str], wiktionary: dict[str, list[str]],
                    michaelis: dict[str, list[str]], closed: frozenset[str],
                    homographs: frozenset[str], listed: frozenset[str], norm):
    """The words that Michaelis and a hand-typed pt.wiktionary Brazil line hold
    and the NILC file does not.

    The reading comes from the pt.wiktionary line. Michaelis only corroborates
    it, so the line may differ from the rules only in the height of the stressed
    vowel, and the entry is the rules' reading with that height: an entry in
    the norm by construction. Returns the entries and one
    ``(candidate, rules, stage, reason)`` row per word.
    """
    passed, rows = [], []
    for word in sorted(words):
        rules = engine.transcribe_word(word)
        lines = [lb.wiktionary_to_ipa(r) for r in wiktionary[word]]
        shown = [r for r in lines if lb.michaelis_can_show(rules, r) and lb.same_stress(rules, r)]
        heights = {lb.stressed_vowel(r) for r in shown}
        changed = heights - {lb.stressed_vowel(rules)}
        entry = lb.with_stressed_vowel(rules, min(changed)) if len(heights) == 1 and changed else rules
        c = lb.Candidate(word, word, norm(rules), norm(entry), entry)
        for stage, reason in (
                ("mined: no reading", None if lines else "the pt.wiktionary row has no reading"),
                ("mined: Michaelis cannot show", None if shown else
                 "the line differs from the rules in more than the stressed vowel height"),
                ("mined: two heights", "the lines give two heights" if len(heights) > 1 else None),
                ("mined: rules right", None if changed else "the line has the rules' height"),
                ("mined: closed class", lb.closed_class_reason(word, closed)),
                ("mined: cited rule", lb.cited_rule_reason(word, entry, listed)),
                ("mined: homograph", nilc_homograph(word, set(), lines, michaelis[word], entry,
                                                    homographs)),
                ("mined: uncorroborated", None if lb.michaelis_agrees(rules, entry, michaelis[word])
                 else "Michaelis gives another stressed vowel")):
            if reason is not None:
                rows.append((c, rules, stage, reason))
                break
        else:
            passed.append(c)
            rows.append((c, rules, "mined", "wiktionary+michaelis"))
    return passed, rows


def screen_nilc(bench, engine, code: str, kept: list[lb.Candidate],
                norm: Callable[[str], str], inputs: dict[str, Path],
                lexical: dict[str, str]):
    """The NILC words that pass the tests of the module docstring, and one
    ``(candidate, rules, stage, reason)`` row per screened word."""
    closed, references = nilc_references(bench, code, inputs)
    closed |= {lb.lexicon_key(w) for w in engine.spec.stress.cliticless_words}
    file_rows = read_nilc(inputs["nilc"])
    michaelis = read_michaelis(inputs.get("michaelis"))
    homographs = read_homographs(inputs.get("homographs"))
    defects = lb.KNOWN_SOURCE_DEFECTS.get(code, {})
    wiktionary = references["wiktionary"]

    def form(ipa: str) -> str:
        return lb.pt_br_form(bench.normalize(ipa, strip_stress=False, broad=False))

    passed, screened = [], []
    for c in kept:
        rules = engine.transcribe_word(c.headword)
        rows = file_rows[c.word]
        tags = set().union(*rows.values())
        readings = [lb.nilc_to_pt_br(c.headword, r, rules, bench.align) for r in rows]
        closed_tag = next((t for t in tags if t.startswith(NILC_CLOSED_TAGS)), None)
        sources = lb.corroborating_sources(c.word, c.ipa, references, form)
        if lb.michaelis_agrees(rules, c.ipa, michaelis.get(c.word, ())):
            sources.append("michaelis")
        for stage, reason in (
                ("same headword", lb.other_reading_reason(rules, c.ipa)),
                ("closed class", lb.closed_class_reason(c.headword, frozenset(closed))
                 or (f"tagged {closed_tag}" if closed_tag else None)),
                ("homograph", nilc_homograph(
                    c.word, tags, readings,
                    michaelis.get(c.word, []) + wiktionary.get(c.word, []), c.ipa, homographs)),
                ("known source defect", defects.get(c.word)),
                ("uncorroborated", None if lb.PT_BR_CORROBORATING_SOURCES & set(sources)
                 else "no second source agrees")):
            if reason is not None:
                screened.append((c, rules, stage, reason))
                break
        else:
            passed.append(c)
            screened.append((c, rules, "kept", "+".join(sources)))
    mined, rows = mine_wiktionary(
        engine, (set(michaelis) & set(wiktionary)) - set(file_rows), wiktionary, michaelis,
        frozenset(closed), homographs, spec_listed_words(engine), norm)
    return passed + mined, screened + rows


def nilc_norm(bench, headword: str, reading: str, rules: str) -> str:
    """A NILC reading in the pt-BR norm, given the rules' reading."""
    return lb.nilc_to_pt_br(headword, reading, rules, bench.align)


#: dataset -> (loader, licence of the entries, the board dataset that holds it,
#: the screen of the words that pass the leads or ``None``, the map of a gold
#: reading to the language's norm before the rules are compared or ``None``,
#: the test that takes a lexical word out of the leads or ``None``). The nilc
#: file is BSD 3-Clause. Its entries ship beside pt.wiktionary readings, so the
#: file takes CC BY-SA 4.0 and keeps the BSD notice.
SOURCES = {
    "wikipron": (load_wikipron, "CC-BY-SA-4.0", "wikipron", None, None, None),
    "infopedia": (load_infopedia, "CC-BY-SA-4.0", "portuguese_unified", screen_infopedia,
                  infopedia_norm, infopedia_residual),
    "nilc": (load_nilc, "CC-BY-SA-4.0", "nilc", screen_nilc, nilc_norm, nilc_residual),
}

#: dataset -> the board datasets that its build reads besides the one that
#: holds it: WikiPron corroborates a pt-PT or pt-BR entry
#: (``infopedia_references``, ``nilc_references``), and portuguese_unified
#: gives the pt.wiktionary readings of pt-BR. No measure is independent of them.
SECOND_SOURCES = {
    "wikipron": frozenset(),
    "infopedia": frozenset({"wikipron"}),
    "lexique": frozenset({"wikipron"}),
    "nilc": frozenset({"portuguese_unified", "wikipron"}),
}

#: code -> the screens of its gold readings, in order. Each screen is a test
#: of ``(headword, reading)`` that is true when the accent of the code's spec
#: does not have the reading, and the reason a word leaves when no reading
#: passes it. The en-GB spec models Received Pronunciation: it is non-rhotic
#: (``lexicon_build.rhotic_segment``), it has the vowels of Roach 2004, p. 243
#: (``lexicon_build.rp_vowel_outside``), and a reading with too few phones for
#: its spelling is cut short (``lexicon_build.truncated``). A screen chooses
#: among the readings of the source and never edits one.
ACCENT_SCREENS = {"en-GB": (
    (lambda headword, reading: lb.rhotic_segment(reading) is not None,
     "every gold reading is rhotic"),
    (lambda headword, reading: lb.rp_vowel_outside(reading) is not None,
     "every non-rhotic reading has a vowel outside the RP vowels"),
    (lb.truncated, "every RP reading has too few phones for its spelling"),
)}

#: code -> the marks that its source writes as notation only, which the
#: entry drops when the spec has no token with them. WikiPron en-GB writes
#: the second part of a diphthong with or without the non-syllabic mark
#: ([a ɪ̯ l] and [a ɪ l] for I'll); Roach (2004, p. 243) writes the diphthongs
#: with no mark.
NOTATION_MARKS = {"en-GB": lb.TIE_BARS + lb.NON_SYLLABIC}

#: The WikiPron commit that the en-GB file is read at, and the sha256 of
#: ``eng_latn_uk_broad.tsv`` there. The build refuses another file, so the
#: sidecar's ``source_url`` names the data that was read.
WIKIPRON_COMMIT = "d282e848a211ea31cfd730f0ced8bc8cdab9e83d"
WIKIPRON_SHA256 = {"en-GB": "f8ca476aa2e96cb22cafbf9099d689b5902a9d321579055081909b2eeafa1b8d"}

#: Britfone 3.0.1 (Jose Llarena, MIT): a British English pronouncing list of
#: about 16,000 words that its README says is "RP/Standard Southern British".
#: Its transcriptions start from cmudict and take the British readings from
#: Wiktionary, Wikipedia and the Collins, Oxford, Cambridge and Macmillan
#: dictionaries (README, Sources), so it shares part of its provenance with
#: WikiPron, but its readings are chosen by hand for one accent.
BRITFONE_COMMIT = "1062be14adc96c358f2087ac5449d72130c7a6f4"
BRITFONE = {
    "name": "britfone",
    "version": "3.0.1",
    "url": ("https://github.com/JoseLlarena/Britfone/blob/"
            f"{BRITFONE_COMMIT}/britfone.main.3.0.1.csv"),
    "sha256": "59f197e98520856d1cc88e380beb54e4314d8712efc4d588b6778819c502d920",
    "licence": "MIT",
    "accent": "RP/Standard Southern British (Britfone README)",
    "normalisation": "lexicon_build.agrees: both readings in lexicon_build.rp_form; "
                     "Britfone [ɐ] read as [ʌ]; an unstressed Britfone weak vowel "
                     "takes lexicon_build.WEAK_VOWELS; Britfone weak forms with no "
                     "primary stress left out",
}

#: code -> the second source that chooses among the readings of a word, and
#: the input argument that holds its file.
AGREEMENT_SOURCES = {"en-GB": (BRITFONE, "britfone")}

#: The basis of an entry of a code with a second source: the value of the
#: sidecar field ``confirmation`` -> what it states.
CONFIRMATIONS = {
    "second_source": "the reading agrees with a stressed reading of agreement_source",
    "single_reading": "the source gives the word one reading, agreement_source has no "
                      "line for the word, and no second source checks the reading",
}


#: The pt-BR exception rows for an unaccented stressed ⟨e⟩ or ⟨o⟩ that the
#: sources agree is open (orthography2ipa#2934). The height of a stressed mid
#: vowel is lexical, so the class citation is the one of ``entry_kinds.pt_br_kind``.
#: ``sources/pt-BR/open_vowels.tsv`` holds one row per word: the word, the
#: reading, and the sources that agree.
OPEN_VOWEL_CITATION = "Cunha & Cintra p. 40; orthography2ipa#1824"
OPEN_VOWEL_RULE = ('a non-Portal source gives positive evidence of the open vowel (pt.wiktionary or NILC) '
                   'and no non-Portal source disagrees; Michaelis alone never supplies a row; an inflected '
                   'form, which Michaelis does not list, has the open vowel in every Brazil reading of its '
                   'en.wiktionary entry and in NILC; a row whose source is "regular plural of <word>" is '
                   'the regular plural of an open row, or of a word that the rules read open, with the reading of the '
                   'rules and the open vowel of that word, and "feminine of <word>" is the feminine in -a of such '
                   'an adjective in -o; a row whose source is '
                   '"rhizotonic form of <verb>; Cunha & Cintra p. 431" is a rhizotonic present form of a '
                   'first-conjugation verb with a written e in the stem, which the grammar gives as [ɛ]; '
                   'a headword that NILC and pt.wiktionary lack gets a row when Michaelis gives the open vowel '
                   'and every Brazil reading of its en.wiktionary entry prints it too; '
                   'a row whose source ends in "rule pending in orthography2ipa" holds the reading that a rule '
                   'of orthography2ipa gives when that rule is released, and it leaves the file when the rules '
                   'read the word: the value of a written x ([ks], [s] or [z]) with the open vowel before [ks], '
                   'or the open vowel before written ct and pt, each as WikiPron pt-BR prints it; '
                   'the IPA is the o2i rules output with the stressed vowel set to the agreed height, and in '
                   'an x row with the phones of the x set to the agreed value')
OPEN_VOWEL_SOURCES = {
    "michaelis": "TigreGotico/michaelis-brazilian-portuguese-transcriptions, raw/entries.jsonl at d8e5e0e4; heights read from TigreGotico/portuguese-unified-pronunciation-lexicon at 23898e1437dc77e84681bb7ce5580a9b3e2d04ba",
    "en.wiktionary": "the Brazil line of the pt-IPA respelling in the en.wiktionary entry of the word, at the revision that the row names",
    "nilc": "dash219/aeiouado_g2p etc/unitex_sample_transcribed.txt at 92055ad7844ad7713bc115db4e6baec071ce7a9b",
    "pt.wiktionary": "the pt-BR rows of TigreGotico/portuguese-unified-pronunciation-lexicon at 23898e1437dc77e84681bb7ce5580a9b3e2d04ba",
    "Aulete Digital": "Aulete Digital (Lexikon Editora Digital, Rio de Janeiro), entry «senhora»: «(se.nho.ra)[ó] sf.», https://www.aulete.com.br/senhora; entry «exceto (ex.ce.to)[é]»: «adj. excetuado», «s. m. (jur.)», which gives exceto the word classes that its plural excetos needs (sources/pt-BR/form_base_overrides.tsv); entry «enquete (en.que.te)[é] sf.1. Pesquisa de opinião»; entry «morno (mor.no)[ô]»: «[Fem.: ó.Pl.: ó.]», which gives morna and mornos the open [ɔ]",
    "Cunha & Cintra metaphony": "Cunha & Cintra, Nova Gramática do Português Contemporâneo, pp. 197-198: the nouns whose plural has the open [ɔ] (esforço, posto, imposto), and p. 267: the adjectives whose feminine has it (disposto, disposta); a row marked partial names the printed word that its own word follows",
    "cunha_cintra": "Cunha & Cintra, Nova Gramática do Português Contemporâneo, p. 429-431: «contrapõem-se levo, levas, leva e levam, com e semiaberto [ɛ]» (p. 429); «Seguem o modelo de levar os verbos da 1.ª conjugação que têm e gráfico no radical, a menos que esta vogal» is in the diphthong ei, or a nasal or a palatal consonant follows it (p. 431, Observações 1); chegar keeps [e] (p. 431, Observações 2)",
    "value of x": "WikiPron pt-BR (por_latn_bz_broad.tsv): the word, or a word of the same stem, prints the x with this value; Foigel & Roos 2021 p. 26 for the contexts",
    "height before ct/pt": "WikiPron pt-BR (por_latn_bz_broad.tsv) prints the open vowel; Cunha & Cintra p. 430-431 for the verb forms",
    "WikiPron pt-BR": "WikiPron pt-BR (por_latn_bz_broad.tsv) prints peça [ˈpɛsɐ] and peço [ˈpɛsu]; the present subjunctive takes the stem of the first person singular of the present indicative (Cunha & Cintra p. 404), and pedir has the open [ɛ] in the stem of both (p. 434: «peço, pedes, pede, pedem, peça, peças, peça, peçam»); it also prints morna [ˈmɔɾnɐ] and Diego [d͡ʒiˈɛɡu], and prints morno with the close [o]",
    "volp": "ABL VOLP queries saved as abl-volp-timbre-top500-queries.jsonl and abl-volp-timbre-x-probe-queries.jsonl in Papers/Languages/Portuguese/Orthography and Dictionaries"
}


#: The pt-BR patch rows for English loanwords that the rules misread.
#: ``sources/pt-BR/loanwords.tsv`` holds one row per word: the word, the
#: reading in the pt-BR spec notation, the source, its URL and the string
#: that the source prints. A row with the source "maintainer decision" has an
#: empty URL and an empty printed string.
LOANWORD_RULE = ("the Brazil line of the hand-written pt-IPA respelling in the en.wiktionary "
                 "entry prints the readings; the entry takes the first printed reading that fits "
                 "the pt-BR spec shapes (an affricate is followed by [i], a loan with initial "
                 "s+consonant takes the prothetic vowel, no coda [ʃ]), writes the strong rhotic "
                 "[ʁ] only word-initially and the coda rhotic as [ɾ], and drops the syllable "
                 "dots; the merge drops the secondary stress mark; a row whose source is "
                 "'maintainer decision' is a reading that the maintainer fixed, with no printed "
                 "source; a row whose source is 'regular plural of <word>' is the row of that "
                 "word with s added to the word and to the reading, and it carries the URL and "
                 "the printed string of that row")


OPEN_VOWEL_PLURAL = pof.PLURAL
OPEN_VOWEL_FEMININE = pof.FEMININE
#: The sources of the metaphony rows: Cunha & Cintra pp. 197-198 list the nouns with an open vowel in the plural,
#: and p. 267 lists disposto, disposta. A word that the pages do not print has the mark ``partial``.
OPEN_VOWEL_METAPHONY = re.compile(r"Cunha & Cintra (?:pp\. 197-198|p\. 267): [\w, ]+?(?:; partial)?")
OPEN_VOWEL_REVISION = re.compile(r"en\.wiktionary revision \d+")
OPEN_VOWEL_RHIZOTONIC = re.compile(r"rhizotonic form of (\w+)ar; Cunha & Cintra p\. 431")
#: Cunha & Cintra p. 431: the stem ⟨e⟩ is open unless it is in ⟨ei⟩ or a nasal or a
#: palatal consonant follows, and chegar keeps [e]. A stem in ⟨c ç g⟩ changes its
#: spelling in the subjunctive, so the reader refuses it.
RHIZOTONIC_STEM = re.compile(r"e(?![mn]|ch|lh|[jx])[b-df-hj-np-tv-z]*[bdfhj-np-tv-z]")
RHIZOTONIC_ENDINGS = ("o", "as", "a", "am", "e", "es", "em")


@functools.cache
def pt_br_rules() -> orthography2ipa.G2P:
    return orthography2ipa.G2P("pt-BR", expose_ambiguous_endings=False,
                               pipeline=orthography2ipa.Pipeline(lexicon={}))


def is_rhizotonic_row(word: str, ipa: str, stem: str) -> bool:
    """True when *word* is a rhizotonic present form of the verb *stem* + ar that the
    grammar gives as [ɛ], and *ipa* is the rules reading with its stressed [e] as [ɛ]."""
    last_e = stem.rfind("e")
    if (last_e < 0 or not RHIZOTONIC_STEM.fullmatch(stem, last_e) or stem.endswith("cheg")
            or word not in {stem + ending for ending in RHIZOTONIC_ENDINGS}):
        return False
    rules = pt_br_rules().transcribe(word)
    stressed = rules.find("e", rules.find("ˈ"))
    return "ˈ" in rules and stressed >= 0 and ipa == rules[:stressed] + "ɛ" + rules[stressed + 1:]


def read_open_vowels(path: Path, base: dict[str, str] | None = None) -> dict[str, tuple[str, str]]:
    """The rows of the open-vowel input as ``{word: (reading, sources)}``.

    A row with the source ``regular plural of <word>`` or ``feminine of <word>`` is a form of an open row
    (``pt_br_open_forms.forms_of``). That row is in the file, or it is a row of *base*, the entries of the
    exception file, which holds the open rows of NILC, or the rules read the word open (``pof.rules_base``). A row with the source
    ``rhizotonic form of <verb>; Cunha & Cintra p. 431`` passes ``is_rhizotonic_row``.
    """
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    words = [word for word, _, _ in rows]
    if len(set(words)) != len(words):
        raise SystemExit(f"{path} lists a word twice: "
                         f"{sorted(w for w, n in Counter(words).items() if n > 1)}")
    by_word = {word: (ipa, sources) for word, ipa, sources in rows}
    if base is None:
        base = dict(line.split("\t") for line in (PACKAGED_PT_BR / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    for word, (ipa, sources) in by_word.items():
        if sources.startswith((OPEN_VOWEL_PLURAL, OPEN_VOWEL_FEMININE)):
            singular = sources.removeprefix(OPEN_VOWEL_PLURAL).removeprefix(OPEN_VOWEL_FEMININE)
            own = by_word.get(singular)
            singular_ipa = own[0] if own else base.get(singular) or pof.rules_base(singular)
            made = [] if singular_ipa is None or (own and own[1].startswith(OPEN_VOWEL_PLURAL)) \
                else pof.forms_of(singular, singular_ipa, singular[:-1] + "a" if singular.endswith("o") else "")
            if (word, ipa, sources) not in made:
                raise SystemExit(f"{path}: the row of {word} is not the {sources.split(' of ')[0]} of {singular}")
        verb = OPEN_VOWEL_RHIZOTONIC.fullmatch(sources)
        if sources.startswith("rhizotonic") and not (verb and is_rhizotonic_row(word, ipa, verb.group(1))):
            raise SystemExit(f"{path}: the row of {word} is not a rhizotonic form with the open vowel: {sources}")
    return by_word


def open_vowel_source_names(sources: str) -> list[str]:
    """The source names of a row, without the revision or the singular that the row names."""
    if sources.startswith(OPEN_VOWEL_PLURAL):
        return ["regular plural"]
    if sources.startswith(OPEN_VOWEL_FEMININE):
        return ["feminine"]
    if OPEN_VOWEL_METAPHONY.fullmatch(sources):
        return ["Cunha & Cintra metaphony"]
    if OPEN_VOWEL_RHIZOTONIC.fullmatch(sources):
        return ["rhizotonic form"]
    return [OPEN_VOWEL_REVISION.sub("en.wiktionary", s).replace("Aulete Digital (Rio)", "Aulete Digital")
            for s in sources.split(", ")]


def merge_open_vowels(entries: dict[str, str], meta: dict, path: Path,
                      other: frozenset[str] = frozenset()) -> None:
    """Add the open-vowel rows to a pt-BR exception part and its sidecar, in place.

    *other* holds the words of the patch file, which no row may repeat.
    """
    rows = read_open_vowels(path, entries)
    clash = sorted(w for w in rows if w in entries or w in other)
    if clash:
        raise SystemExit(f"the build already emits {len(clash)} open-vowel words: {clash[:10]}")
    agreed = Counter(s for _, sources in rows.values()
                     for s in open_vowel_source_names(sources) if s != "Michaelis")
    for word, (ipa, _) in rows.items():
        entries[word] = ipa
        meta["citations"][word] = OPEN_VOWEL_CITATION
        meta["reasons"][word] = "irregular"
    meta["open_vowel_rows"] = {"count": len(rows), "rows_agreed_by": dict(agreed),
                               "rule": OPEN_VOWEL_RULE, "sources": OPEN_VOWEL_SOURCES,
                               "rows": {word: sources for word, (_, sources) in rows.items()}}


def without_open_vowels(entries: dict[str, str], meta: dict) -> None:
    """Remove every open-vowel row from a pt-BR exception part and its sidecar, in place."""
    for word in meta["open_vowel_rows"]["rows"]:
        del entries[word]
        del meta["citations"][word]
        del meta["reasons"][word]
    del meta["open_vowel_rows"]


#: The pt-BR exception rows of ``sources/pt-BR/verb_forms.tsv``: the word, the reading,
#: the source and the verbs. Each row is a stem-stressed present form of a verb, with the
#: open vowel that Cunha & Cintra pp. 430-434 give and the rules read close. The rows are
#: made by ``scripts/pt_br_verb_forms.py`` and leave the file when the rules read the word.
VERB_FORM_CITATION = "Cunha & Cintra pp. 430-434"
VERB_FORM_RULE = ('a row is a stem-stressed present form of a verb of the first, second or third conjugation whose '
                  'stressed stem vowel is open by Cunha & Cintra pp. 430-434 in every verb that has the form; '
                  'the reading is the o2i rules output with only the stressed e or o open; a word with a '
                  'homograph (the bifonia list, a dictionary headword with a close stressed vowel) has no row; '
                  'a row leaves when a release of orthography2ipa reads the word right (scripts/prune_check.py)')


def read_verb_forms(path: Path) -> dict[str, tuple[str, str, str]]:
    """The rows of the verb-form input as ``{word: (reading, source, verbs)}``."""
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    bad = [r[0] for r in rows if len(r) != 4]
    if bad:
        raise SystemExit(f"{path}: a row does not have four fields: {bad[:10]}")
    words = [r[0] for r in rows]
    if len(set(words)) != len(words):
        raise SystemExit(f"{path} lists a word twice: "
                         f"{sorted(w for w, n in Counter(words).items() if n > 1)}")
    for word, ipa, source, verbs in rows:
        problem = pvf.row_problem(word, ipa, source, verbs)
        if problem:
            raise SystemExit(f"{path}: the row of {word} is wrong: {problem}")
    return {word: (ipa, source, verbs) for word, ipa, source, verbs in rows}


def verb_form_classes(verbs: Iterable[str]) -> dict[str, int]:
    """The number of rows per conjugation of the verb that each row names."""
    return dict(Counter(pvf.CONJUGATIONS[verb[-2:]] for verb in verbs))


def merge_verb_forms(entries: dict[str, str], meta: dict, path: Path,
                     other: frozenset[str] = frozenset()) -> None:
    """Add the verb-form rows to a pt-BR exception part and its sidecar, in place.

    *other* holds the words of the patch file. No row may repeat a word of either file.
    """
    rows = read_verb_forms(path)
    clash = sorted(w for w in rows if w in entries or w in other)
    if clash:
        raise SystemExit(f"the build already emits {len(clash)} words of {path.name}: {clash[:20]}")
    for word, (ipa, source, _) in rows.items():
        entries[word] = ipa
        meta["reasons"][word] = "irregular"
        meta["citations"][word] = source
    named = {word: pvf.SOURCE_RE.fullmatch(source)[1] for word, (_, source, _) in rows.items()}
    meta["verb_form_rows"] = {"count": len(rows), "classes": verb_form_classes(named.values()),
                              "rule": VERB_FORM_RULE, "rows": named}


def without_verb_forms(entries: dict[str, str], meta: dict) -> None:
    """Remove every verb-form row from a pt-BR exception part and its sidecar, in place."""
    for word in meta["verb_form_rows"]["rows"]:
        del entries[word]
        del meta["citations"][word]
        del meta["reasons"][word]
    del meta["verb_form_rows"]


#: The pt-BR exception rows of ``sources/pt-BR/strong_preterite.tsv``: the word, the reading, the source and the
#: verbs. Each row is a form of a strong preterite stem with the open stressed ⟨e⟩ that Cunha & Cintra pp. 84 and 87
#: give for the same tense with a written accent. ``scripts/strong_preterite_rows.py`` makes the file.
STRONG_PRETERITE_KEY = "strong_preterite_rows"
STRONG_PRETERITE_RULE = ('a row is a form of the pluperfect, the imperfect subjunctive or the future subjunctive of a verb '
                         'with a strong preterite stem (fiz-, tiv-, pud-, pus-, quis-, ...) and a written e in the ending; '
                         'the height is inferred from the accent that Cunha & Cintra p. 84 (rule 2.ª, devêssemos) and p. 87 '
                         '(rule 8.ª, pusésseis and quisésseis against devêreis and escrevêsseis) write on the same tense; '
                         'the reading is the o2i rules output with only the stressed e open; a form with a homograph, a '
                         'form in -emos and a form that the rules read open have no row')
STRONG_PRETERITE_CITATION = "Cunha & Cintra pp. 84 and 87"


def read_strong_preterite(path: Path) -> dict[str, tuple[str, str, str]]:
    """The rows of the strong-preterite input as ``{word: (reading, source, verbs)}``."""
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    bad = [r[0] for r in rows if len(r) != 4]
    if bad:
        raise SystemExit(f"{path}: a row does not have four fields: {bad[:10]}")
    words = [r[0] for r in rows]
    if len(set(words)) != len(words):
        raise SystemExit(f"{path} lists a word twice: {sorted(w for w, n in Counter(words).items() if n > 1)}")
    for word, ipa, source, verbs in rows:
        problem = spr.row_problem("pt-BR", word, ipa, source, verbs)
        if problem:
            raise SystemExit(f"{path}: the row of {word} is wrong: {problem}")
    return {word: (ipa, source, verbs) for word, ipa, source, verbs in rows}


def merge_strong_preterite(entries: dict[str, str], meta: dict, path: Path,
                           other: frozenset[str] = frozenset()) -> None:
    """Add the strong-preterite rows to a pt-BR exception part and its sidecar, in place."""
    rows = read_strong_preterite(path)
    clash = sorted(w for w in rows if w in entries or w in other)
    if clash:
        raise SystemExit(f"the build already emits {len(clash)} words of {path.name}: {clash[:20]}")
    for word, (ipa, source, _) in rows.items():
        entries[word] = ipa
        meta["reasons"][word] = "irregular"
        meta["citations"][word] = source
    meta[STRONG_PRETERITE_KEY] = {"count": len(rows), "rule": STRONG_PRETERITE_RULE,
                                  "rows": {word: source for word, (_, source, _) in rows.items()}}


def without_strong_preterite(entries: dict[str, str], meta: dict) -> None:
    """Remove every strong-preterite row from a pt-BR exception part and its sidecar, in place."""
    for word in meta[STRONG_PRETERITE_KEY]["rows"]:
        del entries[word]
        del meta["citations"][word]
        del meta["reasons"][word]
    del meta[STRONG_PRETERITE_KEY]


#: The pt-BR exception rows of ``sources/pt-BR/infopedia_assumed.tsv``: a stressed ⟨e⟩ or ⟨o⟩ that Infopédia reads open
#: for pt-PT, and that no Brazilian source contradicts. The reading is an assumption, not a Brazilian citation.
#: The user wrote to the portuguese-nlp session: «if only find a citation to a pt lect, it may still be reasonable to assume it for
#: the others unless something contradicts it». The class has its own file, so that a count, a prune or a withdrawal
#: names all its rows.
ASSUMED_KEY = "infopedia_assumed_rows"
ASSUMED_CITATION = "Cunha & Cintra p. 40; " + pia.SOURCE
ASSUMED_RULE = ('a row is an unaccented stressed e or o that every Infopédia pt-PT reading reads open and that the pt-BR '
                'rules read close; the reading is the rules output with only that vowel open; WikiPron pt-BR, NILC, '
                'Michaelis and pt.wiktionary (Brazil) never read it close, and the homograph guard passes; the reading '
                'is an assumption for pt-BR, not a Brazilian citation; a row never replaces a row of another class, '
                'and it leaves the file when a Brazilian source reads the word close (the build skips such a word)')


def read_assumed(path: Path) -> dict[str, str]:
    """The rows of the assumed input as ``{word: reading}``."""
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    bad = [r[0] for r in rows if len(r) != 3]
    if bad:
        raise SystemExit(f"{path}: a row does not have three fields: {bad[:10]}")
    words = [r[0] for r in rows]
    if len(set(words)) != len(words):
        raise SystemExit(f"{path} lists a word twice: {sorted(w for w, n in Counter(words).items() if n > 1)}")
    for word, ipa, source in rows:
        if source != pia.SOURCE or ipa != pia.assumed_reading(word):
            raise SystemExit(f"{path}: the row of {word} is not the rules reading with the open vowel, "
                             f"with the source {pia.SOURCE!r}")
    return {word: ipa for word, ipa, _ in rows}


def merge_assumed(entries: dict[str, str], meta: dict, path: Path, other: frozenset[str] = frozenset()) -> None:
    """Add the assumed rows to a pt-BR exception part and its sidecar, in place.

    A word that another row or the patch file holds keeps that row: a Brazilian source wins over the assumption."""
    rows = read_assumed(path)
    kept = {word: ipa for word, ipa in rows.items() if word not in entries and word not in other}
    for word, ipa in kept.items():
        entries[word] = ipa
        meta["reasons"][word] = "irregular"
        meta["citations"][word] = ASSUMED_CITATION
    meta[ASSUMED_KEY] = {"count": len(kept), "superseded": len(rows) - len(kept), "rule": ASSUMED_RULE,
                         "source": pia.SOURCE, "rows": {word: pia.SOURCE for word in kept}}


def without_assumed(entries: dict[str, str], meta: dict) -> None:
    """Remove every assumed row from a pt-BR exception part and its sidecar, in place."""
    for word in meta[ASSUMED_KEY]["rows"]:
        del entries[word]
        del meta["citations"][word]
        del meta["reasons"][word]
    del meta[ASSUMED_KEY]


#: The classes of pt-BR input rows, in the order that the build merges them: the file of the class, the sidecar key of
#: its rows, its merge, its removal and its option. A cited row of an earlier class beats a row of a later one.
ROW_CLASSES = {
    "open_vowels": ("open_vowel_rows", merge_open_vowels, without_open_vowels, "--open-vowels"),
    "verb_forms": ("verb_form_rows", merge_verb_forms, without_verb_forms, "--verb-forms"),
    "strong_preterite": (STRONG_PRETERITE_KEY, merge_strong_preterite, without_strong_preterite, "--strong-preterite"),
    "infopedia_assumed": (ASSUMED_KEY, merge_assumed, without_assumed, "--infopedia-assumed"),
}
ROW_FILES = {"open_vowels": "open_vowels.tsv", "verb_forms": "verb_forms.tsv", "strong_preterite": "strong_preterite.tsv",
             "infopedia_assumed": "infopedia_assumed.tsv"}


def rewrite_pt_br_rows(out_dir: Path, patch_dir: Path, paths: dict[str, Path]) -> None:
    """Rebuild the packaged pt-BR exception file from its own base rows and the input *paths* of some classes.

    Each class that the build merges after the first named class is removed and merged again, from its
    committed file when *paths* does not name it. Both sidecars carry the build command."""
    entries = dict(line.split("\t") for line in (out_dir / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((out_dir / "nilc.meta.json").read_text(encoding="utf-8"))
    patch_meta = json.loads((patch_dir / "nilc.meta.json").read_text(encoding="utf-8"))
    patch_entries = dict(line.split("\t") for line in (patch_dir / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    order = list(ROW_CLASSES)
    redo = order[min(order.index(name) for name in paths):]
    done = [name for name in redo if ROW_CLASSES[name][0] in meta or name in paths]
    for name in reversed(done):
        if ROW_CLASSES[name][0] in meta:
            ROW_CLASSES[name][2](entries, meta)
    for name in done:
        merge = ROW_CLASSES[name][1]
        merge(entries, meta, paths.get(name, ROOT / "sources" / "pt-BR" / ROW_FILES[name]), frozenset(patch_entries))
    patch_command = patch_meta["build_command"]
    for name, path in paths.items():
        flag = f"{ROW_CLASSES[name][3]} {path.name}"
        for m in (meta, patch_meta):
            if flag not in m["build_command"]:
                m["build_command"] = (m["build_command"].replace("--loanwords", f"{flag} --loanwords")
                                      if "--loanwords" in m["build_command"] else f"{m['build_command']} {flag}")
    lb.write_lexicon(out_dir, "nilc", entries, meta)
    if patch_meta["build_command"] != patch_command:
        lb.write_lexicon(patch_dir, "nilc", patch_entries, patch_meta)


#: The pt-PT exception rows of ``sources/pt-PT/infopedia_rows.tsv``: the word,
#: the reading, the source and the Infopédia URL of the word, or of the
#: singular for a plural. The source names the class of the row.
PT_PT_ROW_URL = "https://www.infopedia.pt/dicionarios/lingua-portuguesa/"
PT_PT_ROW_CITATION = "Cunha & Cintra p. 40; Infopédia gives the reading"
PT_PT_ROW_RULE = ('a row with the source "stressed mid vowel: Infopédia" is the o2i rules output with only '
                  'the stressed e or o set to the height that Infopédia prints, and stays; a row whose '
                  'source ends in "rule pending in orthography2ipa" leaves when a release of orthography2ipa '
                  'reads the word right (scripts/prune_check.py): "regular plural of <word>" is the regular '
                  'plural of an Infopédia headword with a close stressed vowel, and the plural takes that '
                  'height; "value of x" holds the phones of the x and the vowel before it; "initial ex" '
                  'holds the [i] of an initial ex; "close stressed o" is a noun that Cunha & Cintra p. 198 '
                  'list as keeping the close [o], or its plural, and stays')


def regular_plural(singular: str) -> str:
    if singular.endswith("ês"):
        return singular[:-2] + "eses"
    return singular + ("es" if singular[-1] in "rz" else "s")


def read_pt_pt_rows(path: Path) -> dict[str, tuple[str, str, str]]:
    """The rows of the pt-PT input as ``{word: (reading, source, url)}``.

    A plural row names its singular in the source, takes the URL of the
    singular, and is that singular in its regular plural.
    """
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    bad = [r[0] for r in rows if len(r) != 4]
    if bad:
        raise SystemExit(f"{path}: a row does not have four fields: {bad[:10]}")
    words = [r[0] for r in rows]
    if len(set(words)) != len(words):
        raise SystemExit(f"{path} lists a word twice: "
                         f"{sorted(w for w, n in Counter(words).items() if n > 1)}")
    for word, _, source, url in rows:
        try:
            lb.pt_pt_row_class(source)
        except ValueError:
            raise SystemExit(f"{path}: the row of {word} has the source {source!r}") from None
        if source == lb.PT_PT_CLOSE_O_SOURCE:
            if url != lb.PT_PT_CLOSE_O_URL or not ({word, word[:-1]} & lb.PT_PT_CLOSE_O_NOUNS):
                raise SystemExit(f"{path}: the row of {word} is not a noun or a plural from the list of p. 198")
            continue
        plural = lb.PT_PT_PLURAL.fullmatch(source)
        singular = plural.group(1) if plural else word
        if (url != PT_PT_ROW_URL + singular or (plural and word != regular_plural(singular))):
            raise SystemExit(f"{path}: the URL or the singular of the row of {word} does not fit its source")
    return {word: (ipa, source, url) for word, ipa, source, url in rows}


def merge_pt_pt_rows(entries: dict[str, str], meta: dict, path: Path,
                     other: frozenset[str] = frozenset()) -> None:
    """Add the pt-PT input rows to the exception part and its sidecar, in place.

    *other* holds the words of the patch file. No row may repeat a word of either file.
    """
    rows = read_pt_pt_rows(path)
    clash = sorted(w for w in rows if w in entries or w in other)
    if clash:
        raise SystemExit(f"the build already emits {len(clash)} words of {path.name}: {clash[:20]}")
    for word, (ipa, source, url) in rows.items():
        entries[word] = ipa
        meta["reasons"][word] = "irregular"
        meta["citations"][word] = (f"{PT_PT_ROW_CITATION} ({url})" if source == lb.PT_PT_HEIGHT_SOURCE
                                   else f"{source} ({url})")
    meta["infopedia_rows"] = {
        "count": len(rows),
        "classes": dict(Counter(lb.pt_pt_row_class(s) for _, s, _ in rows.values())),
        "rule": PT_PT_ROW_RULE,
        "rows": {word: source for word, (_, source, _) in rows.items()}}
    flag = f"--pt-pt-rows {path.name}"
    if flag not in meta["build_command"]:
        meta["build_command"] += f" {flag}"


def without_pt_pt_rows(entries: dict[str, str], meta: dict) -> None:
    """Remove every pt-PT input row from the exception part and its sidecar, in place."""
    for word in meta["infopedia_rows"]["rows"]:
        del entries[word]
        del meta["citations"][word]
        del meta["reasons"][word]
    del meta["infopedia_rows"]


def read_pt_pt_removed(path: Path) -> dict[str, str]:
    """The pt-PT removal list as ``{word: reason}``: a header line, then ``word<TAB>reason`` rows."""
    rows = [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines()[1:]]
    bad = [r[0] for r in rows if len(r) != 2 or not r[1].strip()]
    if bad:
        raise SystemExit(f"{path}: a row does not have a word and a reason: {bad[:10]}")
    words = [r[0] for r in rows]
    if len(set(words)) != len(words):
        raise SystemExit(f"{path} lists a word twice")
    return dict(rows)


def remove_pt_pt_rows(entries: dict[str, str], meta: dict, path: Path) -> None:
    """Remove the words of the removal list from the exception part and its sidecar, in place.

    A word that the part does not hold is skipped, so a second run changes nothing.
    No removed word may be a row of the pt-PT input file.
    """
    removed = read_pt_pt_removed(path)
    clash = sorted(set(removed) & set(meta.get("infopedia_rows", {}).get("rows", ())))
    if clash:
        raise SystemExit(f"{path} removes rows of the pt-PT input file: {clash}")
    for word in removed:
        if entries.pop(word, None) is not None:
            for field in ("citations", "reasons", "lexical_classes"):
                del meta[field][word]
    meta["removed_rows"] = removed
    flag = f"--pt-pt-removed {path.name}"
    if flag not in meta["build_command"]:
        meta["build_command"] += f" {flag}"


def rewrite_pt_pt_removed(out_dir: Path, path: Path) -> None:
    """Apply the pt-PT removal list to the packaged exception file."""
    tsv = out_dir / "infopedia.tsv"
    entries = dict(line.split("\t") for line in tsv.read_text(encoding="utf-8").splitlines())
    meta = json.loads((out_dir / "infopedia.meta.json").read_text(encoding="utf-8"))
    remove_pt_pt_rows(entries, meta, path)
    lb.write_lexicon(out_dir, "infopedia", entries, meta)


def rewrite_pt_pt_rows(out_dir: Path, patch_dir: Path, path: Path) -> None:
    """Rebuild the packaged pt-PT exception file from its own base rows and the input."""
    tsv = out_dir / "infopedia.tsv"
    entries = dict(line.split("\t") for line in tsv.read_text(encoding="utf-8").splitlines())
    meta = json.loads((out_dir / "infopedia.meta.json").read_text(encoding="utf-8"))
    patched = frozenset(line.split("\t")[0] for line in
                        (patch_dir / "infopedia.tsv").read_text(encoding="utf-8").splitlines())
    if "infopedia_rows" in meta:
        without_pt_pt_rows(entries, meta)
    merge_pt_pt_rows(entries, meta, path, patched)
    lb.write_lexicon(out_dir, "infopedia", entries, meta)


LOANWORD_WIKTIONARY = "en.wiktionary revision "
LOANWORD_DECISION = "maintainer decision"
LOANWORD_PLURAL = "regular plural of "


LOANWORD_URL = "https://en.wiktionary.org/w/index.php?title={word}&oldid={revision}"


#: The country-name rows of ``sources/shared/country_names.tsv``: the word, the
#: pt-PT reading, the pt-BR reading, the source and a reference. An empty reading
#: leaves that lect to the rules. The source is ``maintainer decision`` (the
#: reference names the role of the decider) or a cited source in COUNTRY_SOURCES.
COUNTRY_SOURCES = ("maintainer decision", "Código de Redação", "EU Interinstitutional Style Guide")
COUNTRY_DATASET = {"pt-PT": "infopedia", "pt-BR": "nilc"}
COUNTRY_COLUMN = {"pt-PT": 1, "pt-BR": 2}


def read_country_names(path: Path, code: str) -> dict[str, tuple[str, str, str]]:
    """The rows of the country list that hold a reading for *code*, as ``{word: (reading, source, reference)}``."""
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        fields = line.split("\t")
        if len(fields) != 5 or fields[3] not in COUNTRY_SOURCES or not fields[4].strip():
            raise SystemExit(f"{path}: the row {line!r} needs five fields, a source of {COUNTRY_SOURCES} "
                             "and a reference")
        if not fields[0] or not (fields[1] or fields[2]):
            raise SystemExit(f"{path}: the row {line!r} needs a word and a reading")
        bad = [r for r in fields[1:3] if r and not is_ipa_string(r)]
        if bad:
            raise SystemExit(f"{path}: the row of {fields[0]} has a reading that is not an IPA string: {bad}")
        if fields[0] in rows:
            raise SystemExit(f"{path} lists a word twice: {fields[0]}")
        rows[fields[0]] = fields
    return {w: (f[COUNTRY_COLUMN[code]], f[3], f[4]) for w, f in rows.items() if f[COUNTRY_COLUMN[code]]}


def without_country_names(entries: dict[str, str], meta: dict) -> None:
    """Remove the country rows from an exception part and its sidecar, in place."""
    for word in meta.pop("country_rows", {"rows": {}})["rows"]:
        del entries[word]
        del meta["citations"][word]
        del meta["reasons"][word]


def merge_country_names(entries: dict[str, str], meta: dict, path: Path, code: str,
                        other: frozenset[str] = frozenset()) -> None:
    """Add the country rows of *code* to its exception part and its sidecar, in place."""
    rows = read_country_names(path, code)
    if not rows:
        return
    clash = sorted(w for w in rows if w in entries or w in other)
    if clash:
        raise SystemExit(f"the build already emits {len(clash)} words of {path.name}: {clash[:20]}")
    for word, (ipa, source, reference) in rows.items():
        entries[word] = ipa
        meta["reasons"][word] = "irregular"
        meta["citations"][word] = f"{source} ({reference})"
    meta["country_rows"] = {"count": len(rows), "rows": {w: f"{s}: {r}" for w, (_, s, r) in rows.items()}}
    flag = f"--country-names {path.name}"
    if flag not in meta["build_command"]:
        meta["build_command"] += f" {flag}"


def rewrite_country_names(out_root: Path, path: Path) -> None:
    """Redo the country rows in the packaged exception files of both lects."""
    for code, dataset in COUNTRY_DATASET.items():
        out_dir, patch_dir = out_root / code, out_root / PATCH_DIR / code
        read = lambda d: [l.split("\t") for l in (d / f"{dataset}.tsv").read_text(encoding="utf-8").splitlines()]
        entries = {w: i for w, i in read(out_dir)}
        meta = json.loads((out_dir / f"{dataset}.meta.json").read_text(encoding="utf-8"))
        without_country_names(entries, meta)
        merge_country_names(entries, meta, path, code, frozenset(w for w, _ in read(patch_dir)))
        lb.write_lexicon(out_dir, dataset, entries, meta)


def read_loanwords(path: Path) -> dict[str, tuple[str, str, str, str]]:
    """The rows of the loanword input as ``{word: (reading, source, url, printed)}``.

    A row's source is an en.wiktionary revision, with the URL of that word and
    revision and the printed string, or ``maintainer decision``, or ``regular
    plural of <word>``. A plural row is the row of its singular with ``s``
    added to the word and to the reading. Empty trailing fields may be absent.
    """
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        fields = line.split("\t")
        if len(fields) > 5:
            raise SystemExit(f"{path}: the row of {fields[0]} has {len(fields)} fields, not 5")
        word, ipa, source, url, printed = fields + [""] * (5 - len(fields))
        if word in rows:
            raise SystemExit(f"{path} lists a word twice: {word}")
        rows[word] = (ipa, source, url, printed)
    for word, (ipa, source, url, printed) in rows.items():
        revision = source.removeprefix(LOANWORD_WIKTIONARY)
        singular = source.removeprefix(LOANWORD_PLURAL)
        if source == LOANWORD_DECISION:
            valid = not url and not printed
        elif source.startswith(LOANWORD_PLURAL):
            base = rows.get(singular)
            valid = (word == singular + "s" and base is not None
                     and not base[1].startswith(LOANWORD_PLURAL)
                     and (ipa, url, printed) == (base[0] + "s", base[2], base[3]))
        else:
            valid = (source.startswith(LOANWORD_WIKTIONARY) and bool(printed)
                     and url == LOANWORD_URL.format(word=word, revision=revision))
        if not valid:
            raise SystemExit(f"{path}: the row of {word} has no valid source: {source!r}")
    return rows


def merge_loanwords(entries: dict[str, str], meta: dict, path: Path,
                    other: frozenset[str] = frozenset(),
                    pruned: frozenset[str] = frozenset()) -> None:
    """Add the loanword rows to a pt-BR patch part and its sidecar, in place.

    *other* holds the words of the exception file, which no row may repeat.
    *pruned* holds the words that the prune check removed, because the rules
    now read them right. The merge skips each of them and names it. The merge
    drops the secondary stress mark [ˌ], which the rules never write inside
    one word.
    """
    all_rows = read_loanwords(path)
    for word in sorted(pruned & all_rows.keys()):
        print(f"loanword row skipped: {word} is in loanword_rows.pruned; "
              f"restore it with --restore-loanword {word}")
    rows = {w: row for w, row in all_rows.items() if w not in pruned}
    clash = sorted(w for w in rows if w in entries or w in other)
    if clash:
        raise SystemExit(f"the build already emits {len(clash)} loanwords: {clash[:10]}")
    for word, (ipa, source, _, printed) in rows.items():
        entries[word] = ipa.replace("ˌ", "")
        gap = ek.loan_lead("pt-BR", word, source)
        meta["gaps"][word] = f"{gap}; it prints {printed}" if printed else gap
        meta["reasons"][word] = ek.pt_reason("pt-BR", word, "unclassified", "patch")
    meta["loanword_rows"] = {
        "count": len(rows), "rule": LOANWORD_RULE,
        "rows": {word: {"source": source, "url": url, "printed": printed}
                 for word, (_, source, url, printed) in rows.items()}}
    if pruned:
        meta["loanword_rows"]["pruned"] = sorted(pruned)


def without_loanwords(entries: dict[str, str], meta: dict) -> None:
    """Remove every loanword row from a pt-BR patch part and its sidecar, in place."""
    for word in meta["loanword_rows"]["rows"]:
        del entries[word]
        del meta["gaps"][word]
        del meta["reasons"][word]
    del meta["loanword_rows"]


def pruned_loanwords(patch_dir: Path, restore: Iterable[str] = ()) -> frozenset[str]:
    """The words that the prune check removed from the packaged pt-BR patch file,
    less the words in *restore*. Both the merge and the full build read it."""
    meta_file = patch_dir / "nilc.meta.json"
    if not meta_file.exists():
        return frozenset()
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    return frozenset(meta.get("loanword_rows", {}).get("pruned", ())) - frozenset(restore)


def rewrite_loanwords(patch_dir: Path, exception_dir: Path, path: Path,
                      restore: Iterable[str] = ()) -> None:
    """Rebuild the packaged pt-BR patch file from its own base rows and the input.

    Both sidecars carry the build command, because one build writes both files.
    """
    tsv = patch_dir / "nilc.tsv"
    entries = dict(line.split("\t") for line in tsv.read_text(encoding="utf-8").splitlines())
    meta = json.loads((patch_dir / "nilc.meta.json").read_text(encoding="utf-8"))
    exceptions = dict(line.split("\t") for line in
                      (exception_dir / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    exception_meta = json.loads((exception_dir / "nilc.meta.json").read_text(encoding="utf-8"))
    pruned = pruned_loanwords(patch_dir, restore)
    if "loanword_rows" in meta:
        without_loanwords(entries, meta)
    merge_loanwords(entries, meta, path, frozenset(exceptions), pruned)
    flag = f"--loanwords {path.name}"
    for m in (meta, exception_meta):
        if flag not in m["build_command"]:
            m["build_command"] += f" {flag}"
    lb.write_lexicon(patch_dir, "nilc", entries, meta)
    lb.write_lexicon(exception_dir, "nilc", exceptions, exception_meta)


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_agreement(code: str, inputs: dict[str, Path]) -> dict[str, list[str]] | None:
    """word -> the readings of the second source of *code*, or ``None`` when
    the code has none. The file must be the pinned one."""
    if code not in AGREEMENT_SOURCES:
        return None
    source, arg = AGREEMENT_SOURCES[code]
    path = inputs.get(arg)
    if path is None:
        raise SystemExit(f"{code} needs --{arg}, the {source['name']} file at {source['url']}")
    if sha256_of(path) != source["sha256"]:
        raise SystemExit(f"{path} is not {source['url']} (sha256 differs)")
    return lb.britfone_readings(path.read_text(encoding="utf-8"))

#: The tier of a gold that no board dataset holds: dataset -> tier.
OFF_BOARD_TIERS = {"nilc": "expert-human"}


def gold_url(bench, dataset: str, code: str) -> str:
    if dataset == "nilc":
        return NILC_URL
    if dataset == "wikipron" and code in WIKIPRON_SHA256:
        return ("https://raw.githubusercontent.com/CUNY-CL/wikipron/"
                f"{WIKIPRON_COMMIT}/data/scrape/tsv/{bench._WIKIPRON_FILES[code]}")
    if dataset == "wikipron":
        return bench._WIKIPRON_BASE + bench._WIKIPRON_FILES[code]
    return bench._PT_UNIFIED_URL


#: Words listed per lead in the report; ``--held-out`` lists every word.
LEAD_EXAMPLES = 5


def held_out_rows(leads: list[lb.Lead]) -> list[str]:
    """One ``word<TAB>pattern<TAB>position<TAB>engine<TAB>gold`` row per held-out
    word, naming the largest lead that holds it."""
    first: dict[str, lb.Lead] = {}
    for lead in leads:                      # largest first
        for word in lead.words:
            first.setdefault(word, lead)
    return [f"{w}\t{l.pattern}\t{l.position}\t{l.engine}\t{l.gold}"
            for w, l in sorted(first.items())]


def prefix_seam(word: str) -> int | None:
    """The index of the vowel, counted from 0, that a live prefix seam of
    *word* stands before, or ``None``.

    ``silabificador.morphology`` keeps the prefix + stem morphemes that
    speakers still feel (sub + locar), and leaves out the words whose prefix is
    dead (sublime). Only a seam before a consonant can split an onset cluster.
    """
    word = word.lower()
    units = silabificador_graphemes.tokenize(word)
    offsets = [sum(len(u) for u in units[:i]) for i in silabificador_morphology.boundaries(word, units)]
    seams = [o for o in offsets if word[o] not in lb.VOWEL_LETTERS]
    if not seams:
        return None
    ends = list(itertools.accumulate(len(s) for s in silabificador.syllabify(word)))
    return sum(1 for e in ends if e <= min(seams))


def place_stress_marks(kept: list[lb.Candidate]) -> tuple[dict[str, str], Counter, list[str]]:
    """The entry of each word of *kept*, with its stress mark before the onset
    of the stressed syllable (``lexicon_build.onset_stress``), the count of the
    entries whose mark ``moved``, stood there already (``same``), stays because
    the move would cross a prefix seam (``seam``), or stays because the reading
    has no single primary mark (``kept``), and the words of ``seam``."""
    entries: dict[str, str] = {}
    counts = Counter()
    seam_words: list[str] = []
    for c in kept:
        placed = lb.onset_stress(c.ipa)
        if placed is not None and placed != c.ipa and lb.onset_stress(c.ipa, prefix_seam(c.headword)) is None:
            seam_words.append(c.word)
            placed = None
            counts["seam"] += 1
        else:
            counts["kept" if placed is None else "moved" if placed != c.ipa else "same"] += 1
        entries[c.word] = placed or c.ipa
    return entries, counts, seam_words


def entry_kinds(code: str, engine, entries: dict[str, str], reasons: dict[str, str],
                lexical: dict[str, str], headwords: frozenset[str],
                inputs: dict[str, Path],
                confirmation: dict[str, str]) -> dict[str, tuple[str, str]]:
    """word -> ``(kind, note)`` of each entry, by the rules of
    ``entry_kinds`` for *code*. *headwords* are the lexicon keys of the gold,
    and *confirmation* gives the ``CONFIRMATIONS`` basis of each entry."""
    if code == "pt-PT":
        return {w: ek.pt_pt_kind(w, engine.transcribe_word(w), ipa, lexical.get(w))
                for w, ipa in entries.items()}
    if code == "pt-BR":
        tenses = nilc_verb_tenses(inputs["nilc"])
        return {w: ek.pt_br_kind(w, engine.transcribe_word(w), ipa, tenses.get(w, frozenset()))
                for w, ipa in entries.items()}
    if code == "en-GB":
        return {w: ek.en_gb_kind(w, reasons[w], headwords, frozenset(entries),
                                 confirmation.get(w) != "single_reading")
                for w in entries}
    raise SystemExit(f"entry_kinds has no rules for {code}; an entry of it has no kind")


def build(code: str, dataset: str, cache: Path, min_lead: int, out_root: Path,
          command: str, held_out_file: Path | None = None,
          screened_file: Path | None = None, excluded_file: Path | None = None,
          inputs: dict[str, Path] | None = None,
          restore_loanwords: Iterable[str] = ()) -> dict:
    bench = o2i_harness.load_benchmark(cache)
    loader, licence, board_dataset, screen, to_norm, residual = SOURCES[dataset]
    inputs = inputs or {}
    tier = OFF_BOARD_TIERS.get(dataset) or bench.provenance_for(board_dataset, code)
    if tier not in ALLOWED_TIERS or not bench.can_gate_promotion(tier):
        raise SystemExit(f"{dataset}/{code} is on tier {tier!r}, which cannot supply entries")
    pairs, dropped = loader(bench, code, inputs)
    readings_excluded = Counter(reason for _, reason, _ in dropped)
    if dataset == "wikipron" and code in WIKIPRON_SHA256:
        gold_file = Path(bench.CACHE_DIR) / bench._WIKIPRON_FILES[code]
        if sha256_of(gold_file) != WIKIPRON_SHA256[code]:
            raise SystemExit(f"{gold_file} is not the file at {gold_url(bench, dataset, code)}; "
                             "fetch that file into the cache")
    references = read_agreement(code, inputs)

    golds: dict[str, list[str]] = {}
    for headword, gold in pairs:
        golds.setdefault(headword, []).append(gold)
    casings: dict[str, set[str]] = {}
    for headword in golds:
        casings.setdefault(lb.lexicon_key(headword), set()).add(headword)

    # An empty lexicon, not None: None reads the process-wide lexicon, and
    # the build must compare each gold reading with the rules alone.
    engine = orthography2ipa.G2P(code, expose_ambiguous_endings=False,
                                 pipeline=orthography2ipa.Pipeline(lexicon={}))
    spec = engine.spec
    inventory = phoneme_inventory(spec)
    extra = bench._prosody_marks(code)

    def norm(ipa: str) -> str:
        return bench.normalize(ipa, strip_stress=True, broad=True, extra_strip=extra)

    def outside(ipa: str) -> list[str]:
        return lb.outside_inventory(inventory_tokenize(ipa, spec), inventory)

    def usable(gold: str):
        for ipa in lb.storage_forms(gold, NOTATION_MARKS.get(code, lb.TIE_BARS)):
            if is_ipa_string(ipa) and not outside(ipa):
                return ipa
        return None

    def exclude(headword: str, reason: str, detail: str = "") -> None:
        excluded[reason] += 1
        dropped.append((headword, reason, detail))

    excluded = Counter()
    candidates: list[lb.Candidate] = []
    # The rules-wrong words whose reading the second source does not confirm.
    # They ship no entry, but they still count toward a lead: a lead is a
    # pattern of rule errors in the whole gold, not in the confirmed words only.
    unconfirmed: list[lb.Candidate] = []
    confirmation: dict[str, str] = {}
    right = 0
    for headword, readings in golds.items():
        word = lb.lexicon_key(headword)
        if not lb.WORD_RE.match(headword):
            exclude(headword, "not a single word")
            continue
        if len(casings[word]) > 1:
            exclude(headword, "two source headwords differ only in case")
            continue
        if word in spec.word_exceptions:
            # An entry would replace the cited row of the spec.
            exclude(headword, "the spec's word_exceptions hold the word")
            continue
        try:
            rules = engine.transcribe_word(headword)
        except Exception:
            rules = ""
        hyp = norm(rules)
        if not hyp:
            exclude(headword, "the engine gives no output")
            continue
        if to_norm is not None:
            readings = [to_norm(bench, headword, g, rules) for g in readings]
        normed = [norm(g) for g in readings]
        if any(bench.levenshtein(hyp, g) == 0 for g in normed):
            right += 1
            continue
        screened_out = False
        for outside_accent, accent_reason in ACCENT_SCREENS.get(code, ()):
            inside = [g for g in readings if not outside_accent(headword, g)]
            if not inside:
                exclude(headword, accent_reason, ", ".join(readings))
                screened_out = True
                break
            readings = inside
        if screened_out:
            continue
        placed = [g for g in readings if not lb.misplaced_stress(g)]
        if not placed:
            exclude(headword, "every reading has a stress mark inside an onset",
                    ", ".join(readings))
            continue
        if references is not None:
            name = AGREEMENT_SOURCES[code][0]["name"]
            if word in lb.HOMOGRAPHS.get(code, {}):
                exclude(headword, "a homograph with two readings by sense",
                        lb.HOMOGRAPHS[code][word])
                continue
            refs = references.get(word)
            if refs and any(lb.agrees(rules, r) for r in refs):
                exclude(headword, f"the rules give the {name} reading",
                        f"{rules} | {', '.join(placed)} | {name}: {', '.join(refs)}")
                continue
            if word not in references and len(golds[headword]) == 1:
                ipa = usable(placed[0])
                confirmation[word] = "single_reading"
            elif not refs or not any(lb.agrees(g, r) for r in refs for g in placed):
                if word not in references:
                    exclude(headword, f"several readings and {name} has no line for the word",
                            ", ".join(placed))
                elif not refs:
                    exclude(headword, f"{name} has only weak forms of the word",
                            ", ".join(placed))
                else:
                    exclude(headword, f"no reading agrees with {name}",
                            f"{', '.join(placed)} | {name}: {', '.join(refs)}")
                if (fallback := lb.first_usable(placed, usable)) is not None:
                    unconfirmed.append(lb.Candidate(headword, word, hyp, norm(fallback), fallback))
                continue
            else:
                ipa = lb.agreeing_reading(placed, refs, usable)
                confirmation[word] = "second_source"
        else:
            ipa = lb.first_usable(placed, usable)
        if ipa is None:
            exclude(headword, "no gold reading is IPA-only and inside the inventory",
                    ", ".join(f"{g} ({' '.join(outside(lb.storage_ipa(g))) or 'not IPA'})"
                              for g in placed))
            continue
        candidates.append(lb.Candidate(headword, word, hyp, norm(ipa), ipa))

    lexical: dict[str, str] = {}
    cited: dict[str, str] = {}
    if residual is not None:
        listed = spec_listed_words(engine)
        for c in candidates:
            found, rule = residual(bench, engine, c, listed, inputs)
            if rule is not None:
                cited[c.word] = rule
            elif found is not None:
                lexical[c.word] = found

    leads = lb.find_leads([c for c in candidates + unconfirmed if c.word not in lexical],
                          bench.align, min_lead)
    held = lb.held_out_words(leads)
    kept = [c for c in candidates if c.word not in held]
    screened: list[tuple[lb.Candidate, str, str, str]] = []
    if screen is not None:
        kept, screened = screen(bench, engine, code, kept, norm, inputs, lexical)
    entries, stress_onset, stress_seam = place_stress_marks(kept)
    reasons = {c.word: lb.reason_for(c.headword) for c in kept}
    used = set(reasons.values()) - {"unclassified"}
    meta = {
        "code": code,
        "source": dataset,
        "source_url": gold_url(bench, dataset, code),
        "tier": tier,
        "licence": licence,
        "build_command": command,
        "o2i_version": VERSION_STR,
        "stress": "source" if any(m in ipa for ipa in entries.values()
                                  for m in STRESS_MARKS) else "rules",
        "reasons": reasons,
        "reason_basis": {r: lb.REASON_BASIS[r] for r in sorted(used)},
    }
    if references is not None:
        source = AGREEMENT_SOURCES[code][0]
        meta["agreement_source"] = {k: source[k] for k in
                                    ("name", "version", "url", "sha256", "licence", "accent",
                                     "normalisation")}
        meta["confirmation"] = {w: confirmation[w] for w in entries}
        meta["confirmation_basis"] = dict(CONFIRMATIONS)
    if dataset == "wikipron" and code in WIKIPRON_SHA256:
        meta["source_sha256"] = WIKIPRON_SHA256[code]
    wiktionary_words = sorted(c.word for c, _, stage, _ in screened if stage == "mined")
    if wiktionary_words:
        meta["wiktionary_readings"] = wiktionary_words
    lexical_entries = {c.word: {"class": lexical[c.word], "second_source": sources}
                       for c, _, stage, sources in screened
                       if stage == "kept" and c.word in lexical}
    if lexical_entries:
        meta["lexical_classes"] = lexical_entries
    kinds = entry_kinds(code, engine, entries, reasons, lexical,
                        frozenset(lb.lexicon_key(h) for h in golds), inputs, confirmation)
    if code in ("pt-PT", "pt-BR"):
        meta["reasons"] = reasons = pt_reasons(code, reasons, kinds, inputs)
        meta["reason_basis"] = {r: lb.reason_basis(code, r)
                                for r in sorted(set(reasons.values()) - {"unclassified"})}
    files = {}
    for kind, (part, part_meta) in ek.split(entries, meta, kinds).items():
        out_dir = out_root / code if kind == "exception" else out_root / PATCH_DIR / code
        if kind == "exception" and "open_vowels" in inputs:
            merge_open_vowels(part, part_meta, inputs["open_vowels"],
                              frozenset(w for w in entries if kinds[w][0] == "patch"))
        if kind == "exception" and "verb_forms" in inputs:
            merge_verb_forms(part, part_meta, inputs["verb_forms"],
                             frozenset(w for w in entries if kinds[w][0] == "patch"))
        if kind == "exception" and "strong_preterite" in inputs:
            merge_strong_preterite(part, part_meta, inputs["strong_preterite"],
                                   frozenset(w for w in entries if kinds[w][0] == "patch"))
        if kind == "exception" and "infopedia_assumed" in inputs:
            merge_assumed(part, part_meta, inputs["infopedia_assumed"],
                          frozenset(w for w in entries if kinds[w][0] == "patch"))
        if kind == "exception" and "pt_pt_rows" in inputs:
            merge_pt_pt_rows(part, part_meta, inputs["pt_pt_rows"],
                             frozenset(w for w in entries if kinds[w][0] == "patch"))
        if kind == "exception" and "country_names" in inputs:
            merge_country_names(part, part_meta, inputs["country_names"], code,
                                frozenset(w for w in entries if kinds[w][0] == "patch"))
        if kind == "exception" and "pt_pt_removed" in inputs:
            remove_pt_pt_rows(part, part_meta, inputs["pt_pt_removed"])
        if kind == "patch" and "loanwords" in inputs:
            merge_loanwords(part, part_meta, inputs["loanwords"],
                            frozenset(w for w in entries if kinds[w][0] == "exception"),
                            pruned_loanwords(out_dir, restore_loanwords))
        files[kind] = lb.write_lexicon(out_dir, dataset, part, part_meta)
    if held_out_file is not None:
        held_out_file.write_text("\n".join(held_out_rows(leads)) + "\n", encoding="utf-8")
    if excluded_file is not None:
        excluded_file.write_text("word\treason\tdetail\n" + "".join(
            f"{word}\t{reason}\t{detail}\n" for word, reason, detail in sorted(dropped)),
            encoding="utf-8")
    if screened_file is not None:
        screened_file.write_text("word\tstage\treason\trules\treading\n" + "".join(
            f"{c.word}\t{stage}\t{why}\t{rules}\t{c.ipa}\n"
            for c, rules, stage, why in sorted(screened, key=lambda d: d[0].word)),
            encoding="utf-8")
    stages: dict[str, Counter] = {}
    for _, _, stage, why in screened:
        stages.setdefault(stage, Counter())[why] += 1
    return {
        "code": code,
        "dataset": dataset,
        "tier": tier,
        "licence": licence,
        "o2i_version": VERSION_STR,
        "harness_sha256": o2i_harness.harness_sha256(cache),
        "gold_rows": len(pairs),
        "gold_readings_excluded": dict(readings_excluded),
        "gold_headwords": len(golds),
        "rules_right": right,
        "excluded": dict(excluded),
        "rules_wrong_candidates": len(candidates),
        "lead_pool_unconfirmed": len(unconfirmed),
        "min_lead_size": min_lead,
        "leads": [{"pattern": l.pattern, "position": l.position, "engine": l.engine,
                   "gold": l.gold, "size": len(l.words), "examples": l.words[:LEAD_EXAMPLES]}
                  for l in leads],
        "lexical_words": lexical,
        "cited_rule_words": cited,
        "held_out_words": len(held),
        "screen": {stage: dict(reasons) for stage, reasons in stages.items()},
        "entries": len(entries),
        "stress_onset": dict(stress_onset),
        "stress_seam_words": stress_seam,
        "entries_per_reason": dict(Counter(reasons.values())),
        "entries_per_kind": dict(Counter(kind for kind, _ in kinds.values())),
        "files": {kind: [str(f.relative_to(ROOT)) if f.is_relative_to(ROOT) else str(f)
                         for f in pair] for kind, pair in files.items()},
    }


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("code")
    ap.add_argument("dataset", choices=sorted(SOURCES))
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--min-lead", type=int, default=10,
                    help="the smallest group of words that is a lead (default 10)")
    ap.add_argument("--out", type=Path, default=ROOT / "o2i_lexicons" / "data")
    ap.add_argument("--report", type=Path, help="write the build report here")
    ap.add_argument("--held-out", type=Path,
                    help="write each held-out word and its largest lead here")
    ap.add_argument("--excluded", type=Path,
                    help="write each reading and headword the build leaves out, and why, here")
    ap.add_argument("--screened", type=Path,
                    help="write each word that the source's screen tests, and its result, here")
    ap.add_argument("--nilc", type=Path, help="the NILC unitex_sample_transcribed.txt")
    ap.add_argument("--michaelis", type=Path, help="the michaelis-snapshot.jsonl of the Michaelis crawl")
    ap.add_argument("--homographs", type=Path, help="the heterophonic_homographs.csv of bifonia")
    ap.add_argument("--preao", type=Path,
                    help="a pt-PT word list in the spelling before AO90, one word per line")
    ap.add_argument("--open-vowels", type=Path, dest="open_vowels",
                    help="the sources/pt-BR/open_vowels.tsv of the pt-BR open-vowel rows")
    ap.add_argument("--loanwords", type=Path,
                    help="the sources/pt-BR/loanwords.tsv of the pt-BR loanword rows")
    ap.add_argument("--verb-forms", type=Path, dest="verb_forms",
                    help="the sources/pt-BR/verb_forms.tsv of the pt-BR stem-stressed verb forms")
    ap.add_argument("--strong-preterite", type=Path, dest="strong_preterite",
                    help="the sources/pt-BR/strong_preterite.tsv of the pt-BR strong-preterite forms")
    ap.add_argument("--infopedia-assumed", type=Path, dest="infopedia_assumed",
                    help="the sources/pt-BR/infopedia_assumed.tsv of the pt-BR rows that assume the Infopédia height")
    ap.add_argument("--pt-pt-rows", type=Path, dest="pt_pt_rows",
                    help="the sources/pt-PT/infopedia_rows.tsv of the pt-PT exception rows")
    ap.add_argument("--country-names", type=Path, dest="country_names",
                    help="the sources/shared/country_names.tsv of the country-name rows of both lects")
    ap.add_argument("--pt-pt-removed", type=Path, dest="pt_pt_removed",
                    help="the sources/pt-PT/removed_rows.tsv of the pt-PT words that get no exception row")
    ap.add_argument("--restore-loanword", action="append", default=[], metavar="WORD",
                    dest="restore_loanwords",
                    help="a loanword that the prune check removed: add its row again")
    ap.add_argument("--merge-only", action="store_true",
                    help="with --open-vowels, --verb-forms, --strong-preterite, --infopedia-assumed, --loanwords "
                         "--pt-pt-rows, --country-names or --pt-pt-removed: redo only that merge in the packaged files")
    ap.add_argument("--britfone", type=Path,
                    help="the britfone.main.3.0.1.csv of Britfone, the en-GB second source")
    args = ap.parse_args(argv)
    names = ("nilc", "michaelis", "homographs", "preao", "open_vowels", "verb_forms", "strong_preterite",
             "infopedia_assumed", "loanwords", "pt_pt_rows", "country_names", "pt_pt_removed", "britfone")
    if args.merge_only:
        classes = {name: getattr(args, name) for name in ROW_CLASSES if getattr(args, name)}
        if not (classes or args.loanwords or args.pt_pt_rows
                            or args.country_names or args.pt_pt_removed):
            ap.error("--merge-only needs --open-vowels, --verb-forms, --strong-preterite, --infopedia-assumed, "
                     "--loanwords, --pt-pt-rows, --country-names or --pt-pt-removed")
        if classes:
            rewrite_pt_br_rows(args.out / args.code, args.out / PATCH_DIR / args.code, classes)
        if args.pt_pt_rows:
            rewrite_pt_pt_rows(args.out / args.code, args.out / PATCH_DIR / args.code,
                               args.pt_pt_rows)
        if args.country_names:
            rewrite_country_names(args.out, args.country_names)
        if args.pt_pt_removed:
            rewrite_pt_pt_removed(args.out / args.code, args.pt_pt_removed)
        if args.loanwords:
            rewrite_loanwords(args.out / PATCH_DIR / args.code, args.out / args.code,
                              args.loanwords, args.restore_loanwords)
        return
    files = [arg for name in names if getattr(args, name)
             for arg in (f"--{name.replace('_', '-')}", getattr(args, name).name)]
    command = "python scripts/build_lexicon.py " + shlex.join(
        [args.code, args.dataset, "--min-lead", str(args.min_lead), *files])
    report = build(args.code, args.dataset, args.cache, args.min_lead, args.out, command,
                   args.held_out, args.screened, args.excluded,
                   {name: getattr(args, name) for name in names if getattr(args, name)},
                   args.restore_loanwords)
    text = json.dumps(report, ensure_ascii=False, indent=1)
    if args.report:
        args.report.write_text(text + "\n", encoding="utf-8")
    summary = {k: v for k, v in report.items() if k != "leads"}
    summary["leads"] = len(report["leads"])
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

"""A form starts with the reading of its word in the same variety, when the lexicon has both."""

import csv
import re
from pathlib import Path

import pytest
from orthography2ipa import packaged_lexicon

SOURCES = Path(__file__).parents[1] / "sources"


def _rows(code):
    with open(SOURCES / code / "word_rows.tsv", encoding="utf-8") as file:
        return {row["word"]: row for row in csv.DictReader(file, delimiter="\t", quoting=csv.QUOTE_NONE)}


def _sounds(ipa):
    """The reading without what an ending can change: stress, length, the kind of r, the voice of a consonant, the glide of ⟨w⟩ and ⟨i⟩."""
    return re.sub("[ˈː\u0325 ]", "", ipa).translate(str.maketrans("ɹvzdbɣɡχʋwj", "rfstpxkxuui"))


def _base(row):
    match = re.match(r"form of (.+?):|the reading of (\S+) with the ending", row["source"]) if row else None
    return match and (match[1] or match[2])


# The plural or the small form has another vowel or consonant than its word. INT: bevel bə.ˈvɛl and bevelen bə.ˈveː.lə, blad and bladen, dag and dagen, vat and vaten, schot and
# schoten; ⟨-or⟩ and ⟨-oren⟩ (professor proː.ˈfɛ.sɔr, professoren proː.fɛ.ˈsoː.rə); ⟨-age⟩ with [tʃ] at the end; ⟨-sje⟩ with [ʃ];
# oorlog ˈoːr.lɔx and oorlogen ˈoːr.loː.ɣə; lounge ˈlɑuntʃ has no voice at the end, and ⟨-en⟩ gives it back.
# ion iː.ˈjɔn and ionen (nl.wiktionary: 'jonə(n)), spion and spionen.
OTHER_END = re.compile("(bevelen|^ionen|spionen|schepen|aten|aden|agen|oren|schoten|yten|ges|sjes?|issen|its|oorlogen|^loungen)$")
# The label names a word that is no stem of the form, or a French pair with two stems.
OTHER_STEM = {
    "amerikanen", "anglicanen", "ampule", "barbaren", "chaperone", "dauphine", "doorweek", "doorzeef", "japanse", "mismaak", "mismakend",
    "mongolen", "mongooltje", "notitieboek", "overijl", "parkeerwacht", "pitch", "reverse", "servetten", "telefoonlijst", "universa", "viooltjes", "volmaak",
}


@pytest.mark.parametrize("code", ["nl-NL", "nl-BE"])
def test_a_form_starts_with_the_reading_of_its_word(code):
    rows, northern, readings = _rows(code), _rows("nl-NL"), packaged_lexicon(code)
    checked, wrong = 0, []
    for word, reading in readings.items():
        base = _base(rows.get(word)) or _base(northern.get(word))
        if base not in readings or word[:3] != base[:3] or OTHER_END.search(word) or word in OTHER_STEM:
            continue
        checked += 1
        if not _sounds(reading).startswith(re.sub("(ən|ə)$", "", _sounds(readings[base]))):
            wrong.append((word, reading, base, readings[base]))
    assert checked > 1000
    assert wrong == []


@pytest.mark.parametrize("code", ["nl-NL", "nl-BE"])
def test_a_plural_in_sen_keeps_the_s_or_z_of_its_word(code):
    """INT: analyse aː.naː.ˈliː.zə, coulisse kuː.ˈlɪ.sə. The comparison above does not see the voice of a consonant."""
    readings = packaged_lexicon(code)
    plurals = {word: (readings[word[:-1]], reading) for word, reading in readings.items() if word.endswith("sen") and readings.get(word[:-1], "").endswith(("sə", "zə"))}
    assert {"analysen", "coulissen"} <= set(plurals)
    assert {word: pair for word, pair in plurals.items() if pair[1][-3:] != pair[0][-2:] + "n"} == {}

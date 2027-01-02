"""Readings that a grammar or a dictionary gives, read with the packaged lexicon and fragments of each variety.

``spec_readings.tsv`` has one row for each reading: language code, word, IPA. Only the default files are used, not
the opt-in patches.
"""
from collections import defaultdict
from pathlib import Path

import pytest
from orthography2ipa import G2P, Pipeline
from orthography2ipa.lexicon import packaged_fragments, packaged_lexicon

READINGS = defaultdict(dict)
for line in (Path(__file__).parent / "spec_readings.tsv").read_text(encoding="utf-8").splitlines():
    code, word, ipa = line.split("\t")
    READINGS[code][word] = ipa


@pytest.mark.parametrize("code", sorted(READINGS))
def test_the_default_files_give_the_cited_readings(code):
    engine = G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))
    assert {word: engine.transcribe_word(word) for word in READINGS[code]} == READINGS[code]

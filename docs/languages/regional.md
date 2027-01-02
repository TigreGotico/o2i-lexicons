# Regional varieties

<!-- agent-hint
covers: the lexicons and the fragments that serve a regional o2i spec
source: `sources/*-x-*/word_rows.tsv`, `scripts/build_regional.py`, `o2i_lexicons/data/fragments/`
generated: no
verify: python -m pytest -q tests/test_fragments.py tests/test_word_rows.py tests/test_build_regional.py
see: `docs/data-format.md`, `docs/building.md`
-->

A regional o2i spec, such as `nl-BE` or `it-IT-x-roma`, inherits the rules of its parent spec. Three sources give it its words:

- The [fragment](../data-format.md#fragments) of the language gives the stress of words, the parts of compounds and the sounds of listed stems. The regional rules then give the other sounds. When a stem has another sound in a variety, the sound rule has one row for each group of codes (`langs`).
- The lexicon of the parent. `packaged_lexicon()` reads the parent rows for each spec with a `lexicon_base`, which is the `graphemes_base` by default.
- A regional lexicon, `o2i_lexicons/data/<code>/`. Its rows win over the rows of the parent.

A lexicon row holds the finished sounds of one variety, and no rule changes it. So a spec inherits the parent rows only when most of them are right for the variety. When the sounds differ too much, the spec sets `"lexicon_base": false`. `nl-BE` does this, because its ⟨ee oo⟩ are long vowels and those of `nl-NL` are diphthongs. Its regional lexicon then holds each word that the rules and the fragment do not read right.

```python
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

g2p = G2P("nl-BE", pipeline=Pipeline(lexicon=packaged_lexicon("nl-BE"),
                                     fragments=packaged_fragments("nl-BE")))
```

When the inherited reading of a word is right for the variety, the regional file has no row for the word.

A reading of a regional lexicon is the parent entry with the sounds of the variety. The rules of orthography2ipa made it from the cited reading of the parent, and no speaker of the variety checked it. So the tier is `machine-generated`, and a cited regional reading replaces such a row. A row with the citation "no dictionary supports this; the reading of orthography2ipa 11.12" keeps the reading of that release for a word that the rules of the variety read wrong. A row whose citation starts with "no dictionary supports this; changed" has a corrected reading.

The lexicons of Roma, Toscana, Umbria and Marche also have words with the open or close e and o of the region. The source is DìPIn (Canepari 2026), which marks the vowel of each region, and the citation gives the page. When DìPIn gives two vowels for a region, the row has the first one.

`scripts/build_regional.py` computes the lexicon of 25 varieties, and their rows hold the exceptions only. The other varieties keep each reading as a row, and `scripts/word_rows.py` merges them. The rows are in `sources/<code>/word_rows.tsv`. See [Build the regional varieties](../building.md#build-the-regional-varieties). The package has no patches for a regional code.

---
[← it-IT](it-IT.md) · [Home](../index.md) · [Building and pruning →](../building.md)

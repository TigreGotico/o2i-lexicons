# Regional varieties

<!-- agent-hint
covers: the lexicons and the fragments that serve a regional o2i spec
source: `sources/*-x-*/word_rows.tsv`, `o2i_lexicons/data/fragments/`
generated: no
verify: python -m pytest -q tests/test_fragments.py tests/test_word_rows.py
see: `docs/data-format.md`, `docs/building.md`
-->

A regional o2i spec, such as `nl-BE` or `it-IT-x-roma`, inherits the rules of its parent spec. It does not inherit the lexicon of the parent, because a lexicon entry holds the sounds of one variety. Two files give a regional spec its words:

- The [fragment](../data-format.md#fragments) of the language gives the stress of words and the parts of compounds. The regional rules then give the sounds.
- A regional lexicon, `o2i_lexicons/data/<code>/`, gives the words that the fragment does not repair: loans, names and words with a vowel that the spelling does not show.

```python
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

g2p = G2P("nl-BE", pipeline=Pipeline(lexicon=packaged_lexicon("nl-BE"),
                                     fragments=packaged_fragments("nl-BE")))
```

A row of a regional lexicon is the reading of the parent word with the sounds of the variety. orthography2ipa made it from the cited reading of the parent, and no speaker of the variety checked it. So the tier is `machine-generated`, and a cited regional reading replaces such a row.

The rows are in `sources/<code>/word_rows.tsv`, and `python scripts/word_rows.py <code>` merges them. The package has no patches for a regional code.

---
[← it-IT](it-IT.md) · [Home](../index.md) · [Building and pruning →](../building.md)

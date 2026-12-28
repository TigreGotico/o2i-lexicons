# en-US

<!-- agent-hint
covers: how the en-US lexicon is built from CMUdict for General American
source: `scripts/build_english_lexicon.py`, `scripts/en_notation.py`, `o2i_lexicons/data/patches/en-US/cmudict.meta.json`
generated: no
verify: python -m pytest -q tests/test_english_lexicon.py tests/test_packaged.py
see: `docs/languages/en-GB.md`, `docs/building.md`
-->

The `en-US` lexicon serves the o2i `en-US` spec, which models General American. Its file is `cmudict.tsv` in both kind directories. The patches hold all the entries. The exception file is empty, because CMUdict does not show which words are names. So a caller must ask for the patches:

```python
from orthography2ipa import G2P, Pipeline, packaged_lexicon

g2p = G2P("en-US", pipeline=Pipeline(lexicon=packaged_lexicon("en-US", patches=True)))
```

## Source

The readings come from the [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict), file `cmudict.dict`. Its license is BSD 2-Clause, and `LICENSE.cmudict` beside the files holds the text. The sidecar field `source_url` names the file at a fixed commit, and `source_sha256` gives its sha256. The build refuses any other file. The tier is `lexicon-derived`, the tier that the o2i benchmark gives this dataset.

## Notation

`scripts/en_notation.py` puts each ARPABET reading in the symbols of the spec.

| CMUdict | Entry |
| :--- | :--- |
| `AH0`, and `AH1` or `AH2` | [ə], and [ʌ] |
| `ER0`, and `ER1` or `ER2` | [ɚ], and [ɝ] |
| `IY` with stress, before an /r/ that no vowel follows | [ɪ], the vowel of beer [ˈbɪɹ] |
| `UW` with stress, in the same position | [ʊ], the vowel of cure [ˈkjʊɹ] |
| `IY`, `UW` in other positions | [i], [u], with no length mark |
| `OW` | [oʊ] |

The entry keeps the primary stress only. The stress mark stands before the longest onset that the o2i stress rules accept.

## Which words get an entry

The build reads each dictionary word that has letters only, with optional apostrophes. Names stay. The [en-GB page](en-GB.md#which-words-get-an-entry) states the selection, which is the same for both codes.

The comparison of a reading with the rules reads an unstressed [ɝ] and [əɹ] as [ɚ]. The spec declares [ɚ] for that sound, so this difference alone gives no entry.

## Known limits

- One source gives each reading. WikiPron checks only the words that it holds.
- An entry can differ from the rules only in a weak vowel ([ɪ] or [ə]), because the entry keeps the vowel of CMUdict.
- Some CMUdict entries have a typing error (*pigmented* with no [n]). `build_english_lexicon.TYPING_ERRORS` lists them, and they give no entry.
- CMUdict writes many surnames and abbreviations. The build keeps each one that the rules read otherwise.
- ipa-dict `en_US` is made from CMUdict. `measure.py` refuses both as a gold for this lexicon.
- A name that is written like a common word takes the reading of the dictionary word, because the lexicon has lowercase keys.

## Word rows

`sources/en-US/word_rows.tsv` holds words that CMUdict lacks or that a screen refuses: derived forms, names, and the usual reading of a homograph over the limit of the spec (`homograph_default`). The source of a row is a CMUdict or WikiPron entry, or the entry of the base word. A row that no dictionary supports says so. CMUdict is a machine-readable dictionary, not a printed one. Each row has the reading, a reason class and the source of the reading. `python scripts/word_rows.py en-US` merges the file into the exceptions, and [building](../building.md#merge-the-word-rows) describes the merge.

---
[← en-GB](en-GB.md) · [Home](../index.md) · [pt-BR →](pt-BR.md)

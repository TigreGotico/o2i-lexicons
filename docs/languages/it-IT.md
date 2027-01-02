# it-IT

<!-- agent-hint
covers: how the it-IT lexicon is built from the CLIPS lexicon and checked against WikiPron
source: `scripts/build_it_clips.py`, `scripts/it_notation.py`, `o2i_lexicons/data/it-IT/clips.meta.json`
generated: no
verify: python -m pytest -q tests/test_it_clips.py tests/test_packaged.py
see: `docs/kinds.md`, `docs/building.md`
-->

The `it-IT` lexicon serves the o2i `it-IT` spec. Its file is `clips.tsv`. The patch file is empty.

Italian spelling does not show the height of a stressed ⟨e o⟩, and it shows the stressed syllable only with a written accent. Canepari's *Dizionario di pronuncia italiana neutra* (DìPIn, 2026, §3.1, p. 79) states that the best method is to find each word in the dictionary. The lexicon does this.

## Sources

The readings come from the CLIPS lexicon, through the dataset [TigreGotico/clips-italian-lexicon-ipa](https://huggingface.co/datasets/TigreGotico/clips-italian-lexicon-ipa). Its license is CC BY-SA 4.0. The sidecar field `source_url` names the revision, and `source_sha256` gives the sha256 of the file.

The second source is [WikiPron](https://github.com/CUNY-CL/wikipron), file `ita_latn_broad.tsv`, CC BY-SA 4.0. The sidecar field `agreement_source` gives its sha256. WikiPron has no stress marks.

## What an entry takes from CLIPS

An entry is the reading of the o2i rules with these values from CLIPS:

| Value | Condition |
| :--- | :--- |
| the height of ⟨e o⟩ | always |
| the stressed vowel | always |
| a glide or a vowel for ⟨i u⟩ (periodo, riesco) | WikiPron agrees |
| [ts] or [dz] for ⟨z zz⟩ | WikiPron agrees |

All other sounds are those of the rules. CLIPS writes the Tuscan [s] between vowels (casa), and the spec states the Northern [z], so no entry differs from the rules in [s] and [z] only. The notation is that of the spec: a falling diphthong has a glide (mai [ˈmaj]), and the stress mark stands where the rules put it.

Each entry is an exception ([kinds](../kinds.md)). Its note is one citation for the whole file, under the key `*` of `citations`.

## Confirmation

| Value | Basis |
| :--- | :--- |
| `second_source` | a WikiPron reading has the same heights, glides and ⟨z⟩ values as the CLIPS reading |
| `single_reading` | WikiPron has no line for the word |
| `enclitic` | CLIPS lacks the form. It is a verb with a pronoun (guardami), and the pronoun does not move the stress |
| `truncated` | CLIPS lacks the form. It is a word that lost its final ⟨e⟩ (signor), and the stress stays |
| `word_row` | the row comes from `sources/it-IT/word_rows.tsv`, and its citation names its source |

WikiPron has no stress, so no second source checks the stressed syllable of an entry. For the same reason, a vowel letter ⟨i u⟩ after a vowel in WikiPron agrees with a glide and with a stressed vowel. In `confirmation`, the key `*` holds the value of each word that the map does not name.

## The word rows

`sources/it-IT/word_rows.tsv` holds words for which the build gives no reading or a wrong one: loans and names (computer), verb forms that CLIPS lacks, and words whose CLIPS reading has a stress that the other forms of the word contradict (dicevamo). [Merge the word rows](../building.md#merge-the-word-rows) describes the file.

## Words with no entry

- A word of the spec's `word_exceptions`, because an entry would replace the cited reading of the spec.
- A word that neither CLIPS nor the word rows hold. CLIPS has no line for many function words, such as ho and questo. It writes a final accent as an apostrophe (perche'), and the build does not read these rows.
- A word that the rules read right.
- A word with two CLIPS readings that differ in height, stress, glide or ⟨z⟩, such as botte, pesca, venti and ancora. When WikiPron agrees with exactly one of them (essere, metro), the word gets that reading.
- A word for which no WikiPron reading agrees with CLIPS.
- A word for which the sounds of CLIPS do not align with the sounds of the rules.

`sources/it-IT/withheld.tsv` lists the words whose CLIPS reading is wrong, with the reason: CLIPS stresses the stem in guardatelo and partecipato, and opens the vowel of mettere in permettermi. `sources/it-IT/excluded.tsv` lists each word that the build leaves out, with the reason. `sources/it-IT/spec_conflicts.tsv` lists each `word_exceptions` word of the spec that neither CLIPS nor WikiPron agrees with.

## Build

```bash
python scripts/build_it_clips.py --clips clips_it.tsv --wikipron ita_latn_broad.tsv --frequencies it.txt
python scripts/word_rows.py it-IT
```

`--clips` is the TSV file of the CLIPS dataset at the revision in `source_url`. `--wikipron` is the WikiPron file. `--frequencies` is a word list with one word at the start of each line. It gives only the names of the forms to derive, never a reading. To count the entries of the file:

```bash
python -c "import o2i_lexicons; print(len(o2i_lexicons.tsv_path('it-IT').read_text(encoding='utf-8').splitlines()))"
```

---
[← English names in Dutch](nl-english-names.md) · [Home](../index.md) · [Regional varieties →](regional.md)

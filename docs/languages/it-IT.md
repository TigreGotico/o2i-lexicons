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

WikiPron has no stress, so no second source checks the stressed syllable of an entry. For the same reason, a vowel letter ⟨i u⟩ after a vowel in WikiPron agrees with a glide and with a stressed vowel. In `confirmation`, the key `*` holds the value of each word that the map does not name.

## Words with no entry

- A word of the spec's `word_exceptions`, because the spec wins over a lexicon.
- A word that CLIPS does not hold. CLIPS has no line for many function words, such as ho and questo. It writes a final accent as an apostrophe (perche'), and the build does not read these rows.
- A word that the rules read right.
- A word with two CLIPS readings that differ in height, stress, glide or ⟨z⟩, such as botte, pesca, venti and ancora. The exception is a word that `sources/it-IT/single_readings.txt` names: WikiPron agrees with one reading only, and the other reading is not a common word (essere).
- A word for which no WikiPron reading agrees with CLIPS.
- A word for which the sounds of CLIPS do not align with the sounds of the rules.

`sources/it-IT/excluded.tsv` lists each word that the build leaves out, with the reason. `sources/it-IT/spec_conflicts.tsv` lists each `word_exceptions` word of the spec that neither CLIPS nor WikiPron agrees with.

## Build

```bash
python scripts/build_it_clips.py --clips clips_it.tsv --wikipron ita_latn_broad.tsv
```

`--clips` is the TSV file of the CLIPS dataset at the revision in `source_url`. `--wikipron` is the WikiPron file. To count the entries of the file:

```bash
python -c "import o2i_lexicons; print(len(o2i_lexicons.tsv_path('it-IT').read_text(encoding='utf-8').splitlines()))"
```

---
[← nl-NL](nl-NL.md) · [Home](../index.md) · [Building and pruning →](../building.md)

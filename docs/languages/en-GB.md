# en-GB

<!-- agent-hint
covers: how the en-GB lexicon is built from Britfone and the WikiPron rows
source: `scripts/build_english_lexicon.py`, `scripts/en_notation.py`, `o2i_lexicons/data/patches/en-GB/britfone.meta.json`
generated: no
verify: python -m pytest -q tests/test_english_lexicon.py tests/test_lexicon_build.py tests/test_packaged.py
see: `docs/languages/en-US.md`, `docs/building.md`, `docs/leads.md`
-->

The `en-GB` lexicon serves the o2i `en-GB` spec, which models Received Pronunciation (RP). Its file is `britfone.tsv` in both kind directories. The patches hold almost all the entries, so a caller must ask for them:

```python
from orthography2ipa import G2P, Pipeline, packaged_lexicon

g2p = G2P("en-GB", pipeline=Pipeline(lexicon=packaged_lexicon("en-GB", patches=True)))
```

## Sources

[Britfone](https://github.com/JoseLlarena/Britfone) 3.0.1, file `britfone.main.3.0.1.csv`, gives the reading of each word that it holds. Its README calls it a "British English (RP/Standard Southern British) pronunciation dictionary", and its license is MIT. The sidecar field `source_url` names the file at a fixed commit, and `source_sha256` gives its sha256. The build refuses any other file. The tier is `lexicon-derived`.

[WikiPron](https://github.com/CUNY-CL/wikipron), file `eng_latn_uk_broad.tsv`, gives the words that Britfone does not hold. WikiPron collects the British English pronunciations of [Wiktionary](https://en.wiktionary.org/). The data is crowd-written and its license is CC BY-SA 4.0. The sidecar field `wikipron_rows` names the file, its sha256 and each word that comes from it.

The merged files take CC BY-SA 4.0. `LICENSE.britfone` and `LICENSE.wiktionary` beside them hold both notices.

## Notation

`scripts/en_notation.py` puts each Britfone reading in the symbols of the spec. It writes [ɐ] as [ʌ] and ⟨g⟩ as [ɡ]. It writes [ɪə] as [iə], the spelling of the spec for a weak vowel and a schwa (audience), and [ɪ] before another vowel as [i] (ratio, bibliography). The stressed syllable and the end of a word in ⟨ere eer ear eir eare shire⟩ (atmosphere) keep [ɪə]. The entry keeps the primary stress only. The stress mark stands before the longest onset that the o2i stress rules accept.

## Which words get an entry

The build reads each dictionary word that has letters only, with optional apostrophes. For each word:

1. The word gets no entry when the spec's `word_exceptions` hold it, because an entry would replace the cited row of the spec.
2. A reading with no primary stress is a weak form (to [tə]) and drops out. So a closed-class word takes its strong form.
3. A homograph gets no entry, because a lexicon keyed by spelling cannot choose by sense. A homograph is a word of `lexicon_build.HOMOGRAPHS`. It is also a word of the en.wiktionary list of heteronyms (`sources/en/heteronyms.txt`) with two dictionary readings that differ in more than an unstressed weak vowel. `NOT_BY_SENSE` in the build script names the words of that list whose readings no sense chooses between, such as with and process. Only the first reading of these words counts. An inflection of a homograph is a homograph too: the ⟨s⟩ form (contents, rows), and another form when it has two readings itself or when both words of the base are verbs (rowed). An unambiguous verb form (abusing) has an entry.
4. The word needs no entry when the rules alone give one of its readings, in sounds and in the stressed syllable.
5. The word gets no entry when WikiPron has the sounds of the rules and not those of the dictionary. WikiPron marks no stress, so the check needs the rules and the dictionary to stress the same vowel. It ignores a weak vowel and a length mark. This removes the errors of a dictionary, such as Britfone lantern with a final [t].
6. Otherwise the first reading of the dictionary is the entry.

The build holds no word back because other words share its spelling pattern.

## WikiPron rows

`build_lexicon.py en-GB wikipron --out sources/en-GB/wikipron` makes the WikiPron rows. Its module docstring states the full procedure. It keeps a reading only when it passes the accent screens, which apply in this order:

| Screen | A reading fails when | Test |
| :--- | :--- | :--- |
| Rhotic | it has an r-coloured vowel, or an /r/ before a consonant or at the end of the word | `lexicon_build.rhotic_segment` |
| RP vowels | it has a vowel outside the RP vowels of Roach (2004, p. 243) | `lexicon_build.rp_vowel_outside` |
| Truncated | it has more than four letters per phone | `lexicon_build.truncated` |

Roach (2004), "British English: Received Pronunciation", *Journal of the International Phonetic Association* 34(2), p. 243, lists the RP vowels. WikiPron writes no stress, so these rows hold no stress mark and the o2i stress rules place the stress.

## Kinds

Most entries are patches. The gap of a Britfone patch is `lead: en-GB spelling rules not audited`. A WikiPron patch can name `lead: en-GB inflection morphology`: an inflection whose base the rules read right.

An exception is a name or an acronym, because no spelling rule gives the reading of a name. Britfone writes all its words in capitals, so the capital letters of the WikiPron headword show these two classes. A Britfone word of one of them keeps its Britfone reading and stays an exception.

## Known limits

- One source gives each reading. WikiPron checks only the words that it holds.
- An entry can differ from the rules only in a weak vowel ([ɪ] or [ə]), because the entry keeps the vowel of Britfone.
- Britfone is not independent of WikiPron or CMUdict. Its README says that its transcriptions start from cmudict and take the British readings from Wiktionary, Wikipedia and published dictionaries.
- The lexicon does not hold the words that only CMUdict has.
- A patch leaves the package only when an o2i rule change reads its word right.

## Word rows

`sources/en-GB/word_rows.tsv` holds words that Britfone and WikiPron lack or that a screen refuses: derived forms, names, and the usual reading of a homograph over the limit of the spec (`homograph_default`). The source of a row is a Britfone or WikiPron entry, or the entry of the base word. When neither dictionary has the word, the row starts from the CMUdict entry. The row then has the consonants and the stress of CMUdict with the vowels of RP. When the American entry differs from British use, the source text says that no dictionary entry has this form. Each row has the reading, a reason class and the source of the reading. `python scripts/word_rows.py en-GB` merges the file into the exceptions, and [building](../building.md#merge-the-word-rows) describes the merge.

---
[← Data format](../data-format.md) · [Home](../index.md) · [en-US →](en-US.md)

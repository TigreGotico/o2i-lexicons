# nl-NL

<!-- agent-hint
covers: the nl-NL lexicon, its sources, the selection of the rows and the measured effect
source: `scripts/build_nl_int_residual.py`, `scripts/nl_notation.py`, `scripts/entry_kinds.py`, `o2i_lexicons/data/nl-NL/ipadict.meta.json`
generated: no
verify: python -m pytest -q tests/test_nl_int_residual.py tests/test_packaged.py
see: `docs/kinds.md`, `docs/data-format.md`, `docs/building.md`
-->

The `nl-NL` lexicon serves the o2i `nl-NL` spec. It holds common words that the rules read wrong, in sounds or in stress. Its file is `ipadict.tsv` in both kind directories.

## Sources

| Source | Use | License |
| :--- | :--- | :--- |
| Dutch file of [ipa-dict](https://github.com/open-dict-data/ipa-dict/blob/master/data/nl.txt), pronunciations of the Instituut voor de Nederlandse Taal (INT) | the reading and the stress | CC BY. The ipa-dict README names no version. The sidecar records CC-BY-4.0. |
| [nl.wiktionary](https://nl.wiktionary.org) and [en.wiktionary](https://en.wiktionary.org) | the words that get no row, in `refused.tsv` | CC BY-SA 4.0 |
| [WikiPron](https://github.com/CUNY-CL/wikipron) `nld_latn_broad` | the second source for the segments. It has no stress. | CC BY-SA 4.0 |
| Two Wiktionary pages, in `sources/nl-NL/wiktionary_rows.tsv` | fraîche and jørgen, whose letters Dutch spelling does not read | CC BY-SA 4.0 |

The INT file is an automated conversion with no manual revision of the entire set. A frequency list of subtitle words selects the candidates. It gives no reading.

The exception file holds CC BY and CC BY-SA rows, and its sidecar records CC BY-SA 4.0. The patch file records CC BY 4.0.

## Which words get a row

A candidate is a lowercase word of the INT file that the first 50,000 words of the frequency list hold, and that the rules alone read wrong. A candidate gets a row when all of these are true:

- INT gives the word one reading in spec notation, with one stress mark.
- The word is not a homograph.
- Each sound is in the inventory of the spec.
- The INT reading has no voiced obstruent at the end of a syllable, unless a voiced obstruent follows or WikiPron has the same sounds. noodrem [ˈnoːd.rɛm] gets no row.
- The word is not in `sources/nl-NL/refused.tsv`. That file lists the words for which Dutch Wiktionary (nl.wiktionary) gives another stress, or gives the reading of the rules and not the reading of INT. A word stays when the Dutch section of English Wiktionary (en.wiktionary) supports INT, as for minister [miˈnɪstəɹ].
- WikiPron has a reading with the same segments (`second_source`), or WikiPron has no line for the word (`single_reading`).

A `single_reading` candidate also passes a screen. The word has three letters or more. It has no loan spelling and no loan sound. INT does not read its ⟨a⟩ as [ɛ]. It is not a verb form with a prefix that can be separable.

The build script lists two words, congregatie and mysterieus, that the screen does not apply to. INT is the one source for them. A row that differs from the rules only by [z] for [s] after a voiceless obstruent is excluded, because e-ANS §1.3.2 makes that devoicing obligatory.

To compare INT with WikiPron, the build removes from both readings the assimilations that WikiPron leaves out of a compound. The row keeps them.

## Plurals in ⟨'s⟩

`sources/nl-NL/apostrophe_plurals.txt` lists nouns. A noun gets a plural row when INT confirms the reading of the singular, and the rules read the plural wrong. The row is the reading of the singular and [s]. Its basis is `plural_of_singular`. The engine matches ⟨’⟩ to a row with ⟨'⟩.

`sources/nl-NL/excluded.tsv` lists each word that gets no row, with the reason and both readings.

A word such as appel, regent, voorkomen or email has two readings. The lexicon key is the spelling, so it gets no row.

INT has no line for some words that the rules read wrong, such as naïef and crème. INT and WikiPron disagree on others, such as kapitein, miljoen and station. These words have no row.

## Notation of a row

A lexicon row does not pass the allophone rules of the spec, so a row holds the surface reading. `scripts/nl_notation.py` changes an INT reading to that notation:

- [x ɣ h ʉ] become [χ χ ɦ ʏ].
- ⟨r⟩ is [r] before a vowel and [ɹ] in the coda.
- [eː øː oː] become [ei øy ou], and [eᵊ øᵊ oᵊ] before ⟨r⟩.
- [iː yː] are short except before ⟨r⟩.
- INT drops the ⟨n⟩ of ⟨en⟩. The row has it, also before a vowel (dierenarts [ˈdiːrənɑɹts]) and before ⟨m⟩.
- INT writes a glide in a hiatus. The row has none, unless a letter writes the glide (diejenige, bouwwerk).
- The [ɔj] of ⟨oi oy⟩ at the end of a syllable is [ɔi], as in the `word_exceptions` of the spec.
- The voicing and nasal place that INT writes stay. A restored ⟨n⟩ is [ŋ] before ⟨k⟩ and [n] elsewhere.
- The build stops if a row differs from the rules only by voicing or nasal place, and INT does not write that difference.
- The stress mark stands before the onset of the stressed syllable.

## Kinds

An exception has a letter value or a stress that a cited source gives as not predictable from the spelling:

| Class | Source of the class |
| :--- | :--- |
| [ʃ tʃ] for ⟨ch sh⟩ | Taalunie 2016, Technische Handleiding §2.3.7, §2.4, §3.4 |
| [ʒ] for ⟨g j⟩, and [ɛː] | Gussenhoven 1992 (JIPA 22), p. 46; Technische Handleiding §3.4 |
| [ɛ] for ⟨a⟩ in an English loan | e-ANS §1.1.3.1.11 |
| final stress in a two-syllable word that ends in ⟨-eau -on -ee⟩ | e-ANS §1.6.1 |

Each other row is a patch. Its gap names a section of [rule leads](../leads.md). The sidecar field `wiktionary_rows.scope` holds the use that each Wiktionary reading covers.

## Effect

Dutch Wiktionary (nl.wiktionary) gives no reading to the lexicon. It only refuses words, so both scores with the lexicon depend on it. The score of the rules does not. On 3,000 words drawn at random from the frequency list, 519 have a reading there. The stress score counts the words of two syllables or more whose reading has a stress mark.

| Engine | Stressed syllable right, all 519 words | Stressed syllable right, words in the lexicon |
| :--- | ---: | ---: |
| rules | 82.8 % (289 of 349) | 33.3 % (20 of 60) |
| rules, exceptions and patches | 93.7 % (327 of 349) | 96.7 % (58 of 60) |

The segment scores are low for both engines, because nl.wiktionary writes vowels and length in another notation: 47.4 % and 49.3 % on all words. These numbers come from a sample that was drawn one time. The sample and its script are not in the repository.

## Build

See [building](../building.md).

---
[← pt-PT](pt-PT.md) · [Home](../index.md) · [Building and pruning →](../building.md)

# English names in Dutch

<!-- agent-hint
covers: the Dutch reading of English names, the sound table and its sources
source: `scripts/english_names.py`, `sources/nl-NL/english_names.tsv`
generated: no
verify: python -m pytest -q tests/test_english_names.py
see: `docs/languages/nl-NL.md`, `docs/building.md`
-->

Dutch text has many English names: James, Mike, Houston. INT lists few of them, and the Dutch spelling rules read them wrong (*James* as [ˈjaːməs]). The `nl-NL` and `nl-BE` lexicons have a row for about 800 of these names.

```bash
python scripts/english_names.py nl-NL
python scripts/word_rows.py nl-NL
```

The first command writes the rows of the names into `sources/nl-NL/word_rows.tsv`. The second command merges them into the package. Do the same with `nl-BE`. A name that the rules read right without a row (*Trump*) needs none: take its row out, as `scripts/prune_check.py` lists it.

## From the English phones to the Dutch reading

`sources/nl-NL/english_names.tsv` has the columns `name`, `phones` and `source`. The phones are those of the CMUdict entry of the name. When a Dutch or Flemish source prints a reading, or when CMUdict has another name or none, the phones spell the reading of the source in the third column.

The script replaces each phone with the Dutch sound that loans have. The stress stays on its syllable. The symbols are those of the [nl-NL notation](nl-NL.md#notation-of-a-row).

| English | CMUdict | nl-NL | Example | Source |
| :--- | :--- | :--- | :--- | :--- |
| face | EY | ei | James | HR p. 35 *baseball*, INT game |
| goat | OW | ou | Joe | HR p. 47 *coach*, INT goal |
| price | AY | ɑj | Mike | HR p. 58 *live*, INT live |
| mouth | AW | ɑu | Brown | HR p. 47 *clown*, INT clown |
| choice | OY | ɔi | Joyce | HR p. 58 *boycot* |
| goose, foot | UW, UH | u | Cooper, Brooke | HR p. 44 *computer*, INT goodwill |
| fleece | IY | i | Steve | HR p. 39 *jeans* |
| trap | AE | ɛ | Jackson | ANS 1.1.2.1.7, Martin et al. 2022 |
| strut | AH1 | ʏ | Chuck | HR p. 48 *lunch*, INT money |
| lot | AA, written ⟨o⟩ or ⟨wa⟩ | ɔ | John | HR p. 46 *body* |
| thought | AO | ɒː | Shaw | HR p. 46 *baseball*, INT crawl |
| nurse | ER1 | ʏɹ | Kirk | INT service, shirt |
| square | EH R | ɛːɹ | Claire | HR p. 34 *fair*, INT hardware |
| near | IH R | iːɹ | Pearce | HR p. 39, INT clearing |
| start | AA R | ɑɹ | Charles | INT party, darts |
| north | AO R | ɔɹ | George | INT corner |
| forest | AA R before a vowel | ɔr | Lawrence | INT horror, sorry |
| glory | AO R before a vowel | oᵊr | Corey | none: the long vowel of Dutch before [r] |
| schwa | AH0, ER0 | ə, əɹ | Cooper | HR p. 52, INT trainer |
| thin | TH | t | Keith | INT thriller, Sternefeld 2025, p. 1 |
| this | DH | d | Heather | none: the voiced partner of [t] |
| jump | JH | dʒ | Jane | HR p. 62 *jazz* |
| chip | CH | tʃ | Charlie | HR p. 68 |
| wet | W | ʋ | Wilson | ANS 1.1.1.2 |
| go | G | ɡ | Gary | ANS 1.1.3.2.3, Martin et al. 2022 |

A voiced sound at the end of a word, or before a voiceless sound, loses its voice: *Dave* [ˈdeif], *Paige* [ˈpeitʃ] (ANS 1.3.1; INT badge). An unstressed ⟨a⟩ at the end is [aː]: *Jessica*. Team Taaladvies prints [ə] there in most names (*Iowa*), and [aː] in *Angelina* and *Keira*. The rows have [aː] in all of them, as Dutch words in ⟨a⟩ do. The ⟨r⟩ stays at the end of a syllable, as in INT. HR p. 75 says that many speakers leave it out in a loan.

`nl-BE` has the same table with the sounds of that variety: [eː oː w r].

## Possessive forms

Each name also has its forms in ⟨s⟩ and ⟨'s⟩: *Kevins*, *Mike's*. A name that ends in [s] or [ʃ] has none, because Dutch writes only an apostrophe there (*James'*). A form that is a Dutch word has no row: *frans* and *laurens* are in `DUTCH_WORDS` of the script, because no row shows that they are Dutch. Compare the forms of a new name with INT before you add it.

## Names with more than one reading

*joe* is also a greeting, [ˈju] in INT. The row gives the name. Dutch people can have some of these names too, with a Dutch reading: *Hank* [ˈɦɑŋk], *Patrick*, *Ronald*. The row gives the English reading. A name with a fixed Dutch form, such as *Agatha* or *Florida*, has no row here.

## Sources

- HR: L. Hiligsmann & L. Rasier (2007), *Uitspraakleer Nederlands voor Franstaligen*, Plantyn.
- INT: the [Dutch file of ipa-dict](nl-NL.md#sources).
- ANS: [e-ANS](https://e-ans.ivdnt.org/).
- [Team Taaladvies](https://www.vlaanderen.be/team-taaladvies/eigennamen), the advice of the Flemish government on proper names. It prints a reading for 152 English names, and the test compares the rows with a part of them.
- Martin, Van Heugten, Kager & Peperkamp (2022), [Marginal contrast in loanword phonology](https://doi.org/10.16995/labphon.6454).
- L. Sternefeld (2025), [Interdental substitution and the feature [±distributed]](https://openpublishing.library.umass.edu/amphonology/article/3693/galley/3375/download).
- [CMUdict](http://www.speech.cs.cmu.edu/cgi-bin/cmudict), BSD license (`o2i_lexicons/data/en-US/LICENSE.cmudict`).

---
[← nl-NL](nl-NL.md) · [Home](../index.md) · [it-IT →](it-IT.md)

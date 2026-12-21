# nl-NL

<!-- agent-hint
covers: the nl-NL exceptions, foreign words whose letters Dutch spelling does not read
source: `scripts/build_nl_foreign_entries.py`, `o2i_lexicons/data/nl-NL/wiktionary.meta.json`
generated: no
verify: python -m pytest -q tests/test_nl_foreign_entries.py tests/test_packaged.py
see: `docs/kinds.md`, `docs/data-format.md`
-->

The `nl-NL` lexicon serves the o2i `nl-NL` spec. Its file is `wiktionary.tsv` in both kind directories. The patch file is empty.

## Why these words are exceptions

The o2i `nl-NL` spec maps only the letters that the official Dutch spelling reads. The Technische Handleiding of the Taalunie (2016) keeps the French spelling of some loans (§12.4, for example crème fraîche). It gives no rule for the letters of foreign names (§12.5). Thus the spec has no reading for ⟨ø⟩ or ⟨î⟩. The engine warns and drops such a letter. The spec does not fold the letter to a near Dutch letter, because no source gives that fold.

A word with such a letter gets an exception here. The exception holds one word and the reading of an opened source. It is not a rule for the letter.

## Entries

| Word | IPA | Class | Source | Scope |
| :--- | :--- | :--- | :--- | :--- |
| fraîche | frɛʃ | loanword | [nl.wiktionary, crème fraîche](https://nl.wiktionary.org/wiki/cr%C3%A8me_fra%C3%AEche), Dutch section: /krɛːmˈfrɛʃ/ | the second word of the Dutch noun crème fraîche |
| jørgen | jœrən | proper_noun | [en.wiktionary, Jørgen](https://en.wiktionary.org/wiki/J%C3%B8rgen), Danish section: /ˈjœr.ən/ | the Danish name, read as in Danish |

The sidecar field `reading_scope` holds the scope of each reading. No opened source gives a Dutch form of Jørgen, so the entry keeps the Danish reading. All of its phones are in the `nl-NL` inventory. The engine adds the stress mark, so the rows have none (`stress` is `rules`).

## Build

```bash
python scripts/build_nl_foreign_entries.py
```

The script holds the rows, their citations and their scopes. It writes the two TSV files and their sidecars.

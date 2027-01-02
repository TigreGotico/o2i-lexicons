# Contributing

<!-- agent-hint
covers: how to add or correct an entry and when an entry is a patch
source: `scripts/lexicon_build.py`, `scripts/entry_kinds.py`, `o2i_lexicons/schema.py`
generated: no
verify: python -m pytest -q tests
see: `docs/building.md`, `docs/kinds.md`
-->

The build scripts write every packaged file. A rebuild writes the TSV file and its sidecar again from the source. So a hand edit to a data file does not survive the next build. Make each change in the scripts, then rebuild the files that the change touches.

## Add or correct an entry

1. Find why the build gives the entry. Run the build with `--screened` and `--excluded`, and read the lines of the word.
2. Change the rule of the build that decides the word. A reading that a hand check finds wrong goes into `lexicon_build.KNOWN_SOURCE_DEFECTS`, with the reason. A homograph with two readings by sense goes into `lexicon_build.HOMOGRAPHS`. A class or citation that the build lacks goes into `scripts/entry_kinds.py`.
3. Add a test that fails before the change and passes after it.
4. Rebuild the files of the code with the command in their `build_command` field. [Building and pruning](building.md) lists the input files.
5. Run `python -m pytest -q tests` and `python scripts/prune_check.py`.
6. Open a pull request to `dev`. Give it a conventional commit title, such as `fix(pt-PT): ...`, because the release workflow reads the title.

A word that has a homograph gets no row, because bifonia decides its reading in context and the lexicon key is the spelling before the mark stage. [pt-PT](languages/pt-PT.md) defines a homograph for this repository.

Never take a reading from the output of a language model, or from a system that o2i benchmarks against. The schema refuses a source on a tier that cannot gate a quality decision in o2i.

A build input that lives in this repository is `sources/pt-BR/open_vowels.tsv`. To add or remove an open-vowel row of pt-BR, change that file, then run the merge command in [Building and pruning](building.md). Never edit the packaged exception file.

A country name that the rules misread goes into `sources/shared/country_names.tsv`. The file has one row per name, with five columns: the word, the pt-PT reading, the pt-BR reading, the source and a reference. An empty reading leaves that lect to the rules. The source is one of these classes:

| Source | Reference |
| :--- | :--- |
| `maintainer decision` | the role of the decider and where the decision stands, with no personal name |
| `Código de Redação` | the page or the section |
| `EU Interinstitutional Style Guide` | the page or the section |

The build refuses any other source, a reading that is not an IPA string, and a row with no word or no reading. The build also stops when a word that has a reading for a lect is already in the exception file or the patch file of that lect; a word with a reading for the other lect only is not a clash. To add or remove a row, change the file, then run the merge command for `--country-names` in [Building and pruning](building.md). Never edit the packaged files.

## The lexicon only gets smaller

An entry stands for a word that the o2i rules read wrong. Most such words share their error with many others, so the entry points to a defective rule. The repair of the rule also corrects the words that no list holds.

When a word reads wrong, do these steps in order:

1. Find the rule that fails, and collect the words that fail for the same reason.
2. Repair the rule in [orthography2ipa](https://github.com/TigreGotico/orthography2ipa), with a source.
3. Run `scripts/prune_check.py` and remove the entries that the repair makes redundant.
4. Write an entry only when no rule can give the reading.

Number words, compounds and inflected forms are regular families. They get a rule, never entries.

`scripts/check_size.py` runs on each pull request. It fails when a packaged list, or a list in a fragment, is longer than on `dev`. A shorter list does not make room for a longer one. For a true exception the check stays red. The pull request body then gives each added word and the reason that no rule can give its reading, and the independent review decides.

## Exception or patch

An entry is a patch unless a source shows that no spelling rule can reach it. That is the default, because a rule is better than a list: a rule also reads the words that no list holds.

An exception needs a citation. The citation names a source that states, for the class of the word, that the spelling cannot give the reading. It gives the page or the section. The dataset that supplies the reading is not a citation for the class. A frequency count or a pattern in a dataset is not a citation either. It is a lead, and it opens a search for a source.

A patch needs a gap. The gap names what keeps the rules from the word. It is an o2i pull request, a spec rule that misfires, or a lead that the note states. Write the gap so that a reader can find the rule that will retire the patch. When that rule lands, the prune job removes the patch.

When a source shows that a rule can reach a whole group of words, the right change is the rule in [orthography2ipa](https://github.com/TigreGotico/orthography2ipa), not more entries. The patches of that group then leave the package through the prune job.

---
[← Rule leads](leads.md) · [Home](index.md)

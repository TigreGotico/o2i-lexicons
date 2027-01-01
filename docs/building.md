# Building and pruning

<!-- agent-hint
covers: how to build, measure and prune a lexicon, and what CI runs
source: `scripts/build_lexicon.py`, `scripts/build_nl_int_residual.py`, `scripts/measure.py`, `scripts/prune_check.py`, `.github/workflows/`
generated: no
verify: python scripts/build_lexicon.py --help >/dev/null && python scripts/prune_check.py --help >/dev/null && python scripts/measure.py --help >/dev/null
see: `docs/contributing.md`, `docs/kinds.md`
-->

The scripts in `scripts/` build a lexicon from a source dataset, measure it on another dataset, and find the entries that the rules read right. Each script states its exact behaviour in its module docstring, and `--help` lists its options.

## Set up

Work in a clone of the repository, in a virtual environment of your own:

```bash
uv venv --python 3.11 .venv
uv pip install --python .venv --prerelease=allow -e '.[test]'
```

The `test` extra installs pytest, silabificador and setuptools. The sdist test builds the package with setuptools. The build reads the prefix seams of `silabificador.morphology`.

The scripts run the installed o2i. They score with the benchmark harness of o2i at the git tag of that version. `scripts/o2i_harness.py` fetches the harness once into `.cache/o2i-harness/<version>/`, with a sparse, shallow clone that holds no engine code. The harness downloads each gold file into `.cache/gold/` on first use. `--cache` sets another cache directory.

## Build

The general form of a build is:

```bash
python scripts/build_lexicon.py <code> <dataset> [input files] --report build-report.json
```

The two English codes have their own script ([below](#build-the-english-lexicons)).
The it-IT lexicon has its own script, `scripts/build_it_clips.py` ([it-IT](languages/it-IT.md#build)). The fr-FR lexicon has `scripts/build_french_lexicon.py` ([fr-FR](languages/fr-FR.md#build)).

The sidecar field `build_command` holds the command that built each packaged file. The build writes the input files by base name only. To read the command of a file:

```bash
python -c "import o2i_lexicons; print(o2i_lexicons.load_meta('pt-PT')['build_command'])"
```

The builds need input files that the harness does not fetch:

| Option | File | Where to get it |
| :--- | :--- | :--- |
| `--britfone` | `britfone.main.3.0.1.csv` | the file of [Britfone](https://github.com/JoseLlarena/Britfone) at commit `1062be14`. The build checks its sha256. |
| `--homographs` | `heterophonic_homographs.csv` | `bifonia/data/heterophonic_homographs.csv` of [bifonia](https://github.com/TigreGotico/bifonia) |
| `--preao` | `preao_words.txt` | a word list of the aspell `pt_PT-preao` dictionary, the European Portuguese spelling before AO90, one word per line |
| `--nilc` | `unitex_sample_transcribed.txt` | `etc/unitex_sample_transcribed.txt` of [aeiouado_g2p](https://github.com/dash219/aeiouado_g2p), at the commit that the pt-BR `source_url` names |
| `--open-vowels` | `open_vowels.tsv` | `sources/pt-BR/open_vowels.tsv` of this repository: the committed open-vowel rows of pt-BR, one per word, with the word, the reading and the agreeing sources |
| `--verb-forms` | `verb_forms.tsv` | `sources/pt-BR/verb_forms.tsv` of this repository: the committed pt-BR rows of the stem-stressed verb forms, one per word, with the word, the reading, the source and the verbs |
| `--strong-preterite` | `strong_preterite.tsv` | `sources/pt-BR/strong_preterite.tsv` of this repository: the committed pt-BR rows of the strong-preterite forms, one per word, with the word, the reading, the source and the verbs |
| `--infopedia-assumed` | `infopedia_assumed.tsv` | `sources/pt-BR/infopedia_assumed.tsv` of this repository: the committed pt-BR rows that assume the Infopédia pt-PT height, one per word, with the word, the reading and the source |
| `--pt-pt-rows` | `infopedia_rows.tsv` | `sources/pt-PT/infopedia_rows.tsv` of this repository: the committed pt-PT exception rows, one per word, with the word, the reading, the source and the URL |
| `--loanwords` | `loanwords.tsv` | `sources/pt-BR/loanwords.tsv` of this repository: the committed loanword rows of pt-BR, one per word, with the word, the reading, the source, its URL and the printed string |
| `--michaelis` | `michaelis-snapshot.jsonl` | `raw/entries.jsonl` of the dataset [TigreGotico/michaelis-brazilian-portuguese-transcriptions](https://huggingface.co/datasets/TigreGotico/michaelis-brazilian-portuguese-transcriptions), at revision `d8e5e0e4`; the Michaelis readings are all rights reserved |

The build keeps a word only when the rules read it wrong under the board's scoring. The comparison ignores stress, because some source stress marks contradict the spelling (Infopédia câmera [kɐˈmɨɾɐ]) and WikiPron writes no stress to check them. Words that share a spelling pattern and the same error at that pattern form a lead. A lead is a question for the linguistic literature, not a rule. Its words stay out of the lexicon until a cited source states a rule for the pattern, or states that the pattern is lexical. `--min-lead` sets the smallest group that is a lead, and its default is 10.

The option `--open-vowels` with `--merge-only` redoes only the merge of the open-vowel rows in the packaged pt-BR exception file. It needs none of the other input files:

```bash
python scripts/build_lexicon.py pt-BR nilc --open-vowels sources/pt-BR/open_vowels.tsv --merge-only
```

The option `--verb-forms` with `--merge-only` redoes only the merge of the verb-form rows in the packaged pt-BR exception file:

```bash
python scripts/build_lexicon.py pt-BR nilc --verb-forms sources/pt-BR/verb_forms.tsv --merge-only
```

`scripts/pt_br_verb_forms.py` makes `verb_forms.tsv` again from the verb list, the homograph file and the packaged files. With `--lexicon <file>` it first makes the verb list and the homograph file again from the unified pronunciation lexicon at the revision that the header of the verb list names. [pt-BR](languages/pt-BR.md#verb-form-rows) states the rules.

Each class of pt-BR input rows has a generator in `scripts/`. A generator that needs a dataset has a first form with `--lexicon` and writes the evidence files that the second form reads, so the rows can be made again without the dataset:

| Script | Rows | Evidence files |
| :--- | :--- | :--- |
| `pt_br_open_forms.py` | the regular plurals and the feminines of the open rows, written into `open_vowels.tsv` | `form_bases.tsv`, `form_homographs.tsv`, and the hand file `form_base_overrides.tsv` (word, parts, source: a word class from a dictionary) |
| `strong_preterite_rows.py` | `strong_preterite.tsv` | `strong_preterite_homographs.tsv` |
| `pt_br_infopedia_assumed.py` | `infopedia_assumed.tsv` | `infopedia_assumed_conflicts.tsv`, `infopedia_assumed_counts.tsv` |

The generators read the packaged files to find the words that another class holds. The rows of one class change what the others see, so run the generators and the merge in turn until no file changes: the generators first, then `build_lexicon.py pt-BR nilc --open-vowels open_vowels.tsv --strong-preterite strong_preterite.tsv --infopedia-assumed infopedia_assumed.tsv --merge-only`, then the generators again. `--merge-only` with any of the pt-BR row options removes the later classes, merges the named classes and merges the later classes again from their committed files. [pt-BR](languages/pt-BR.md) states the rules of each class.

The option `--loanwords` with `--merge-only` does the same for the loanword rows in the packaged pt-BR patch file:

```bash
python scripts/build_lexicon.py pt-BR nilc --loanwords sources/pt-BR/loanwords.tsv --merge-only
```

The option `--pt-pt-rows` with `--merge-only` redoes only the merge of the pt-PT rows in the packaged pt-PT exception file:

```bash
python scripts/build_lexicon.py pt-PT infopedia --pt-pt-rows sources/pt-PT/infopedia_rows.tsv --merge-only
```

The option `--country-names` with `--merge-only` redoes only the merge of the country-name rows in the packaged exception files of pt-PT and pt-BR. It reads one list for both lects:

```bash
python scripts/build_lexicon.py pt-PT infopedia --country-names sources/shared/country_names.tsv --merge-only
```

The option `--pt-pt-removed` with `--merge-only` removes the words of the pt-PT removal list from the packaged pt-PT exception file and its sidecar:

```bash
python scripts/build_lexicon.py pt-PT infopedia --pt-pt-removed sources/pt-PT/removed_rows.tsv --merge-only
```

The prune check records each loanword row that it removes under `loanword_rows.pruned` in the patch sidecar. The merge and the full build skip those words and print their names. To add a pruned word again, add `--restore-loanword WORD` to the build command. The full build reads the list from the packaged patch sidecar under `--out`, so a full build into an empty directory skips none.

The build writes the exception file and the patch file of the code under `--out`, which defaults to `o2i_lexicons/data`. These options write reports:

| Option | Content |
| :--- | :--- |
| `--report` | the build report: the counts per stage and per kind, and each lead with example words |
| `--held-out` | each word that a lead holds out, with its largest lead |
| `--excluded` | each reading and headword that the build leaves out, with the reason |
| `--screened` | each word that the screen of the source tests, with its result |

The nl-NL build has its own script, which needs three files:

```bash
python scripts/build_nl_int_residual.py --ipadict nl.txt --wikipron nld_latn_broad.tsv --frequencies nl_50k.txt
```

| Option | File |
| :--- | :--- |
| `--ipadict` | `data/nl.txt` of [ipa-dict](https://github.com/open-dict-data/ipa-dict) |
| `--wikipron` | `data/scrape/tsv/nld_latn_broad.tsv` of [WikiPron](https://github.com/CUNY-CL/wikipron) |
| `--frequencies` | `content/2018/nl/nl_50k.txt` of [FrequencyWords](https://github.com/hermitdave/FrequencyWords): one word per line, most frequent first, the word before the first space |

The script writes `sources/nl-NL/excluded.tsv`. It adds the rows of `sources/nl-NL/wiktionary_rows.tsv` to the exception file, and `--merge-only` redoes only that merge. It reads `sources/nl-NL/refused.tsv`, which `python scripts/nl_wiktionary_refusals.py raw-wiktextract-data.jsonl.gz kaikki.org-dictionary-Dutch.jsonl` writes from the [nlwiktionary extract](https://kaikki.org/nlwiktionary/), the [Dutch words of enwiktionary](https://kaikki.org/dictionary/Dutch/) and the packaged rows. The sidecar records the sha256 of the INT file and of the WikiPron file. [nl-NL](languages/nl-NL.md) states the selection.

The o2i engine caches its compiled rules on disk. After a change to the installed rules, set `O2I_IR_CACHE` to an empty directory for a build.

## Merge the word rows

A dictionary build does not give every word that the spelling rules read wrong. A dictionary can lack an inflected form, a compound or a name, and a screen can refuse a reading. `sources/<code>/word_rows.tsv` holds these words. Its columns are `word`, `ipa`, `reason` (a reason class of [the data format](data-format.md)) and `source`. The source names the dictionary, the base form or the parts of the compound that give the reading.

Run the merge after the build of the language:

```bash
python scripts/word_rows.py nl-NL
```

A row replaces the entry that the build gives the same word. The script stops when a row is a word of a homograph list of the repository. The field `word_rows` of the sidecar lists the words, so a second run gives the same files, and a row that leaves the input also leaves the package.

`scripts/check_citations.py` compares each row of en-GB, en-US, it-IT and nl-NL with the dictionaries. The second argument is a folder with the dictionary files that `FILES` names:

```bash
python scripts/check_citations.py nl-NL <folder>
```

A row passes when a dictionary entry of the word agrees with it. When no dictionary has the word, a row also passes when it is an ending on a dictionary word, or a compound of two dictionary words. A reading agrees when these are those of the dictionary:

- the consonants, the stressed vowel and the stressed syllable;
- in English, each full vowel, so a schwa does not agree with a full vowel;
- in Italian, each vowel, but the height of ⟨e o⟩ without stress is free.

In Dutch, a vowel without stress is free. WikiPron marks no stress, so a row that cites it has a source for its sounds only. When a dictionary with stress marks stresses another syllable, the citation says so.

Some rows have the citation "no dictionary supports this; the reading of orthography2ipa 11.12". The word lists of that release gave the reading, and the spelling rules alone read the word another way (sandwiches, matches). The row keeps the reading of the release and claims no source. The citation "no dictionary supports this; changed from the reading of orthography2ipa 11.12" marks a corrected reading. "No dictionary supports this" is about the reading: a dictionary can have the word with another reading. Replace such a row when a dictionary gives the reading of the accent.

A regional row with the citation "the pt-PT entry, without the change that the rules of pt-PT-x-lisbon make" has the reading of the national entry. The rules of the variety change a sound there that they must not change: the [ej] of email is not the ⟨ei⟩ that Lisbon reads as [ɐj].

The script exits 1 when a row has no support and does not say so. With `--drop` it writes the citation that supports each row, and removes the rows that fail. Run it after each change of these files.

## Build the regional varieties

`scripts/build_regional.py` computes the lexicon of 25 regional varieties: 12 of Portugal, 9 of Brazil, 3 of the Netherlands and Antwerp in Belgium. `NATIONAL` in the script lists them.

```bash
python scripts/build_regional.py pt-PT-x-minho
```

The script gives each entry of the national lexicon the sounds of the variety (`scripts/regional_sounds.py`). It reads the word by the national rules and by the regional rules, and makes the same change in the entry. For example, the rules read ⟨aceso⟩ as [ɐˈsɛzu], and the rules of Minho as [ɐˈs̺ɛz̺u]. The dictionary entry [ɐˈsezu] becomes [ɐˈs̺ez̺u].

Where the entry differs from the national rules, three sources decide in this order: the other words with the same sounds on both sides, the change that the regional rules make in the word itself, and the other words with the same sound on one side.

In a hyphenated word, a member that ends in ⟨s⟩ or ⟨z⟩ takes the sandhi of the variety at its boundary: the sibilant of the members read as separate words. A voiceless sibilant before a voiced consonant is [ʒ], and the sibilant drops before [ʒ]. Before a vowel, a letter that the spec reads as [z̺] is [z̺]: ⟨s⟩ in the apical varieties, and ⟨z⟩ where the spec gives it that value.

pt-PT-x-coimbra has no file: it reads each word of the national lexicon as pt-PT does.

`sources/<code>/word_rows.tsv` holds the exceptions only: a word that the national lexicon does not have, a cited regional reading, or a word that the computation gets wrong. Add a row for such a word, and never change a packaged file by hand.

Build the 24 varieties again after a change of a national lexicon or of the rules. A test builds one variety of each country and compares it with the package.

The other varieties keep every reading in their rows, and `scripts/word_rows.py` merges them. Their rules are too far from the national ones for this computation (Irish English has an [ɹ] that the British entry lacks), or they do not follow the national dictionary (Braga, Porto, pt-MO).

## Compare the regional varieties

A change of a rule or of a national row can move a reading of a region that nobody looked at. `scripts/region_readings.py` reads every lexicon word in every variety, before and after a change:

```bash
python scripts/region_readings.py read before   # in an environment with only the published packages
python scripts/region_readings.py read after    # with the changed packages
python scripts/region_readings.py compare before after > moved.tsv
```

`compare` lists each word that moved and the origin of its new reading: an entry of the variety (`own`), the national entry (`inherited`) or the rules (`rules`). A `rules` word had an entry before, so it usually needs one again. In the other two groups, look for a sound of the variety that is gone.

## Build the English lexicons

`scripts/build_english_lexicon.py` builds `en-GB` and `en-US` from a pronouncing dictionary. It needs the dictionary file at the commit that the sidecar field `source_url` names, and it checks the sha256:

```bash
python scripts/build_english_lexicon.py en-GB --dictionary britfone.main.3.0.1.csv
python scripts/build_english_lexicon.py en-US --dictionary cmudict.dict
```

The `en-GB` build also reads the WikiPron rows of `sources/en-GB/wikipron/`. To make those rows again, run `build_lexicon.py en-GB wikipron` with `--out sources/en-GB/wikipron`. Both builds read `sources/en/heteronyms.txt`, the titles of the en.wiktionary category "English heteronyms". Both builds download the WikiPron file of the accent at a pinned commit and check its sha256. A word whose dictionary reading WikiPron contradicts, and whose rules reading it confirms, gets no entry when both readings stress the same vowel.

## Measure

```bash
python scripts/measure.py en-GB ipadict:en-GB cmudict:en
python scripts/measure.py pt-PT ep_dialects:pt-PT
```

The `cmudict` gold needs the `scriptconv` package, which converts ARPABET to IPA. The `test` extra does not install it:

```bash
uv pip install --python .venv --prerelease=allow scriptconv
```

`measure.py` scores the lexicons of a code on a gold from another source. It scores the rules only, then the rules with the exceptions, with the patches, and with both. For each lexicon it also gives the score on the overlap, the gold words that the lexicon holds.

It refuses every gold that the build read. That is the source of the lexicon, the board dataset that holds it, each second source in `build_lexicon.SECOND_SOURCES`, and each of those with its corrections overlay. So `wikipron:pt-PT` and `wikipron:pt-BR` are refused. `ep_dialects` is a small expert-human set of European Portuguese sentences that no build reads.

## Prune

```bash
python scripts/prune_check.py            # exits 1 when an entry is stale
python scripts/prune_check.py --write    # removes the stale patches in place
```

[Exceptions and patches](kinds.md) states what a stale entry means for each kind. The check also lists each entry whose word the spec's `word_exceptions` hold. `--write` removes such a patch, and such an exception fails the check. `--write` checks each file that it writes against the schema, and exits with status 1 when one fails. `--report` writes the stale words as JSON.

An entry is stale only when the rules read the word right both with the packaged fragments and without them. A fragment can change the reading of a word that only looks like a compound: the rules read haspel right, but not with the fragment spel. A word with a hyphen must also be right as a text, because the engine cuts a text at the hyphen: the rules read vis-à-vis as [vizavi] in one word, but as [vi a vi] in a text.

`measure.py` and `prune_check.py` read the files of the checkout, never an installed copy of the package.

## Tests and CI

Run the test suite with `python -m pytest -q tests`. It validates every packaged file against the schema and the spec inventory, and checks the build helpers. The sdist ships `scripts/` and `tests/` beside the package.

| Workflow | When | What it does |
| :--- | :--- | :--- |
| Build Tests | each pull request to `dev` or `master` | runs the test suite on Python 3.11 to 3.14, then installs the built wheel in a clean venv and checks that it ships every data file |
| Prune Check | each pull request to `dev` | runs `prune_check.py` against the latest o2i alpha |
| Prune Stale Entries | once a week, and on request | runs `prune_check.py --write` and the test suite on the pruned files, opens a draft pull request, and starts Build Tests on its branch |
| License Check | each pull request to `dev` | checks the licenses of the installed dependencies, and reports the licenses that the wheel ships without failing the job |
| Release Alpha and Propose Stable | each merge to `dev` | publishes an alpha release to PyPI |

## Inputs of the pt-PT build

The `--preao` list is the output of `aspell -d pt_PT-preao dump master`, with the package aspell-pt 20251001-2. It has 995,646 lines. Its sha256 is `f9cb3583dbce40aa9b4ef6a17e0ae8fd743355b7e0313943437d688da98e7906`.

The `--homographs` file is `bifonia/data/heterophonic_homographs.csv` at TigreGotico/bifonia commit `46a5b190d24622970bc916d3920c0cdb312c355d`. It has 146 words, the words of `sources/bifonia_homographs.txt`. Its sha256 is `9b6bc23feba99f9d13620f60a99bba195bede8eda2165c54fd2ad5a20424ddbf`.

A full pt-PT build with these inputs does not reproduce the packaged files (TigreGotico/o2i-lexicons#148). Change a packaged pt-PT row with `--merge-only`.

## Known limits

The pt-PT and pt-BR sidecars record only the base name of each input file, with no version or hash. The en-GB sidecars record the sha256 of the WikiPron file and the Britfone file, and the en-US sidecars that of the CMUdict file. The pt-PT `source_url` names the main branch of the dataset, not a revision. The Michaelis snapshot is revision `d8e5e0e4` of its dataset. The pt-BR sidecar does not record that revision.

---
[← Regional varieties](languages/regional.md) · [Home](index.md) · [Rule leads →](leads.md)

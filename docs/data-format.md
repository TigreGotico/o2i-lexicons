# Data format

<!-- agent-hint
covers: the TSV and sidecar formats, the entry points and the Python API
source: `o2i_lexicons/schema.py`, `o2i_lexicons/__init__.py`, `pyproject.toml`
generated: no
verify: python -m pytest -q tests/test_schema.py tests/test_loader.py tests/test_packaged.py
see: `docs/kinds.md`, `docs/building.md`
-->

Each language code has two directories under `o2i_lexicons/data/`. The exceptions are in `<code>/`, and the patches are in `patches/<code>/`. Each directory holds one `<source>.tsv` file and its `<source>.meta.json` sidecar. `<source>` names the dataset that supplied the readings, such as `wikipron`, `infopedia` or `nilc`.

A directory can also hold `LICENSE.<name>` files, which give the source and the license of the readings. The `license-files` field of `pyproject.toml` puts each one in the wheel metadata. When a new source brings a new license, add its SPDX id to the `license` field too. A `CREDITS.<name>` file names the source where no license text applies. It ships through `package-data` only.

`o2i_lexicons/schema.py` states the contract, and `tests/test_packaged.py` applies it to every packaged file.

## The TSV file

Each line is one `word<TAB>ipa` pair. The file must pass `schema.validate_tsv(text, code)`, which applies these checks:

| Check | Rule |
| :--- | :--- |
| Encoding | UTF-8, with the word and the IPA in Unicode NFC |
| Word | lowercase, one TAB on the line, no duplicate word |
| IPA | IPA characters only, as `orthography2ipa.lexicon.is_ipa_string` accepts them |
| Inventory | each reading cuts into tokens of the phoneme inventory of the o2i spec for the code (`schema.outside_inventory`). A nasal glide counts only after a nasal vowel, as in mãe `ˈmɐ̃j̃`. |
| Order | the words are in sorted order, so that "first entry wins" is deterministic |
| End | the file ends with one newline |

A patch file can be empty. A directory with no TSV file, or with two, makes the loader raise `LookupError`.

The `stress` field of the sidecar says where the stress marks come from. With `source`, each entry carries the stress mark of its source. With `rules`, the file holds no stress mark, and the o2i stress rules place the stress on output. The o2i engine treats an entry the same way as an entry of the spec's `word_exceptions`.

## The sidecar

The sidecar is a JSON object. `schema.validate_meta` requires these keys:

| Key | Content |
| :--- | :--- |
| `kind` | `exception` or `patch`. It must match the directory of the file. |
| `code` | the language code, the same as the directory name |
| `source` | the name of the dataset that supplied the readings |
| `source_url` | where that dataset can be fetched |
| `tier` | the reliability tier of the dataset in the o2i ladder |
| `licence` | the SPDX id of the license of the dataset. The file keeps that license. |
| `build_command` | the command that built the file |
| `o2i_version` | the o2i version whose rules got each entry wrong: the version of the build, or of the last `prune_check.py --write` that removed an entry from the file |
| `stress` | `source` or `rules`, as above |
| `reasons` | a map from each word of the TSV file to its reason class |
| `reason_basis` | a map from each reason class in use, other than `unclassified`, to the evidence for it |
| `citations` | exception files only: a map from each word to its citation |
| `gaps` | patch files only: a map from each word to its gap |

The allowed tiers are `expert-human`, `lexicon-derived`, `crowd-scraped`, `lexicon-unverified` and `machine-generated`. These are the o2i tiers that can gate a quality decision. A silver set, such as LLM output, cannot supply entries, and neither can the output of a system that o2i benchmarks against. A word row that no dictionary supports has the tier `machine-generated`, also in a file with another tier, and its citation says so ([building](building.md#merge-the-word-rows)).

In `reasons`, `citations` and `gaps`, the key `*` holds the value of each word that the map does not name (`schema.EVERY_WORD`). A large file then needs one value, not one line per word. A word that has its own key takes its own value. For example, this sidecar fragment gives one gap to each patch of the file, and another gap to `yacht`:

```json
{
 "reasons": {"*": "unclassified"},
 "gaps": {"*": "lead: en-GB spelling rules not audited", "yacht": "lead: en-GB ⟨ch⟩"}
}
```

`*` is not a word, so it never clashes with an entry. `prune_check.py --write` removes the keys of a word that it removes, and keeps `*`.

In `reasons`, `citations` and `gaps`, the key `*` holds the value of each word that the map does not name (`schema.EVERY_WORD`). A large file then needs one value, not one line per word. A word that has its own key takes its own value. For example, this sidecar fragment gives one gap to each patch of the file, and another gap to `yacht`:

```json
{
 "reasons": {"*": "unclassified"},
 "gaps": {"*": "lead: en-GB spelling rules not audited", "yacht": "lead: en-GB ⟨ch⟩"}
}
```

`*` is not a word, so it never clashes with an entry. `prune_check.py --write` removes the keys of a word that it removes, and keeps `*`.

The reason classes are `loanword`, `proper_noun`, `lexical_stress`, `irregular`, `acronym`, `homograph_default` and `unclassified`. The build assigns `acronym` and `proper_noun` from the capital letters of the source headword. In the `pt-PT` and `pt-BR` files it also assigns three classes from other evidence. A word with a loan spelling, such as ⟨k w y⟩ or a final ⟨t⟩, is `loanword`. A `pt-BR` word that the NILC file tags `N+Pr` on every line is `proper_noun`. Any other exception is `irregular`, because its citation names a source that states its class ([kinds](kinds.md)). The build gives every other word `unclassified`. For an `unclassified` entry, the kind and its note in `citations` or `gaps` carry the reason. Known limit: the `loanword` class rests on the spelling only. A loan in native spelling keeps its other class.

A sidecar can hold more keys, and the schema does not check them. The `en-GB` files have `wikipron_rows`: the URL, sha256, license and tier of the WikiPron file, and the list of the words whose reading comes from it. `source_sha256`, the sha256 of the file that `source_url` names, is in the `en-GB` and `en-US` files. The WikiPron sidecars under `sources/en-GB/wikipron/` have these:

| Key | Content |
| :--- | :--- |
| `source_sha256` | the sha256 of the source file that `source_url` names |
| `agreement_source` | the second source that chooses among the readings of a word: its name, version, URL, sha256, licence, accent, and the comparison that decides agreement |
| `confirmation` | a map from each word of the TSV file to the basis of its entry: `second_source`, `single_reading` or, in nl-NL, `plural_of_singular` |
| `confirmation_basis` | a map from each value of `confirmation` to what it states |

A `second_source` entry agrees with a stressed reading of the second source. A `single_reading` entry is the one reading that the source gives for the word, the second source has no line for the word, and no second source checked the reading. [en-GB](languages/en-GB.md) states the selection.

The `pt-PT` files have `lexical_classes`. It gives the class of each word whose only difference from the rules is lexical, and the second sources that agree with its reading. The `pt-BR` files have `wiktionary_readings`, which lists the words whose reading comes from pt.wiktionary and not from the NILC file.

The `nl-NL` exception file has `wiktionary_rows`: the license and the count of the rows from Wiktionary, and `scope`, a map from each such word to the use that its reading covers, for example one word of a multiword noun, or a name read as in its own language. The `nl-NL` files also have `agreement_source`, `confirmation`, `confirmation_basis`, `source_sha256` and `licence_statement`.

## Fragments

A lexicon gives the reading of a whole word, so it does not help with a compound or an inflected form that it does not list. A fragment gives the o2i engine word data that its rules use. `data/fragments/<language>.json` is an IR fragment. Sections 3.5.2 to 3.5.6 of the o2i IR document describe its parts:

| Part | Content |
| :--- | :--- |
| `stress` | the stress of words and of compounds |
| `allophony` | the sound rules that name stems: Dutch ⟨tie⟩ is [tsi] in each word that contains *politie* |
| `compounds` | the words that keep their reading at the end of a compound (`last_parts`), and the sounds at the seam (`joins`): Dutch *politiemensen* ends in the reading of *mensen* |
| `composition` | the first parts of compounds, and the letters that can start the second part |
| `respell` | the spelling changes before the rules read a word: a Dutch compound without its obligatory hyphen gets it back (*studieuur*, *studie-uur*). `G2P.transcribe` runs them, and a row of the lexicon needs the changed spelling |
| `sandhi` | the sound changes that depend on the next word or on a pause: a Dutch particle has its stress mark before a pause (*het licht aan*) |
| `syllable` | the written divisions that a stem fixes: *work-shop* and *talk-show* keep the ⟨sh⟩ of the loan |

The `stress` part has these keys:

| Key | Content |
| :--- | :--- |
| `stress_words` | the stressed syllable of a word, which its inflected forms keep |
| `compound_parts`, `compound_links` | the parts of Dutch compounds, and the letters that link them |
| `compound_first_parts` | the words that begin a compound and give it their stress: the number of the stressed syllable, from the start of the word |
| `derivation_endings` | the endings after such a word that make a derivation, not a compound |
| `second_stress_beginnings` | the beginnings of the words with the stress on the second syllable |
| `cliticless_words` | the function words that have no stress mark in a sentence |
| the lists of endings | the endings that place the stress, and the endings that leave it in its place |

`langs` names each code that the fragment serves, a language and its regional specs. The sidecar `<language>.meta.json` gives the license, the source and the number of entries, and `source_notes` names the file with the page or the count for the entries. A new code goes in `langs`, in the sidecar and in the entry points of `pyproject.toml`.

A key of the `stress` part and the `composition` part replace the same key of the spec. So each list holds the entries of the spec too.

An `allophony` row has the keys of a rule in `allophone_rules` of a spec, with its source. `before` names the rule of the spec that the row goes in front of, and `langs` limits the row to some codes. The row adds to the rules of the spec, so its `id` must not be in the spec.

A word in `last_parts` also protects the words that end in it: the engine never divides a word of the list. So *schotel* is in the list, and *kipschotel* does not end in *hotel*. Put a word in the list when its sound in a compound is the sound of the word alone. Leave it out when verbs end in the same letters: *delen* also ends *verdelen*, so *lichaamsdelen* has a row in `word_rows.tsv`.

### A stem or a word

Put a stem in an `allophony` row when its sound stays the same in the compounds and the derived words that contain it. A lexicon row reads one word only, and no dictionary lists each compound: a row for *functie* does not read *functiegroep*. Put a word in `word_rows.tsv` when only that word has the sound.

Before you move a stem from a fragment to a lexicon, compare the readings of compounds and of dictionary words that no lexicon lists, with the published packages and with the change. A stem that makes as many dictionary words worse as better does not go in a fragment: English *haven* gives *haven't* the vowel of *haven*.

## Entry points

The package declares one entry point per code in three groups. o2i reads them only when a caller asks for a packaged lexicon.

| Group | Loads | Read by |
| :--- | :--- | :--- |
| `orthography2ipa.lexicons` | `o2i_lexicons:tsv_path` | `packaged_lexicon(code)` |
| `orthography2ipa.lexicon_patches` | `o2i_lexicons:patch_tsv_path` | `packaged_lexicon(code, patches=True)` |
| `orthography2ipa.fragments` | `o2i_lexicons:fragment_path` | `packaged_fragments(code)` |

o2i calls the loaded function with the name of the entry point, and the function returns the path of the TSV file. `packaged_lexicon` resolves the code first, so `pt` reaches `pt-PT`, and `pt-br` reaches `pt-BR`. A regional code inherits the lexicon of its parent, unless its spec sets `lexicon_base` to `false`. [Regional varieties](languages/regional.md) describes the files of the regional codes.

## Python API

The package also gives direct access to its files:

```python
import o2i_lexicons

o2i_lexicons.available_codes()            # the codes with an exception file
o2i_lexicons.available_codes("patch")     # the codes with a patch file
o2i_lexicons.tsv_path("en-GB")            # the exception file of a code
o2i_lexicons.patch_tsv_path("en-GB")      # the patch file of a code
o2i_lexicons.meta_path("en-GB")           # the sidecar of the exception file
o2i_lexicons.patch_meta_path("en-GB")     # the sidecar of the patch file
o2i_lexicons.load_meta("en-GB")           # that sidecar, parsed
o2i_lexicons.load_patch_meta("en-GB")     # the patch sidecar, parsed
```

`tsv_path` and `patch_tsv_path` raise `LookupError` when no file, or more than one file, is packaged for the code. They also raise it for a code that is not a single directory name, such as `patches/en-GB` or `../en-GB`, so that one function cannot reach the file of the other kind.

---
[← Exceptions and patches](kinds.md) · [Home](index.md) · [en-GB →](languages/en-GB.md)

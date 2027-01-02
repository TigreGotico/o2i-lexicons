# o2i-lexicons documentation

<!-- agent-hint
covers: the reading order of every documentation page
source: `docs/`
generated: no
verify: diff <(ls docs/*.md docs/languages/*.md | sed 's|^docs/||' | grep -v '^index.md$' | sort) <(grep -oP '\]\(\K[^)#]+\.md(?=\))' docs/index.md | grep -v -e '^http' -e '^\.\./' | sort)
see: `README.md`, `AGENTS.md`
-->

o2i-lexicons ships per-language lexicons for [orthography2ipa](https://github.com/TigreGotico/orthography2ipa) (o2i). The [README](../README.md) shows how to install the package and give a lexicon to an engine. These pages hold the detail.

Read the pages in this order:

1. [Exceptions and patches](kinds.md): the two kinds of entry, which kind wins, and how the package drops a patch when its rule lands.
2. [Data format](data-format.md): the TSV files, the `.meta.json` sidecars, the entry points and the Python API.
3. [en-GB](languages/en-GB.md): the Britfone readings, the WikiPron rows and the Received Pronunciation target.
4. [en-US](languages/en-US.md): the CMUdict readings and the General American target.
5. [pt-BR](languages/pt-BR.md): the NILC data and the map to the `pt-BR` norm.
6. [pt-PT](languages/pt-PT.md): the Infopédia data and the map to the `pt-PT` norm.
7. [nl-NL](languages/nl-NL.md): the INT data, the WikiPron check and the map to the `nl-NL` spec notation.
8. [English names in Dutch](languages/nl-english-names.md): the sound table, its sources and the script.
9. [it-IT](languages/it-IT.md): the CLIPS data for the vowel height and the stress that Italian spelling does not show.
10. [fr-FR](languages/fr-FR.md): the Lexique data for the mute verb ending ⟨-ent⟩, the cited words with a letter that the rules read wrong, and the stems with a sound of their own.
11. [Regional varieties](languages/regional.md): the fragments and lexicons of the regional specs.
12. [Building and pruning](building.md): the build, measure and prune scripts, their inputs, and the CI jobs.
13. [Rule leads](leads.md): the spelling patterns that the patch gaps name, with their evidence, and the leads that wait for a source.
14. [Contributing](contributing.md): how to add or correct an entry, and when an entry is a patch.

The o2i side of the contract is in the o2i [lexicon guide](https://github.com/TigreGotico/orthography2ipa/blob/dev/docs/guide/lexicon.md).

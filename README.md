# o2i-lexicons

<!-- agent-hint
covers: what the package does, how to install it and how to hand a packaged lexicon to an engine
source: `o2i_lexicons/__init__.py`, `pyproject.toml`, `o2i_lexicons/data/`
generated: no
verify: diff <(sed -n '/^\x60\x60\x60python/,/^\x60\x60\x60/p' README.md | grep -vP '^\x60{3}' | python -I -) <(grep -oP 'print\(.*\)\s+# \K.*' README.md)
see: `docs/index.md`, `docs/kinds.md`
-->

o2i-lexicons ships pronunciation data for [orthography2ipa](https://github.com/TigreGotico/orthography2ipa) (o2i). Each lexicon holds words that the o2i rules transcribe wrong, with the source of each reading. The package changes no output when you install it. You give a lexicon to an engine in code.

## Install

```bash
uv pip install --prerelease=allow o2i-lexicons
```

The project publishes alpha releases, so the install needs `--prerelease=allow`.

## Usage

```python
from orthography2ipa import G2P, Pipeline, packaged_lexicon

g2p = G2P("pt-BR", pipeline=Pipeline(lexicon=packaged_lexicon("pt-BR")))
print(g2p.transcribe("afeto"))    # aˈfɛtu

g2p = G2P("pt-BR", pipeline=Pipeline(lexicon=packaged_lexicon("pt-BR", patches=True)))
print(g2p.transcribe("colocam"))  # koˈlɔkɐ̃w̃
```

The rules alone give `aˈfetu` for `afeto`.

Dutch, Italian, English, Portuguese and French also have a fragment: the stress of words, the parts of compounds and the sounds of listed stems, which the rules use for words that no lexicon lists. The French one holds stems only. A fragment serves the regional specs too:

```python
from orthography2ipa import packaged_fragments

g2p = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL", patches=True),
                                     fragments=packaged_fragments("nl-NL")))
```

## Exceptions and patches

An exception is a word that no spelling rule can reach, and it carries a citation. `packaged_lexicon(code)` always returns the exceptions. A patch is a word that a rule could reach but that the rules do not read right yet. Each patch records its gap, and a patch leaves the package when its rule lands. You get the patches only with `patches=True`. [docs/kinds.md](docs/kinds.md) states the full contract.

## Languages

| Code | Source | Page |
| :--- | :--- | :--- |
| `en-GB` | [Britfone](https://github.com/JoseLlarena/Britfone) 3.0.1, and [WikiPron](https://github.com/CUNY-CL/wikipron), from Wiktionary, for the words that Britfone lacks | [docs/languages/en-GB.md](docs/languages/en-GB.md) |
| `en-US` | the [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict) | [docs/languages/en-US.md](docs/languages/en-US.md) |
| `pt-BR` | the NILC Aeiouadô training file | [docs/languages/pt-BR.md](docs/languages/pt-BR.md) |
| `pt-PT` | the Infopédia rows of portuguese-unified-pronunciation-lexicon | [docs/languages/pt-PT.md](docs/languages/pt-PT.md) |
| `nl-NL` | the INT pronunciations of ipa-dict, checked against WikiPron | [docs/languages/nl-NL.md](docs/languages/nl-NL.md) |
| `it-IT` | the CLIPS Italian lexicon, checked against [WikiPron](https://github.com/CUNY-CL/wikipron) | [docs/languages/it-IT.md](docs/languages/it-IT.md) |
| `fr-FR` | [Lexique](http://www.lexique.org/) 3.83, checked against [WikiPron](https://github.com/CUNY-CL/wikipron), and words with a citation of the TLFi, Martinon (1913), WikiPron or the French Wiktionary | [docs/languages/fr-FR.md](docs/languages/fr-FR.md) |
| 52 regional codes, such as `nl-BE`, `en-AU`, `pt-AO` and `it-IT-x-roma` | the readings of the national lexicon, with the sounds of the variety | [docs/languages/regional.md](docs/languages/regional.md) |

## Documentation

[docs/index.md](docs/index.md) is the entry point. It links the file format, the build scripts and the rules for contributors.

## License

The code is Apache-2.0. Each data file keeps the license of its source, which its `.meta.json` sidecar names. The data files are CC BY-SA 4.0, except the en-US files, which are BSD 2-Clause, from CMUdict, and the nl-NL patch file, which is CC BY 4.0. The en-GB files hold MIT readings from Britfone and CC BY-SA 4.0 readings from Wiktionary, and take CC BY-SA 4.0. The pt-BR files also keep the BSD notice of the NILC data in `LICENSE.nilc`. The pt-PT readings, some pt-BR rows and some files under `sources/` come from [Infopédia](https://www.infopedia.pt/), the dictionary of Porto Editora. `CREDITS.infopedia` beside the files gives the credit. `LICENSE.int` beside the nl-NL files names the Instituut voor de Nederlandse Taal, the source of those readings. A regional file keeps the license of the national file that it starts from, and the notice or credit stands beside the national file. A `LICENSE.wiktionary` file stands beside the readings that come from Wiktionary.

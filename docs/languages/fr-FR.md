# fr-FR

<!-- agent-hint
covers: how the fr-FR lexicon is built from Lexique 3.83, its cited word rows, and the French fragment
source: `scripts/build_french_lexicon.py`, `sources/fr-FR/word_rows.tsv`, `o2i_lexicons/data/fragments/fr.json`, `o2i_lexicons/data/patches/fr-FR/lexique.meta.json`
generated: no
verify: python -m pytest -q tests/test_french_lexicon.py tests/test_packaged.py
see: `docs/kinds.md`, `docs/building.md`
-->

The `fr-FR` lexicon serves the o2i `fr-FR` spec. Each kind has one file, `lexique.tsv`. The patch file holds the words of Lexique, and the exception file holds the word rows.

French spelling does not show whether a final ⟨-ent⟩ is mute. It is mute in a verb form (ils viennent) and a nasal vowel in a noun or an adjective (un client). The o2i rules read the mute ending after a pronoun. After a noun (les parents aiment) only the class of the word decides, and Lexique gives that class.

## Sources

The readings come from [Lexique](http://www.lexique.org/) 3.83 (New, Pallier, Brysbaert and Ferrand 2004), under CC BY-SA 4.0. The sidecar field `source_url` names the file, and `source_sha256` gives its sha256.

The build checks them against [WikiPron](https://github.com/CUNY-CL/wikipron), file `fra_latn_broad.tsv`, CC BY-SA 4.0. `CHECK_URL` and `CHECK_SHA256` in the build script name the revision.

## What an entry takes from Lexique

`to_ipa` puts the Lexique codes in the spec symbols. A word gets an entry only when the rules differ from Lexique in more than a free variant (`fold`). The free variants are:

- a schwa that can be dropped (petite)
- the height of ⟨e o eu⟩, and [a] for [ɑ]
- a glide or its vowel (lion)
- one consonant or two (illégal)
- [ɛ̃] or [œ̃] (un)

Before the last vowel, an entry keeps the variant of the rules (`to_spec`), so that commencent [kɔmɑ̃s] has the first vowel of commence. The last vowel is that of Lexique. A schwa that Lexique drops comes back between two consonants (rejetèrent), but not next to a vowel or after a vowel that the rules misread: interviewé is [ɛ̃tɛʁvjuve].

Each entry is a patch ([kinds](../kinds.md)), because Lexique does not state why the spelling misses the reading. To read the verb forms, load the patches: `packaged_lexicon("fr-FR", patches=True)`.

Lexique writes ⟨oe⟩ for ⟨œ⟩. The build gives each such word an entry with the ligature too (fœtus, phœnix). It gives no entry to a word with a hyphen, so belle-sœur and chef-d'œuvre are cited rows. The word hors-d'œuvre has no row, because the rules read it right. With a row, the engine does not see that its ⟨h⟩ blocks the liaison (les hors-d'œuvre).

## Words with no entry

- A word that the rules read right, both with the French fragment and without it.
- A word of the spec's `word_exceptions`.
- A homograph, a word with two different readings in Lexique, such as couvent and excellent. A word of `lexicon_build.HOMOGRAPHS` is a homograph too: logos is the noun of philosophy [lɔɡɔs] and the plural of logo, and pub is a bar [pœb] and the short form of publicité [pyb].
- A word for which WikiPron has the reading of the rules. Lexique is wrong, or the word has a second reading that Lexique lacks (tous, jean). `CHECK_WORDS` adds a word that WikiPron lacks (sévillane, bienfaisante). A plural in ⟨-s⟩ that WikiPron lacks is checked with its singular. When WikiPron confirms the Lexique reading of the singular, the plural takes it: Lexique has [bjɑ̃fəzɑ̃] for bienfaisants and [kukiz] for cookies. This check does not apply to a verb form in ⟨-ent⟩ or ⟨-ions⟩, because WikiPron reads some of them as nouns.
- An abbreviation that Lexique reads in full (mme).
- A word with a sound outside the spec inventory.

## The word rows

`sources/fr-FR/word_rows.tsv` holds frequent words with a letter that the spelling rules read wrong. Examples are a mute final consonant (fusil), a hard ⟨ch⟩ (orchestre), a sounded ⟨r⟩ (univers), a sounded ⟨qu⟩ (équateur) and a loan (week-end). [Merge the word rows](../building.md#merge-the-word-rows) describes the file.

Each row cites one of these sources, and the citation quotes the reading of the dictionary:

| Source | Use |
| :--- | :--- |
| *Trésor de la langue française informatisé* (TLFi), section Prononciation | the first reading, for a word on which Lexique agrees |
| Martinon, *Comment on prononce le français* (1913), with the page | the names of towns, and a second source |
| WikiPron | the names of products, recent loans, and first names (Solenn, Nolwenn) |
| French Wiktionary, with the revision | first names that WikiPron lacks (Rozenn, Maïwenn), and loans, compounds and forms that the TLFi lacks (country, chum, quadrupla, États-Unis) |

A reading in brackets in the TLFi can have a length mark, a [ɑ] or a sound that some speakers drop. The row has the symbols of the spec, with no length and with [a]. When the TLFi puts a sound in parentheses, the row has the reading of Lexique.

Two homographs have a row, because the rules give neither of their readings. The row has the reading that is more frequent in Lexique, with the reason `homograph_default`: booster is the noun [bustœʁ] and squatter is the verb [skwate].

The engine reads each part of a word with a hyphen with the lexicon. So a row for the first part can break the whole word: porc is [pɔʁ], and porc-épic has a row of its own, [pɔʁkepik].

## The stems

`o2i_lexicons/data/fragments/fr.json` is the French [fragment](../data-format.md#fragments). It holds the sounds that belong to a stem, so it also reads the derived words that no lexicon lists. An o2i spec holds no list of stems.

| Stems | Sound | Example |
| :--- | :--- | :--- |
| ville, mille, tranquille | ⟨ill⟩ is [il] | village, Tocqueville, million, but cheville, Séville, novillero [j] |
| damner | the ⟨m⟩ is mute and the vowel is oral | condamner [kɔ̃dane] |
| baptême, septième, exempter, prompt, sculpter | the ⟨p⟩ is mute | baptiser, but exemption [p] |
| aiguille, linguiste | the ⟨u⟩ is [ɥ] | linguistique |
| solennel, femmelette | the ⟨e⟩ is [a] | solennité, but the names Solenn and Solenne [ɛ] |
| initier | the ⟨t⟩ is [s] | initiative |
| the final ⟨-enn⟩ of Breton first names | [ɛn], not nasal | Tifenn, Rozenn |

The source is Martinon (1913), and each row gives the page. The rows for ⟨-enn⟩ cite WikiPron and the French Wiktionary. `sources/fr-FR/stem_sources.txt` gives the words of Lexique that a stem reads wrong. The fragment serves `fr-FR` and its regional specs `fr-BE`, `fr-CA`, `fr-CH`, `fr-CI` and `fr-FR-x-midi`. No source for a variety was read, so a regional spec reads the stems as `fr-FR` does.

## The liaisons

The `sandhi` part of the fragment links an adjective with the noun after it. An o2i spec holds the liaisons of the closed classes (les amis, très utile). The adjectives are words, so their rows are here.

| Left word | Link | Example |
| :--- | :--- | :--- |
| a plural adjective before a word in ⟨-s⟩, ⟨-x⟩ or ⟨-z⟩ | [z] | petits enfants [pətiz‿ɑ̃fɑ̃] |
| gros, mauvais, vieux before a noun of the list | [z] | gros arbre [ɡʁoz‿aʁbʁ], vieux amis |
| bas before étage or âge | [z] | bas étage |
| certain, lointain, plein, prochain, ancien, vain, vilain before a noun of the list | [n], with an oral vowel | plein air [plɛn‿ɛʁ] |
| moyen before âge | [n], with an oral vowel | Moyen Âge [mwajɛn‿ɑʒ] |

The sources are Martinon (1913), the liaison pages of the Office québécois de la langue française (2024) and Tsedryk (2023). `sources/fr-FR/stem_sources.txt` gives the page for each row. There is no link before a function word (gros et laid) or an aspirate ⟨h⟩ (petits héros).

Most of these adjectives are nouns too, and a noun does not link with its verb: le gros arrive is [lə ɡʁo aʁiv]. The spelling does not show that arrive is a verb and arbre a noun. So two rules have a list of 777 noun forms. `liaison_nouns` in `scripts/french_liaison_nouns.py` takes them from Lexique 3.83 by frequency and part of speech. When a word is not in the list, there is no link, because a missing link is a smaller error than a wrong one.

What the rules still get wrong:

- No link before a noun that is rare, or that is often a verb form: un ancien employé.
- No link before a second adjective: un gros énorme chat, un certain étrange sourire.
- A wrong link before a noun of the list that is used as a verb: le gros échange ses billes, l'ancien élève la voix.
- A plural noun links with the plural adjective or participle after it: les petits assis [le pətiz‿asi]. The OQLF calls this liaison optional.

The rules of a fragment come after the rules of the spec. When the adjective ends in a consonant that the spec links first, it gets no [z]: grandes amies is [ɡʁɑ̃d‿ami] and autres idées is [otʁ‿ide].

A compound with an inner liaison is a word row: peut-être [pøtɛtʁ], avant-hier, guet-apens, vis-à-vis, États-Unis [etazyni], Champs-Élysées, Moyen-Orient.

```python
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon

g2p = G2P("fr-FR", pipeline=Pipeline(lexicon=packaged_lexicon("fr-FR", patches=True),
                                     fragments=packaged_fragments("fr-FR")))
g2p.transcribe("un village")  # œ̃ vilaʒ
```

## Build

```bash
python scripts/build_french_lexicon.py --dictionary Lexique383.tsv
python scripts/word_rows.py fr-FR
python scripts/french_liaison_nouns.py --dictionary Lexique383.tsv
```

`--dictionary` is the file at `source_url`. The scripts stop when its sha256 is another one. `french_liaison_nouns.py` writes the list of nouns into the fragment, and not into the lexicon. `--report` writes the counts, the homographs and the words that WikiPron refutes.

---
[← it-IT](it-IT.md) · [Home](../index.md) · [Regional varieties →](regional.md)

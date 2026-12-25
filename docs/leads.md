# Rule leads

<!-- agent-hint
covers: the spelling patterns that patch gaps name and the leads that wait for a source
source: `o2i_lexicons/data/patches/*/*.meta.json`, `scripts/entry_kinds.py`
generated: no
verify: python scripts/prune_check.py
see: `docs/kinds.md`, `docs/contributing.md`
-->

A lead is a spelling pattern that a group of words shares, together with one error of the o2i rules at that pattern. A lead is a candidate for an o2i rule. When a rule with a cited source lands, `prune_check.py` finds the patches that the rules now read right, and they leave the package ([kinds](kinds.md)).

A patch states its lead in its gap. A long lead has a section on this page, and the gap names it as `docs/leads.md § <section>`. A short lead is written into the gap itself. The last part of this page lists the leads that no entry carries yet, because each one waits for a source or for a change in the build.

The Infopédia counts on this page come from the pt-PT Infopédia rows of the portuguese_unified lexicon, the source of the pt-PT files: 93,979 single words, first reading only. The rules readings come from orthography2ipa 7.122.23a2 with an empty lexicon. The entry counts are the entries of the files in this package.

## pt-PT sections that gaps name

### word-initial e

The word starts with a learned first element under an unstressed ⟨e⟩ in an open syllable: eco-, epi-, equi-, eritr-, etil-, etol-, ego-, endo- or ecto- (`entry_kinds.LEARNED_E`). The rules give [i], the value that Mateus & d'Andrade (1998, p. 26 (b)) give a word-initial /e ɛ/ with no coda. Cunha & Cintra (p. 53) state that the unstressed vowels of learned words (cultismos) do not reduce.

| Initial vowel in the entry | Entries | Examples |
| :--- | ---: | :--- |
| [e] | 95 | epibolia, epicanto, epiciclo, epicureu |
| [ɛ] | 27 | ecologia, ecológico, epiblasto, epicamente |

The 122 entries need a rule that knows the learned elements and the value of each one.

### coda l

orthography2ipa#2213 gives an unstressed ⟨a e o⟩ before a ⟨l⟩ that closes the syllable a full vowel: [a], [ɛ], [o]. Its source is Cunha & Cintra (p. 53). In 42 entries, Infopédia gives another full vowel in that slot.

| Rules | Entry | Entries | Examples |
| :--- | :--- | ---: | :--- |
| [o] | [ɔ] | 26 | acolpado, colportagem, folclore, golpada |
| [o] | [u] | 10 | boldreguice, polvorosa, solfatara, toldeia |
| [ɛ] | [e] | 5 | carregável, felpado, felpar |
| [a] | [ɐ] | 1 | albuminólise |

The words in golp- keep the stressed [ɔ] of golpe, and the words in folclor- come from the English loan folklore. These families are leads for a derivation rule.

### learned words

An unstressed vowel before a ⟨c⟩ or ⟨p⟩ that AO90 dropped (ativo from activo, afetar from afectar) is not a lead. The Nota Explicativa of AO90, 4.2 b), states that the mute consonant does not decide that vowel: open pretonic vowels stand with no mark (corar, padeiro), and the vowel of accionar and actual reduces beside the consonant. So the AO90 spelling does not show the vowel, and its entries are exceptions with the citation `AO90 Base IV 1.º b) c); AO90 Nota Explicativa 4.1, 4.2 b)`. The files hold no patch with this gap. [pt-PT](languages/pt-PT.md) quotes the clause.

| Rules | Entry | Slots | Examples |
| :--- | :--- | ---: | :--- |
| [ɨ] | [ɛ] | 217 | adjetivo, afetar, receção, respetivo |
| [ɐ] | [a] | 70 | ativo, ator, fratura |
| [u] | [ɔ] | 6 | adotar, adotivo |

### Entries in ⟨-oide⟩

Infopédia gives the open diphthong [ɔj] in 198 of the 198 words in a stressed ⟨-oide⟩. orthography2ipa#2250 reads this ending, so the files hold no entry with this gap.

### Entries in ⟨-dora⟩

Infopédia gives the close [o] in 66 of the 71 words in a stressed ⟨-dora⟩. orthography2ipa#2251 reads this ending and ⟨-tora -sora⟩, so the files hold no entry with this gap.

## pt-PT leads that a gap states

### Stressed endings

An ending is a lead when its stressed vowel takes one value in at least 90% of at least 25 single-word Infopédia rows (`entry_kinds.DOMINANT_ENDINGS`). The counts below are the paroxytone words of each ending, where the stress falls on the vowel of the ending.

| Ending | Value | Infopédia | Entries |
| :--- | :--- | ---: | ---: |
| ⟨-orro⟩ | [o] | 29 of 29 | 13 |
| ⟨-osto⟩ | [o] | 33 of 33 | 16 |
| ⟨-ostro⟩ | [o] | 28 of 28 | 23 |
| ⟨-olho⟩ | [o] | 42 of 46 | 21 |
| ⟨-oma⟩ | [o] | 134 of 135 | 1 |
| ⟨-eno⟩ | [e] | 154 of 160 | 2 |
| ⟨-edo⟩ | [e] | 64 of 68 | 54 |
| ⟨-queta⟩ | [e] | 27 of 29 | 24 |
| ⟨-eso⟩ | [e] | 26 of 28 | 11 |
| ⟨-eca⟩ | [ɛ] | 110 of 110 | 1 |
| ⟨-ose⟩ | [ɔ] | 286 of 297 | 1 |

The rules read the stressed vowel of ⟨-ona⟩ and ⟨-ena⟩ (Infopédia gives [o] in 125 of 130 words and [e] in 88 of 90), and most of ⟨-oma⟩ and ⟨-eno⟩, so the files hold no entry with a gap that names ⟨-ona⟩ or ⟨-ena⟩. The entries that remain in ⟨-oma⟩ and ⟨-eno⟩ are words in a learned initial ⟨e⟩ (the section word-initial e).

### Other gaps

| Gap | Entries | Evidence |
| :--- | ---: | :--- |
| an unstressed ⟨a⟩ before a coda stop keeps [a] | 74 | orthography2ipa#2218 opens ⟨e o⟩ before a stop and a consonant (Cunha & Cintra pp. 53 and 88) and leaves ⟨a⟩ out |
| the source reduces a vowel before a coda stop that orthography2ipa#2218 keeps full | 18 | Infopédia gives [ɨ] or [u] where the rule gives [ɛ] or [ɔ] |
| the source has a close mid vowel before a coda stop | 2 | Infopédia gives [e] or [o] where the rule gives [ɛ] or [ɔ] |
| the stems honest- and honor- take an initial [u] | 11 | Infopédia gives an initial [u] in 11 of the 12 words of the two stems |
| Mateus & d'Andrade 1998 p. 26 (b): [i] with no coda | 2 | ebrié and ebriés, where Infopédia gives the [i] of the page |
| the ⟨m⟩ of ⟨mn⟩ | 3 | AO90 Base IV 2.º: "Conservam-se ou eliminam-se, facultativamente, quando se proferem numa pronúncia culta [...] o m da sequência mn, em amnistia, amnistiar, indemne, indemnidade, indemnizar". The entries indemnidade, indemnizar and indemnização pronounce the [m], and the rules drop it |
| a doubled consonant letter | 2 | lobby and zapping. Each Infopédia word with ⟨bb dd ff gg kk ll mm nn pp tt zz⟩ has one consonant there |
| an English loan spelling | 10 | antidumping, freelance, jogging, ketchup, puzzle, rap, shorts, skinhead, timing, windsurf. The gap names ⟨tch⟩, ⟨zz⟩ or a final ⟨-ing⟩ when the word has one, and Infopédia gives the reading |

Two gaps name no lead. `PT_STRESSED_E_PREPALATAL_CLOSE misfires` (10 entries) marks a stressed ⟨e⟩ before ⟨lh nh j ch⟩ where orthography2ipa#2215 gives [e] and Infopédia gives [ɛ]. `no lead: the rules miss the word outside every class and lead` (23 entries) marks a word with no pattern.

## pt-PT leads that no entry carries

### ⟨-oio⟩

The 18 Infopédia words in a stressed ⟨-oio⟩ split: [oj] in 10 (apoio, arroio, joio, poio) and [ɔj] in 8 (comboio, foio, loio, paloio). The spelling does not show the value. The 1945 Acordo, Base XVI, drops the acute of comboio "por idêntica falta de pronúncia uniforme". The rules give [oj] in all 18 words.

comboio is [ɔj] in Infopédia [kõˈbɔju], WikiPron pt-PT and the Portal da Língua Portuguesa Lisbon reading. The files hold it as an exception with the stressed-mid-vowel class. A word list in o2i can take it.

### Derivatives of an open ⟨oi⟩

The rules give [ɔj] in the 5 Infopédia words in ⟨-oicamente⟩ and ⟨-oicidade⟩: estoicamente, estoicidade, heroicamente, heroicidade and monozoicidade. orthography2ipa 7.122.25a2 has two rules for them. `PT_DERIV_OICAMENTE_OPEN` follows the 1945 Acordo, Base XXIII, which writes the grave accent of an open vowel in heròicamente. `PT_DERIV_OICIDADE_OPEN` follows Cunha & Cintra (p. 53): the stressed vowel of a simple word is not reduced, "em geral", in its derivatives. Infopédia gives [oj] in estoicismo, boicote and moicano, and the rules keep [oj] there. No entry holds these words.

The derivatives with an infix ⟨z⟩ stay a lead. Base XXIII writes bòiazinha, jòiazinha and heròizinho with the grave accent, but no reference dataset has such a word, so no rule can be tested for them.

### ⟨-iedade⟩

Infopédia has 39 words in ⟨-iedade⟩.

| First reading | Words | Examples |
| :--- | ---: | :--- |
| [jɛ] | 33 | ansiedade, notoriedade, piedade, seriedade |
| [jɐ] | 3 | espuriedade, saciedade, sociedade |
| [jə] | 2 | acessoriedade, compulsoriedade |
| [iɛ] | 1 | propriedade |

The rules give [iɨ] in all 39. At 85% the share is below the 90% of a stressed-ending lead, and no source read states the value. The files hold saciedade and sociedade as no-lead patches with [jɐ], and a [jɛ] rule would give the second Infopédia reading of sociedade.

A search for a source that states this vowel, or its cause, found none. Cunha & Cintra (*Nova Gramática do Português Contemporâneo*, p. 53) list the unstressed vowels that European Portuguese does not reduce. These are a vowel from the crasis of two identical vowels (padeiro), a vowel from an old diphthong (dourar), the vowels of learned words (actor, director, adopção), a word-initial ⟨o⟩ or ⟨e⟩, a vowel before a coda ⟨l⟩, and the stressed vowel of a simple word in its derivatives, mostly in ⟨-mente⟩ and ⟨-inho⟩. The ⟨e⟩ of ⟨-iedade⟩ is not the stressed vowel of its base (sócio, vário, pio). The learned-word clause gives no example in ⟨-iedade⟩, and other learned words in ⟨-idade⟩ reduce their pretonic ⟨e⟩: Infopédia gives celebridade [sələbriˈdad(ə)], serenidade [sərəniˈdad(ə)] and sinceridade [sĩsəriˈdad(ə)]. The abstract of Mateus & d'Andrade (D.E.L.T.A. 14(1), 1998, pp. 13-32) names onset clusters, epenthetic vowels and word-initial vowels; the full text was not read. Mateus & d'Andrade, *The Phonology of Portuguese* (2000), Barbosa, *Introdução ao Estudo da Fonologia e Morfologia do Português* (1994), and Vigário, *The Prosodic Word in European Portuguese* (2003), had no copy that could be read. This lead waits for one of these books.

### Nouns with a verb-form homograph

breja, brejo, estro, obra and relho have an open stressed vowel in Infopédia (ˈbrɛʒɐ, ˈɔbrɐ), and the rules give a close one. Each word is also a rhizotonic form of a verb (breger, estrar, obrar, relhar), and Cunha & Cintra (pp. 429-433) decide the stem vowel of such a verb form. So the build keeps each word a lead with no class, and the files hold the five words as no-lead patches. The verb rule gives the vowel of the verb form. It may not decide the vowel of the noun, so the build needs a part-of-speech test before it applies that rule.

### sequoia

Infopédia gives sequoia [səˈkɔjɐ], with ⟨qu⟩ as [k]. The rules give [sɨˈkwɔjɐ]. orthography2ipa#2265 reaches the [ɔj], so ⟨qu⟩ is the only difference. The files hold sequoia as a no-lead patch.

### Stress

These five words differ from Infopédia in stress only. The build compares the rules with a source reading without stress (`build_lexicon.py`), so it finds the rules right and keeps no entry for them. A comparison with stress would admit them on the agreement of WikiPron. WikiPron writes no stress, so that agreement does not test the stress.

| Word | Rules | Infopédia |
| :--- | :--- | :--- |
| angus | ɐ̃ˈɡuʃ | ˈɐ̃ɡuʃ |
| bantu | bɐ̃ˈtu | ˈbɐ̃tu |
| campus | kɐ̃ˈpuʃ | ˈkɐ̃puʃ |
| pãozinho | ˈpɐ̃w̃ziɲu | pɐ̃w̃ˈziɲu |
| wiki | wiˈki | ˈwiki |

Each one waits for a second source that marks stress.

## nl-NL sections that gaps name

Each nl-NL patch holds the INT reading of a word, checked as [nl-NL](languages/nl-NL.md) states. Its gap names the part of the reading where the rules differ. The `gaps` field of the sidecar holds the section of each patch.

### nl-NL stress

These patches differ from the rules in the stressed syllable only, as manier [maːˈniːɹ] for the rules [ˈmaːniːɹ].

### nl-NL stress and vowels

These patches differ in the stressed syllable and also in a sound, mostly the vowels that the stress selects.

### nl-NL schwa

These patches differ only where one reading has [ə] and the other a full vowel.

### nl-NL vowels

These patches differ in other vowels, such as their length or quality.

### nl-NL consonants

These patches differ in consonants only, such as a devoicing, a linking ⟨n⟩ or ⟨sj⟩ at a morpheme boundary.

### nl-NL vowels and consonants

These patches differ in vowels and in consonants, with the stressed syllable right.

### nl-NL plurals in ⟨'s⟩

These patches are plurals such as radio's, which the rules read with the wrong vowel or stress. The reading is the
reading of the singular and [s].

## pt-BR and English gaps

| Code | Gap | Entries |
| :--- | :--- | ---: |
| pt-BR | the stem vowel of a pt-BR preterite or imperfect form | 7 |
| pt-BR | the ⟨s⟩ of the prefix trans- before a vowel is [z] | 1 |
| pt-BR | an English loan spelling (sexy) | 1 |
| en-GB | en-GB spelling rules not audited | 10,856 |
| en-GB | en-GB inflection morphology | 123 |
| en-US | en-US spelling rules not audited | 84,449 |

The [pt-BR](languages/pt-BR.md), [en-GB](languages/en-GB.md) and [en-US](languages/en-US.md) pages give the detail.

---
[← Building and pruning](building.md) · [Home](index.md) · [Contributing →](contributing.md)

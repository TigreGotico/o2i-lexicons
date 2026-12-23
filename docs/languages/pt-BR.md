# pt-BR

<!-- agent-hint
covers: how the pt-BR lexicon is built from the NILC data and mapped to the pt-BR norm
source: `scripts/lexicon_build.py`, `scripts/pt_br_open_forms.py`, `scripts/strong_preterite_rows.py`, `scripts/pt_br_infopedia_assumed.py`, `o2i_lexicons/data/pt-BR/nilc.meta.json`
generated: no
verify: python -m pytest -q tests/test_lexicon_build.py tests/test_packaged.py tests/test_pt_br_open_vowels.py tests/test_strong_preterite.py tests/test_pt_br_infopedia_assumed.py
see: `docs/building.md`, `docs/leads.md`
-->

The `pt-BR` lexicon serves the o2i `pt-BR` spec. Its file is `nilc.tsv` in both kind directories.

## Source

Most readings come from `etc/unitex_sample_transcribed.txt`, the training file of the NILC [Aeiouadô](https://github.com/dash219/aeiouado_g2p) grapheme-to-phoneme converter. The sidecar field `source_url` names the file at a fixed commit. The o2i ladder places this file on the `expert-human` tier. The Aeiouadô README says that the converter follows the dialect of the city of São Paulo.

Some readings come from hand-typed Brazil lines of [pt.wiktionary](https://pt.wiktionary.org/). The sidecar field `wiktionary_readings` lists those words. The published Aeiouadô lexicon is machine output, and the build never takes a reading from it.

## From the NILC notation to the pt-BR norm

The NILC file transcribes São Paulo speech, and the `pt-BR` spec writes a broader norm. The entries go under `pt-BR` and not under `pt-BR-x-sp`, because the facts that the rules cannot reach are lexical, not regional. `lexicon_build.nilc_to_pt_br` writes each reading in the `pt-BR` norm before the build compares it with the rules:

| Feature | NILC file | `pt-BR` spec |
| :--- | :--- | :--- |
| Strong rhotic | [x] | [ʁ] |
| Coda rhotic | [x], and [ɣ] before a voiced sound | [ɾ] |
| Final vowels | [ɪ ʊ ə] | [i u ɐ] |

A word that differs from the rules only in these features is right under the rules, so it never becomes an entry.

## How the build selects an entry

A word that differs from the rules only in a fact that the spelling cannot show is a residual word. Three facts count: the height of a stressed mid vowel ([orthography2ipa#1824](https://github.com/TigreGotico/orthography2ipa/issues/1824)), ⟨x⟩ as [ks] (táxi, fixo), and ⟨qu gu⟩ with [w] before ⟨e i⟩ (frequente). A residual word never joins a lead.

A residual word stays a lead, with no entry, when a cited o2i rule decides the height of its stressed vowel. That is the case for a word that a `PT_LEX_CLOSE_*` or `PT_LEX_OPEN_*` rule lists, a written accent on ⟨é ê ó ô⟩, and a vowel before a nasal, which `BR_NASAL_STRESSED` closes (`lexicon_build.cited_rule_reason`).

Every other word must pass the tests of `screen_nilc` in `scripts/build_lexicon.py`:

1. The reading is of the same headword as the rules' reading.
2. The word is not a closed-class word.
3. The word is not a homograph with two readings by sense. A verb form and a noun with one spelling can differ in the stressed vowel. A word in the [bifonia](https://github.com/TigreGotico/bifonia) list of heterophonic homographs is out for the same reason.
4. A hand check did not find the reading wrong (`lexicon_build.KNOWN_SOURCE_DEFECTS`).
5. A second source gives the same reading: a pt.wiktionary Brazil line, [Michaelis](https://michaelis.uol.com.br/), or WikiPron pt-BR where it gives the word one reading.

Michaelis prints a broad notation, so it counts only for the stress and the height of the stressed vowel. Some Michaelis entries put the stress on the wrong vowel or print the reading of another word, so a Michaelis reading never supplies an entry. The build also takes the words that Michaelis and a pt.wiktionary Brazil line hold and the NILC file does not. The reading comes from pt.wiktionary, and it may differ from the rules only in the height of the stressed vowel.

## Open-vowel rows

The exception file also holds rows for words whose stressed ⟨e⟩ or ⟨o⟩ has no written accent and is open. The rules read such a vowel as close, so these words need a lexicon row ([orthography2ipa#2934](https://github.com/TigreGotico/orthography2ipa/issues/2934)). A word gets a row when all of these hold:

1. Michaelis gives the open vowel.
2. pt.wiktionary or the NILC file shows the open vowel too. A VOLP entry with no timbre mark does not count alone, because it is an absence of a mark, and VOLP marks no timbre before a nasal.
3. No source other than the Portal da Língua Portuguesa gives the other height, both heights, or two VOLP entries with different marks. The Portal rows of São Paulo and Rio count as one weak source, and a Portal row that gives both heights also keeps the word out.
4. The word is not a homograph: it is not in the bifonia list, and VOLP lists no other word of the same spelling with a mark.
5. The rules do not already read the word open, and the word is not in the exception file.

An inflected form has no Michaelis entry, because Michaelis lists headwords. Such a form, for example pode, quero, novos or olhos, gets a row when all of these hold:

1. Every Brazil reading of its en.wiktionary entry prints the open vowel. The row names the revision of the page.
2. The NILC file prints the open vowel too.
3. Tests 4 and 5 of the list above hold.

A headword that the NILC file and pt.wiktionary lack, such as correto, direto, dialeto and trajeto, gets a row with the source `Michaelis, en.wiktionary revision <number>` when all of these hold:

1. Michaelis gives the open vowel.
2. Every Brazil reading of its en.wiktionary entry prints the open vowel. The row names the revision of the page.
3. Tests 3, 4 and 5 of the first list hold.

A headword with no NILC line and no pt.wiktionary line, for example senhora, meteoro, delta, estresse and pote, gets a row in the same way: Michaelis gives the open vowel, and every Brazil reading of its en.wiktionary entry prints it. The row names the revision of the page. NILC prints both heights for senhora and embora. The rows follow the ruling of the maintainer, who accepts the Michaelis reading and the en.wiktionary Brazil lines against that NILC line. The row of senhora also names Aulete Digital (Rio), which prints «(se.nho.ra)[ó]». A headword with no NILC line, no pt.wiktionary line and no Michaelis line, and with a Brazil line in en.wiktionary that prints the open vowel, gets a row when a source that does not come from en.wiktionary prints it too. WikiPron pt-BR copies the en.wiktionary lines, so it does not count for this rule. Morna is such a headword. The en.wiktionary revision of morna is 93358383, and its Brazil lines print [ˈmɔʁ.nɐ]. The revision of Diego is 94588628, and its Brazil line prints «/d͡ʒiˈɛ.ɡu/», an explicit open é of the editor. The second source of morna is Aulete Digital (the entry morno prints «[Fem.: ó.Pl.: ó.]»), and WikiPron pt-BR prints `morna m ɔ ɾ n ɐ`. Diego is one named exception: it is a proper name, which the dictionaries do not list, so it has no second source. Its row stands on the en.wiktionary revision alone, because the editor of that revision wrote the open é into the respelling (`{{pt-IPA|[e:é]}}`), and no saved source prints another height. WikiPron pt-BR prints `Diego d͡ʒ i ɛ ɡ u`, which is a copy of that line. This rule admits no other word on en.wiktionary alone. Priberam, a European dictionary, prints «Feminino: morna |mó|. Plural: mornos |mó|.», and it is support only.

A headword with no Brazil line in en.wiktionary and no NILC or pt.wiktionary line gets a row when a Brazilian dictionary (Aulete Digital, Michaelis) prints the open vowel and no saved source prints another height. Enquete and mornos are such headwords, and ceratose has no such source and no row.

| Word | Reading | Source |
| :--- | :--- | :--- |
| morna | [ˈmɔɾnɐ] | en.wiktionary, WikiPron pt-BR and Aulete Digital, as above. The masculine morno keeps the close [o] and has no row. |
| mornos | [ˈmɔɾnus] | Aulete Digital, entry morno: «(mor.no)[ô]» and «[Pl.: ó.]». |
| mornas | [ˈmɔɾnɐs] | The regular plural of morna. |
| enquete | [ĩˈkɛt͡ʃi] | Aulete Digital: «enquete (en.que.te)[é] sf.1. Pesquisa de opinião». Michaelis prints [ẽˈkɛti]. |
| enquetes | [ĩˈkɛt͡ʃis] | The regular plural of enquete. |
| diego | [d͡ʒiˈɛɡu] | en.wiktionary revision 94588628 alone, the named exception above. |

The noun morna, the music of Cape Verde, has one reading on record, the open one. The key of a proper name is its lower-case spelling, and the engine looks a word up in lower case, so the row of diego reads for Diego. A proper noun has no plural row, and a plural has no plural row: `sources/pt-BR/form_base_overrides.tsv` marks diego and mornos with `-`. A noun that is also a verb form has a row when the verb form has the same height and a source: peça is also the present subjunctive of pedir, which has the open [ɛ] in peço and peça (WikiPron pt-BR; Cunha & Cintra p. 404 for the stem of the subjunctive and p. 434 for pedir).

The rows of a metaphony form cite Cunha & Cintra. Pages 197-198 list the nouns whose plural has the open vowel (esforço), and p. 267 lists the adjectives whose feminine has it (disposto, disposta). The source of a word that the pages do not print names the word that it follows and ends with `partial`: compostos follows posto and imposto, and exposta follows disposta.

A rhizotonic present form of a verb of the first conjugation gets a row with the source `rhizotonic form of <verb>; Cunha & Cintra p. 431`, such as injete, afeta, objetas and coleta. Cunha & Cintra give the stem vowel of these forms as open in Brazil: «contrapõem-se levo, levas, leva e levam, com e semiaberto [ɛ]» (p. 429), and «Seguem o modelo de levar os verbos da 1.ª conjugação que têm e gráfico no radical» (p. 431, Observações 1). The page gives three exceptions: the vowel is in the diphthong ⟨ei⟩ (cheiro), a nasal consonant follows it (remo), or a palatal consonant follows it (fecho, desejo). The verb chegar and its derivatives keep the close vowel (p. 431, Observações 2). The file reader accepts such a row only when all of these hold:

1. The verb ends in ⟨ar⟩, and the last vowel of its stem is a written ⟨e⟩ with only consonants after it.
2. The consonant after that ⟨e⟩ is not ⟨m⟩, ⟨n⟩, ⟨ch⟩, ⟨lh⟩, ⟨j⟩ or ⟨x⟩, the stem does not end in ⟨c⟩, ⟨ç⟩ or ⟨g⟩, and the verb is not chegar or a derivative of it.
3. The word is the stem with one of the endings o, as, a, am, e, es and em.
4. The reading is the rules output with only the stressed [e] set to [ɛ].

A form that is also a noun or an adjective with the close vowel gets no row: colete and coletes are forms of coletar and also the noun colete. The reader does not make this test. The person who adds the row makes it.

### Forms of an open row

Every open row has its regular plural, and every open masculine adjective in -o has its feminine and the plural of its feminine. The open vowel of a singular stays open in the plural, and the open vowel of a masculine stays open in its feminine. A form of a close masculine gets no row: espessa, the feminine of espesso, has none. `scripts/pt_br_open_forms.py` writes these rows into `sources/pt-BR/open_vowels.tsv`. The source of a plural is `regular plural of <word>`, and the source of a feminine is `feminine of <word>`. The reading is the rules reading of the form with the stressed vowel of the open row.

The base of a form is an open row of `open_vowels.tsv`, or an open row of the exception file that no input file made (foto, rocha, atleta, maior, nessa). The plural of a word in -a, -e or -o takes s, and the plural of a word in -r or -z takes es. A plural or a feminine needs a singular that is a noun or an adjective. When a pt-BR row of the unified lexicon gives a part of speech for the word and none is a noun, an adjective or a pronoun, the word has no form row, whatever NILC tags: perto is an adverb, so pertos has no row. `sources/pt-BR/form_base_overrides.tsv` (word, parts, source) comes first. It names a word class that a dictionary gives and the unified lexicon lacks. The unified lexicon tags exceto only as a preposition, and Aulete Digital lists it as a little-used adjective («adj. excetuado») and as a noun of law («s. m. (jur.)»), so exceto is a base and excetos has its row. The entry of Aulete marks the stressed vowel as open («exceto (ex.ce.to)[é]»), which is a second source of the vowel. When no pt-BR row gives a part of speech, the NILC tags and the Michaelis headword test decide. A word has no form row either when it is a proper noun, an adverb or a numeral with no noun reading, a verb form that Michaelis does not list as a headword, or a word with an irregular plural (qualquer). The feminine comes from the NILC line of the feminine, or from a Brazilian row of the masculine that the unified lexicon tags as an adjective. `sources/pt-BR/form_bases.tsv` holds the part of speech and the feminine of each base. `sources/pt-BR/form_homographs.tsv` holds each form that a Brazilian dictionary reads close.

A form that the homograph guard refuses gets no row: the guard refuses retas as a verb form with another height (infinitive reter). A form that a pt-BR file holds already keeps that row. A shipped row that the guard refuses stays: it is on `sources/homograph_rows_shipped.txt`. The file reader (`bl.read_open_vowels`) accepts a form row only when `pt_br_open_forms.forms_of` makes it from its open row.

### Rows that wait for a rule

A known misreading gets a row at once, and the row leaves the file when a release of orthography2ipa reads the word right. `scripts/prune_check.py` finds such a row. The source of the row ends in `rule pending in orthography2ipa`, and one source is enough for it.

The reader accepts two such sources: `value of x: WikiPron pt-BR; rule pending in orthography2ipa` and `height before ct/pt: WikiPron pt-BR; rule pending in orthography2ipa`. The file holds no row of them: the rules read the value of a written ⟨x⟩ (próximo [ˈpɾɔsimu], fixo [ˈfiksu], conexão [konekˈsɐ̃w̃]) and the open vowel before [ks], ⟨ct⟩ and ⟨pt⟩ (sexo [ˈsɛksu], intelecto [ĩteˈlɛkitu], adepta [aˈdɛpitɐ]), and the package needs a release of orthography2ipa that has those rules.

The reading is the rules output with only the stressed vowel set to the agreed height. It is never the Michaelis transcription. A Michaelis reading never supplies a row alone. The rows live in `sources/pt-BR/open_vowels.tsv`, one row per word with the word, the reading and the agreeing sources. The build merges that file into the exception file after its own rows. The height of a stressed mid vowel is lexical, so each row has the class citation of the other exceptions in the `citations` map. It stops when the build already emits a word of the file, in either file, or when the file lists a word twice. The sidecar field `open_vowel_rows` gives the revisions of the sources, the number of rows that each source confirms, and in `rows` the sources that agree for each word.

## Verb-form rows

The exception file also holds one row for each stem-stressed present form of a verb whose stressed stem vowel is open. The rules read such a vowel close, so a form such as pesam needs a row. The rows live in `sources/pt-BR/verb_forms.tsv`, one row per word with the word, the reading, the source and the verbs. The build merges that file into the exception file after the open-vowel rows (`--verb-forms`). `scripts/pt_br_verb_forms.py` makes the file from the verb list `sources/pt-BR/verb_infinitives.txt` (the pt-BR Michaelis headwords in -ar, -er and -ir that a row of any region tags VERB, in the dataset revision that its header names). The source of a row reads `stem-stressed form of <verb>: Cunha & Cintra pp. <pages>; rule pending in orthography2ipa`, and `scripts/prune_check.py` removes the row when the rules read the word right.

Cunha & Cintra (Nova Gramática do Português Contemporâneo) give the height of the stem vowel by conjugation:

| Class | Pages | The line | Rows |
| :--- | :--- | :--- | :--- |
| First conjugation, models levar and lograr | 430-431 | «contrapõem-se levo, levas, leva e levam, com e semiaberto [ɛ]» (p. 429); «Seguem o modelo de levar os verbos da 1.ª conjugação que têm e gráfico no radical» (p. 431); «Seguem o modelo de lograr os verbos da 1.ª conjugação que têm o gráfico no radical» (p. 431) | the forms in -o, -as, -a, -am, -e, -es, -em |
| Second conjugation, models dever and mover | 432 | the present indicative has «a vogal semiaberta [ɛ] e [ɔ] da 2.ª e 3.ª pessoas do singular e da 3.ª do plural»; the first person and the whole subjunctive keep the close vowel | the forms in -es, -e, -em |
| Third conjugation, models servir and dormir | 433-434 | the present indicative has «a vogal semiaberta [ɛ] ou [ɔ] da 2.ª e 3.ª pessoas do singular e da 3.ª do plural»; «Seguem o modelo de servir os verbos da 3.ª conjugação que têm e gráfico no infinitivo»; «Seguem o modelo de dormir os verbos da 3.ª conjugação que têm o gráfico no infinitivo: tossir, engolir, cobrir» | the forms in -es, -e, -em |
| Third conjugation, medir, pedir, despedir and impedir | 434 | exception a): «os verbos medir, pedir, despedir e impedir, que apresentam e semiaberto [ɛ] em todas as formas rizotônicas do presente do indicativo e, por conseguinte, nas do presente do subjuntivo e dos imperativos afirmativo e negativo: meço, medes, mede, medem; meça, meças, meça, meçam, etc.; peço, pedes, pede, pedem, peça, peças, peça, peçam, etc.» | the forms in -es, -e, -em, and the forms in -ço, -ça, -ças, -çam (`lexicon_build.D_STEM_VERBS`) |
| Third conjugation, desmedir, expedir, desimpedir and reexpedir | 452 | Observações: «Por medir conjuga-se desmedir.» «Conjugam-se por pedir, embora dele não sejam derivados, os verbos despedir, expedir e impedir, bem como os que destes se formam: desimpedir, reexpedir, etc.» | the same forms as medir and pedir |
| Third conjugation, model acudir | 435-436 | the verbs with ⟨u⟩ in the infinitive and ⟨o⟩ in these forms (acodes, acode, acodem) go «pelos modelos de servir e dormir» (p. 435); «Seguem o modelo de acudir os seguintes verbos: bulir, cuspir, fugir, subir, consumir, escapulir, sacudir, sumir», and «Na língua corrente é também esta a conjugação dos verbos entupir e desentupir» (p. 436) | the forms in -es, -e, -em, written with ⟨o⟩: foge, sobem, sacode |

These forms have no row, because the pages give them the close vowel or do not decide the height (`lexicon_build.verb_form_height`):

- A vowel in a diphthong (cheiro), before a nasal consonant m, n or nh (remo, tomo, ordeno, sonho), and ⟨e⟩ before ch, lh or j (fecho, desejo). In a second-conjugation or third-conjugation verb a vowel before a nasal is not decided: «no português do Brasil, dos verbos em que o e antecede uma consoante nasal, como temer» is close.
- The verb chegar and its compounds (p. 431, Observações 2), and the verbs in -oar (voo, voa; p. 431, Observações 3.c).
- The first person singular and the subjunctive of a second-conjugation verb (devo, deva), and the subjunctive of a third-conjugation verb (sirva). The eight verbs of `lexicon_build.D_STEM_VERBS` are the exception: peço and peça are open. P. 434 gives the open vowel to medir, pedir, despedir and impedir in every rhizotonic form. P. 452 conjugates desmedir like medir, and expedir, desimpedir and reexpedir like pedir. The rows of the last four verbs follow from the two passages: the model verb has the open vowel in every rhizotonic form, and the conjugation of p. 452 carries it to them. No other verb has a row from this exception, because the «etc.» of the books is not a list. The source of a row of the first four verbs is `Cunha & Cintra p. 434`, and the source of a row of the other four is `Cunha & Cintra pp. 434 and 452`. The verb list holds these eight verbs when a row of the unified lexicon tags them VERB, whether or not Michaelis has them (desmedir, reexpedir).
- The verbs agredir, denegrir, prevenir, progredir, regredir and transgredir write their forms with ⟨i⟩ (p. 434).
- The verbs polir and sortir have [u] in these forms (pulo, pules; surto, surtes; p. 434), so a form with ⟨o⟩ is not a form of them.
- The forms of consumir and sumir (consome, some): a nasal follows the vowel.

The verbs invejar, embrechar, frechar and vexar have the open vowel before the palatal consonant (p. 431), and `verb_form_height` gives it.

A form has a row only when `verb_form_height` gives `open` for every verb of the pt-BR list and of the pt-PT list that has the form, the rules read its stressed ⟨e⟩ or ⟨o⟩ close, the reading is inside the pt-BR inventory, and no pt-BR file holds the word. The row is the rules reading with only that vowel opened. A word with a homograph has no row:

1. The word is in the bifonia list (`sources/bifonia_homographs.txt`).
2. A headword of the unified lexicon, in any region, with a dictionary URL has the word, or the word without its final s for a form in -as, -es or -os, or the word without its es for a form in -es (flores, the plural of flor), and reads its stressed vowel close. The same holds for a form in -a or -as when a row tags the headword in -o as an adjective, that headword has a close dictionary reading, and no row gives the feminine an open vowel (espesso, espessa; not choco, choca). It holds also when each row of the word, or of the word without its s, in any region and with or without a dictionary URL, reads the vowel close (the noun transbordo, the adjective enferma). `sources/pt-BR/verb_form_homographs.tsv` holds each such headword with its reading. Each such word is a candidate for bifonia.
3. The word is in `sources/pt-BR/verb_form_withheld.txt`. The file holds a word that the lexicon cannot show as a homograph: assessora and monitora are also the feminine of the nouns assessor and monitor, with the close vowel, and the lexicon has no headword for the feminine.

## Strong-preterite rows

The exception file also holds one row for each form of a strong preterite stem that has an open stressed ⟨e⟩. The rules read such a vowel close, so a form such as pudesse needs a row. The rows live in `sources/pt-BR/strong_preterite.tsv`, one row per word with the word, the reading, the source and the verbs. `scripts/strong_preterite_rows.py` makes the file. The build merges it after the verb-form rows (`--strong-preterite`).

The stems are fiz-, tiv-, estiv-, pud-, pus-, quis-, soub-, coub-, troux-, diss-, houv-, vi-, d- and the stems of the compounds of these verbs (manter, conter, obter, propor, compor, refazer, satisfazer, intervir, convir, provir). The compounds come from `sources/pt-BR/verb_infinitives.txt`, except the compounds of pôr, which the script lists, because that file holds only verbs in -ar, -er and -ir. The verb ver and its compounds are not in this class. The endings are -eram, -este, -estes, -era, -eras, -esse, -esses, -essem, -erem, -ermos, -eres and -er.

The status of a row is inferred: no page prints the form. The source of a row is `strong preterite of <verb>: inferred from the accent of the same tense; Cunha & Cintra pp. 84 and 87`. Cunha & Cintra write the stressed vowel of the same tense with an accent. Page 84, rule 2.ª, gives «devêssemos» with the circumflex of a close vowel. Page 87, rule 8.ª, gives «pusésseis, quisésseis» with the acute of an open vowel, against «devêreis, escrevêsseis» with the circumflex. The strong stem has the open vowel, and the regular stem has the close vowel.

These forms have no row:

- A form in -emos. pt-BR reads the e before m close. Cunha & Cintra p. 85, obs. 1.ª, state it for the vowels a, e and o before m or n in a paroxytone: «no português-padrão do Brasil, sempre semifechadas (em geral nasalizadas)». Obs. 3.ª covers only the form demos («a forma demos pronuncia-se com e semifechado»).
- A form with a written accent (tivéssemos).
- fosse, fora, for and foram, which are forms of ser and ir with a close vowel.
- A form that the homograph guard refuses. desse, desses, deste and destes are also the contractions of de and esse or este, which have the close vowel. `sources/pt-BR/strong_preterite_homographs.tsv` holds the dictionary readings.

The pt-PT rules read every form of this class open already, so pt-PT has no strong-preterite row. A test pins that for a few forms. The script leaves out the forms in -er for pt-PT, and the guard refuses desse, desses, deste and destes there.

## Infopédia assumed rows

The user wrote to the `portuguese-nlp` session: «if only find a citation to a pt lect, it may still be reasonable to assume it for the others unless something contradicts it». The exception file holds a row for a word whose stressed ⟨e⟩ or ⟨o⟩ Infopédia reads open for pt-PT, when no Brazilian source contradicts the reading and the class of the word reaches the agreement below. The reading is an assumption, not a Brazilian citation. The rows live in `sources/pt-BR/infopedia_assumed.tsv`, one row per word with the word, the reading and the source `Infopédia pt-PT reading, assumed for pt-BR`. The class has its own file, so that a count, a prune or a withdrawal reaches all its rows. The build merges the file after the cited rows (`--infopedia-assumed`). A cited row of another class always wins: the build skips an assumed word that another row holds, and the sidecar counts it as superseded. A Brazilian source that contradicts a word removes it from the file when `scripts/pt_br_infopedia_assumed.py` runs again.

A word gets a row when all these tests hold. The script prints the number of words after each test, and `sources/pt-BR/infopedia_assumed_counts.tsv` keeps the numbers.

1. Every Infopédia pt-PT reading of the word reads its stressed vowel open, and the Infopédia stress falls on the vowel that the pt-BR rules stress. The script reads the headwords of the unified pronunciation lexicon at the revision that `OPEN_VOWEL_SOURCES` names, and it does not fetch Infopédia. A word of `sources/pt-PT/infopedia_two_heights.txt` is out.
2. The vowel has no written accent, and no nasal consonant (m, n, nh) follows it.
3. The pt-BR rules read the vowel close, and no packaged pt-BR file holds the word.
4. The homograph guard passes: the word is not in the bifonia list, no two VOLP entries have its spelling, and it is not a verb form with another height. The VOLP queries are the saved files of the papers library, so they cover only part of the words.
5. The spelling is native. The reading of the row is the rules reading with the stressed vowel open. The rules misread the consonants, the stress or the final vowel of a loan, so the row would claim a wrong whole reading (shorts, job, top, stop). A word has no row when its spelling has k, w or y, one of sh, th, ck or ph, a double consonant other than rr and ss, an initial s before a consonant, an initial dj, an initial consonant cluster that is not native, or a final letter other than a vowel, l, m, n, r, s or z. The final x and h are out, as is a final consonant before s (shorts, tops). An interjection (oh) ends in h, so it is out. The native initial consonants are one consonant, the digraphs ch, lh and nh, and a stop or f or v followed by r or l (pr, br, tr, dr, cr, gr, fr, vr, pl, bl, cl, gl, fl). No other onset is on the list, so dsungaripteroide is out. No row of the shipped classes begins with a learned cluster (ps, pn, gn, tl, tm, mn, ct, pt), so none is on the list.
6. No Brazilian source contradicts the reading. NILC, Michaelis and pt.wiktionary (Brazil) never read the stressed vowel close. When WikiPron pt-BR has the word, one of its readings must agree with the whole reading of the row (`compare`). The check folds only notation: it drops the stress marks, dots, ties and nasal marks, writes every rhotic as one, writes t͡ʃ and d͡ʒ as one symbol, reads a sibilant in the coda alike (s or ʃ), reads the coda l as w, treats ɪ, ʊ, ɐ and ə as i, u and a, treats i and u before a vowel as glides, and drops an i between two consonants (the epenthetic [i] that WikiPron does not write). The readings then need the same consonants and glides and the same number of vowels, and the vowel in the place of the stressed vowel must be open. A reading with a close vowel there is a conflict (`WikiPron`, or `WikiPron both heights` when another reading is open). A word that WikiPron has, and for which no reading has the same consonants and vowels, is a conflict with the reason `WikiPron whole reading`. A conflicting word goes to `sources/pt-BR/infopedia_assumed_conflicts.tsv` with the source and the reading. pt.wiktionary is a source that the script adds to the three of the ruling, because it is a Brazilian source.

   The script looks for a contradiction beyond the word itself, and a word with such a contradiction has no row. The refused word goes to the conflicts file with its type. The type `sister` is a word that differs only in the final -a, -o, -as or -os (the feminine, the masculine or a plural) and that is a conflict or has a Brazilian reading with the close vowel in NILC, Michaelis, pt.wiktionary or WikiPron (baitolo, because baitola reads close). The type `regional row` is a word that has a `pt-BR*` row of the unified lexicon (the regional rows of São Paulo and Rio) whose stressed vowel is not the open vowel of the row: another height, or the stress on another vowel (aeroide, filoide and meniscoide, with the stress on the i). These regional rows are noisy, so the rule drops a row on doubt and takes no reading from them. The type `Brazilian spelling differs` is a word that no Brazilian source has, while a Brazilian source has the same word with a final accented vowel (aiatola, with WikiPron aiatolá).
7. The word is not a plural in -os of a noun of Cunha & Cintra pp. 197-198 (almoço, bolso and sogro, which obs. 3 names, included), and it has no -emos.
8. The class of the word ships. The class is the stressed rime of the spelling: the stressed vowel letter and the letters to the end of the word, without a plural s, with a final a or o written as `[ao]`. The stressed vowel is the last vowel group of a word that does not end in a, e, o, am, em or en, and the second last group of another word (the words have no written accent). `qu` and `gu` before e or i count as one consonant. Examples: caverna `ern[ao]`, pote `ote`, amor `or`.

### Agreement of a class

The rows of a class rest on the covered words, and no Brazilian source reads the other words. The orthography2ipa session owns the repository and set the 95 percent test. The portuguese-nlp session wrote this change and set the 20 percent cut and the minimum of 20 covered words. None of the three is a rule of the maintainer. The reason is that a class ships with no Brazilian source for each word.

- A class ships when at least 95 percent of its covered words agree (whole reading). A covered word is a word that WikiPron has.
- A class with a conflict share above 20 percent is cut first.
- A class with fewer than 20 covered words cannot show 95 percent: one conflict in 19 words is 94.7 percent. The portuguese-nlp session set this minimum. Such classes form one pool, `other`, and the pool ships only if it reaches 95 percent.
- When all the classes that stay reach 95 percent as one pool, they all ship. Otherwise only the classes that reach 95 percent ship.

Numbers of the last run of `scripts/pt_br_infopedia_assumed.py`:

- The covered words that pass tests 1 to 7: 755 agree and 101 conflict, 88.2 percent agreement.
- After the cut of 2 classes (127 candidates): 713 agree and 85 conflict, 89.3 percent. This is below 95 percent, so only the classes that reach 95 percent ship.
- Shipped: 2 classes, 344 rows. WikiPron has 84 of them, and 84 agree with the whole reading (84 agree and 2 conflict among the 86 covered words of the shipped classes, 97.7 percent). 260 rows have no WikiPron entry. A reader can check 100 of them in `sources/pt-BR/infopedia_assumed_sample.tsv` (a fixed seed draws them).
- The checks beyond the word itself refuse 42 candidates as a sister word, 45 for a regional row and 4 for the Brazilian spelling.

What the numbers say about the error of the rows:

- The two classes passed on the covered words, and 2 of the 12 cells of the class table kept. So the agreement on those same words (84 of 86) is biased upward.
- The Wilson 95 percent interval of 2 conflicts in 86 covered words is 0.6 to 8.1 percent. The script prints it, and `infopedia_assumed_counts.tsv` keeps the bounds.
- The 260 rows with no WikiPron entry are rarer words than the covered ones (learned terms in -oide, pejorative and diminutive forms in -ola). The covered words are not a fair sample of them, and their error can be higher than the interval says.
- None of the assumed words occurs in the 1,150 pt-BR training sentences of the customer. The labels of that file do not change.

`sources/pt-BR/infopedia_assumed_classes.tsv` holds the table, and the script writes it. A class with at least 20 covered words has its own row, and the other classes are in `other`.

| Class | Agree | Conflict | Agreement | Uncovered | Shipped |
| :--- | ---: | ---: | ---: | ---: | :--- |
| `er[ao]` | 26 | 4 | 0.867 | 52 | no |
| `et[ao]` | 16 | 7 | 0.696 | 43 | no |
| `ete` | 26 | 9 | 0.743 | 26 | no |
| `oc[ao]` | 25 | 2 | 0.926 | 61 | no |
| `oide` | 43 | 0 | 1.000 | 135 | yes |
| `ol[ao]` | 41 | 2 | 0.953 | 125 | yes |
| `or[ao]` | 19 | 4 | 0.826 | 55 | no |
| `orme` | 19 | 2 | 0.905 | 230 | no |
| `ose` | 51 | 5 | 0.911 | 168 | no |
| `ot[ao]` | 32 | 2 | 0.941 | 66 | no |
| `ote` | 36 | 3 | 0.923 | 108 | no |
| `other` | 421 | 61 | 0.873 | 1080 | no |

## Loanword rows

The patch file also holds rows for English loanwords that the rules misread, such as site, software, feedback and shopping. The rows live in `sources/pt-BR/loanwords.tsv`, one row per word with the word, the reading, the source, its URL and the string that the source prints. The build merges that file into the patch file after its own rows (`--loanwords`).

A loanword row is a cited Wiktionary Brazil line, a maintainer decision or a regular plural. A maintainer-decision row has the source `maintainer decision` and an empty URL and printed string. It is a reading that the maintainer fixed, with no printed source. download, upload, mail and email are such rows. The merge rejects a row with any other source.

A regular-plural row has the source `regular plural of <word>`, such as sites, links and downloads. The word is the singular with s, and the reading is the reading of the singular with [s]. The row carries the URL and the printed string of the singular row, because Wiktionary prints no reading on a plural page. The merge rejects a plural row that differs from its singular row in any other way. It also rejects a plural of a word with no row and a plural of a plural. A plural with another change, such as stories, needs its own printed source.

The source of the other rows is the `{{pt-IPA}}` line of the English Wiktionary entry. The line prints Brazil readings from a respelling that an editor types by hand. The row URL names the word and the revision, and `printed` holds the Brazil line of the page, without the regional sub-lines. The merge rejects a Wiktionary row whose URL does not name its word and revision, and a row with more than five fields.

The entry takes the first printed reading that fits the pt-BR spec shapes: an affricate is followed by [i], a loan that starts with s and a consonant takes the prothetic vowel, and the reading has no coda [ʃ]. This choice is the maintainers' choice. So feedback takes [fid͡ʒiˈbɛki], software [ˈsɔft͡ʃiwɛɾ], hashtag [ʁɛʃiˈtɛɡi] and startup [istaɾˈtapi]. The entry drops the syllable dots, writes [ʁ] only at the start of a word and [ɾ] in a coda. The merge drops the secondary stress mark [ˌ], because the rules never write it inside one word. They write it on the first member of a hyphenated compound.

The monolingual Michaelis prints English notation for these headwords (site [saɪt], software [ˈsɔftweər]). The bilingual Michaelis snapshot that the build reads gives a Brazilian reading for site, show, shopping, hardware, software, design, internet, kit, mouse, chip and marketing. The rows still cite Wiktionary.

The page of game also holds a second pronunciation line, for the verb form of gamar, with the Brazil reading [ˈɡɐ̃mi]. The `printed` field keeps both readings. The row gives the loan reading [ˈɡejmi], which is the common one. The rules read the verb form as [ˈɡɐ̃mi], and the row wins over the rules for the spelling.

A Wiktionary entry with no Brazil line gives no row, so password, bluetooth and cloud have none. A hyphenated or spaced word has no row, because the lexicon matches one token (e-mail, wi-fi, pet shop); the lexicon reads e-mail as the two words e and mail, so mail has its own row. Each gap names the loan spelling and the revision that prints the reading.

A pruned row stays out. When `prune_check.py --write` removes a row, because the rules now read the word right, the patch sidecar lists the word under `loanword_rows.pruned`. The merge and the full build both read that list from the packaged patch sidecar, skip each listed word that the input holds, and print a line that names it. A word returns when you run the build with `--restore-loanword WORD` (repeat the option for more words). The option removes the word from the list. The merge-only form with `--loanwords` and the full build both accept it. `--merge-only` with neither `--open-vowels` nor `--loanwords` exits with a usage message.

WikiPron mines the same Wiktionary pages, so a WikiPron pt-BR score is not independent for these words. `scripts/measure.py` refuses the WikiPron pt-BR gold for this lexicon (`build_lexicon.SECOND_SOURCES`).

## Kinds

| Kind | Classes |
| :--- | :--- |
| Exception | the height of a stressed mid vowel, and the value of ⟨x⟩ |
| Patch | the stem vowel of a verb form that the NILC file tags only as a verb, the ⟨s⟩ of trans- before a vowel, and a loan spelled outside the native system (the loanword rows included) |

The stem vowel of a rhizotonic present form follows the model verbs of Cunha & Cintra (*Nova Gramática do Português Contemporâneo*, pp. 429-433), so a rule can read it. The sidecars give the exact citation or gap of each word.

## Known limits

An assumed row asserts the stressed vowel only. The other segments of the row are the reading of the rules: autoescola, corticoesteroide and neuroesteroide have the pretonic e of the rules, which this class does not assert.

The sidecars do not record which second source agreed with each entry.

The build reads a Michaelis snapshot that is all rights reserved. The snapshot is not in this repository. It is `raw/entries.jsonl` of the dataset [TigreGotico/michaelis-brazilian-portuguese-transcriptions](https://huggingface.co/datasets/TigreGotico/michaelis-brazilian-portuguese-transcriptions), at revision `d8e5e0e4`.

A lexicon on `pt-BR` does not reach a child lect such as `pt-BR-x-sp`.

## License

The files are CC BY-SA 4.0, except the [Infopédia assumed rows](#infopédia-assumed-rows) of the exception file. The height of the stressed vowel in those rows comes from Infopédia alone, so they have the label CC BY-NC-SA 4.0. `LICENSE.infopedia` beside the file gives the source and the label. No row copies a Michaelis transcription. The files hold readings from pt.wiktionary and en.wiktionary beside the NILC readings. `LICENSE.wiktionary` beside each file gives the source and the license. The NILC readings are BSD 3-Clause, Copyright (c) 2014, Gustavo Mendonça, and `LICENSE.nilc` beside each file holds that notice.

---
[← en-GB](en-GB.md) · [Home](../index.md) · [pt-PT →](pt-PT.md)

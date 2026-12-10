# pt-BR

<!-- agent-hint
covers: how the pt-BR lexicon is built from the NILC data and mapped to the pt-BR norm
source: `scripts/lexicon_build.py`, `o2i_lexicons/data/pt-BR/nilc.meta.json`
generated: no
verify: python -m pytest -q tests/test_lexicon_build.py tests/test_packaged.py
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

The regular plural of a word that has a row gets a row with the source `regular plural of <word>`, such as portas, festas and abertos. The word is the singular with s, and the reading is the reading of the singular with [s]. The file reader rejects a plural row that differs from its singular row in any other way. The open vowel of a singular stays open in its plural, so the row needs no other source. A feminine form, or a plural whose singular has the close vowel (novo, novos), changes the height inside the paradigm. Such a form needs the two sources of an inflected form.

A rhizotonic present form of a verb of the first conjugation gets a row with the source `rhizotonic form of <verb>; Cunha & Cintra p. 431`, such as injete, afeta, objetas and coleta. Cunha & Cintra give the stem vowel of these forms as open in Brazil: «contrapõem-se levo, levas, leva e levam, com e semiaberto [ɛ]» (p. 429), and «Seguem o modelo de levar os verbos da 1.ª conjugação que têm e gráfico no radical» (p. 431, Observações 1). The page gives three exceptions: the vowel is in the diphthong ⟨ei⟩ (cheiro), a nasal consonant follows it (remo), or a palatal consonant follows it (fecho, desejo). The verb chegar and its derivatives keep the close vowel (p. 431, Observações 2). The file reader accepts such a row only when all of these hold:

1. The verb ends in ⟨ar⟩, and the last vowel of its stem is a written ⟨e⟩ with only consonants after it.
2. The consonant after that ⟨e⟩ is not ⟨m⟩, ⟨n⟩, ⟨ch⟩, ⟨lh⟩, ⟨j⟩ or ⟨x⟩, the stem does not end in ⟨c⟩, ⟨ç⟩ or ⟨g⟩, and the verb is not chegar or a derivative of it.
3. The word is the stem with one of the endings o, as, a, am, e, es and em.
4. The reading is the rules output with only the stressed [e] set to [ɛ].

A form that is also a noun or an adjective with the close vowel gets no row: colete and coletes are forms of coletar and also the noun colete. The reader does not make this test. The person who adds the row makes it.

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
| Third conjugation, model acudir | 435-436 | the verbs with ⟨u⟩ in the infinitive and ⟨o⟩ in these forms (acodes, acode, acodem) go «pelos modelos de servir e dormir» (p. 435); «Seguem o modelo de acudir os seguintes verbos: bulir, cuspir, fugir, subir, consumir, escapulir, sacudir, sumir», and «Na língua corrente é também esta a conjugação dos verbos entupir e desentupir» (p. 436) | the forms in -es, -e, -em, written with ⟨o⟩: foge, sobem, sacode |

These forms have no row, because the pages give them the close vowel or do not decide the height (`lexicon_build.verb_form_height`):

- A vowel in a diphthong (cheiro), before a nasal consonant m, n or nh (remo, tomo, ordeno, sonho), and ⟨e⟩ before ch, lh or j (fecho, desejo). In a second-conjugation or third-conjugation verb a vowel before a nasal is not decided: «no português do Brasil, dos verbos em que o e antecede uma consoante nasal, como temer» is close.
- The verb chegar and its compounds (p. 431, Observações 2), and the verbs in -oar (voo, voa; p. 431, Observações 3.c).
- The first person singular and the subjunctive of a second-conjugation verb (devo, deva), and the subjunctive of a third-conjugation verb (sirva).
- The verbs agredir, denegrir, prevenir, progredir, regredir and transgredir write their forms with ⟨i⟩ (p. 434).
- The verbs polir and sortir have [u] in these forms (pulo, pules; surto, surtes; p. 434), so a form with ⟨o⟩ is not a form of them.
- The forms of consumir and sumir (consome, some): a nasal follows the vowel.

The verbs invejar, embrechar, frechar and vexar have the open vowel before the palatal consonant (p. 431), and `verb_form_height` gives it.

A form has a row only when `verb_form_height` gives `open` for every verb of the pt-BR list and of the pt-PT list that has the form, the rules read its stressed ⟨e⟩ or ⟨o⟩ close, the reading is inside the pt-BR inventory, and no pt-BR file holds the word. The row is the rules reading with only that vowel opened. A word with a homograph has no row:

1. The word is in the bifonia list (`sources/bifonia_homographs.txt`).
2. A headword of the unified lexicon, in any region, with a dictionary URL has the word, or the word without its final s for a form in -as, -es or -os, or the word without its es for a form in -es (flores, the plural of flor), and reads its stressed vowel close. The same holds for a form in -a or -as when a row tags the headword in -o as an adjective, that headword has a close dictionary reading, and no row gives the feminine an open vowel (espesso, espessa; not choco, choca). It holds also when each row of the word, or of the word without its s, in any region and with or without a dictionary URL, reads the vowel close (the noun transbordo, the adjective enferma). `sources/pt-BR/verb_form_homographs.tsv` holds each such headword with its reading. Each such word is a candidate for bifonia.
3. The word is in `sources/pt-BR/verb_form_withheld.txt`. The file holds a word that the lexicon cannot show as a homograph: assessora and monitora are also the feminine of the nouns assessor and monitor, with the close vowel, and the lexicon has no headword for the feminine.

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

The sidecars do not record which second source agreed with each entry.

The build reads a Michaelis snapshot that is all rights reserved. The snapshot is not in this repository. It is `raw/entries.jsonl` of the dataset [TigreGotico/michaelis-brazilian-portuguese-transcriptions](https://huggingface.co/datasets/TigreGotico/michaelis-brazilian-portuguese-transcriptions), at revision `d8e5e0e4`.

A lexicon on `pt-BR` does not reach a child lect such as `pt-BR-x-sp`.

## License

The files are CC BY-SA 4.0, because they hold pt.wiktionary readings beside the NILC readings. The NILC readings are BSD 3-Clause, Copyright (c) 2014, Gustavo Mendonça, and `LICENSE.nilc` beside each file holds that notice.

---
[← en-GB](en-GB.md) · [Home](../index.md) · [pt-PT →](pt-PT.md)

# pt-PT

<!-- agent-hint
covers: how the pt-PT lexicon is built from Infopédia and mapped to the pt-PT norm
source: `scripts/lexicon_build.py`, `o2i_lexicons/data/pt-PT/infopedia.meta.json`
generated: no
verify: python -m pytest -q tests/test_lexicon_build.py tests/test_packaged.py
see: `docs/building.md`, `docs/leads.md`
-->

The `pt-PT` lexicon serves the o2i `pt-PT` spec. Its file is `infopedia.tsv` in both kind directories.

## Source

The readings come from the [portuguese-unified-pronunciation-lexicon](https://huggingface.co/datasets/TigreGotico/portuguese-unified-pronunciation-lexicon) dataset. The build reads only its Infopédia rows: the rows whose source is Infopédia, the Porto Editora dictionary, alone or shared with Wiktionary. The tier is `lexicon-derived`. The label of the files is [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), the label that the dataset card states for the Infopédia rows. Porto Editora holds the rights to the dictionary and gave no license for this copy, and the label gives no permission from Porto Editora. `LICENSE.infopedia` beside each file holds the notice.

## From the Infopédia notation to the pt-PT norm

Infopédia transcribes European Portuguese with features of Lisbon speech. It writes ⟨ei⟩ as [ɐj] (leite `ˈlɐjt(ə)`) and a stressed ⟨e⟩ before a palatal as [ɐ]. The o2i `pt-PT` spec does not have these features (leite `ˈlejtɨ`), and the `pt-PT-x-lisbon` spec has them. So the build puts each Infopédia reading in the `pt-PT` norm before it compares the reading with the rules.

Infopédia writes three sounds with other symbols than the spec, and the build writes the spec's symbols (`lexicon_build.INFOPEDIA_NOTATION`):

| Infopédia | Spec | Sound |
| :--- | :--- | :--- |
| `ə` | `ɨ` | the reduced vowel |
| `r` | `ɾ` | the tap |
| `ʀ` | `ʁ` | the strong rhotic |

A reading that writes `r` where the spelling has the strong rhotic is left out, because there `r` is not the tap. The strong rhotic positions are an initial ⟨r⟩, ⟨rr⟩, and ⟨r⟩ after ⟨n l s⟩. Infopédia writes an optional vowel as `(ə)`, and the entry takes the full form.

The build handles the Lisbon features as follows:

| Feature | Infopédia | `pt-PT` spec | Build |
| :--- | :--- | :--- | :--- |
| ⟨ei⟩, ⟨e⟩ before ⟨x⟩, English [eɪ] | [ɐj] | [ej] | writes [ej] where the rules read the vowel as ⟨e⟩ or ⟨a⟩, and leaves any other [ɐj] out (`lexicon_build.lisbon_to_pt_pt`) |
| stressed ⟨e⟩ before a palatal | [ɐ] | [e] or [ɛ], by word | leaves the word out, because the vowel cannot be recovered |
| nasal diphthong | `ɐj̃`, `ɐw̃`, nasal on the glide only | [ɐ̃j̃], [ɐ̃w̃] | writes the nucleus nasal too |

## The stress mark

Each entry carries the stress of Infopédia (`"stress": "source"`). The primary stress mark stands before the onset of the stressed syllable (`lexicon_build.onset_stress`). The onset is one consonant, or one of the obstruent + liquid clusters that Cunha & Cintra list as inseparable (*Nova Gramática do Português Contemporâneo*, 7th ed., p. 64).

Mateus & d'Andrade ("The syllable structure in European Portuguese", *D.E.L.T.A.* 14(1), 1998, pp. 15-18) put an empty nucleus between the consonants of a cluster such as [ɡn pt ks tm]. So a consonant before the onset opens a syllable of its own, with an empty nucleus, and the mark goes after that consonant. Infopédia often puts the mark before the whole cluster, and the build moves it:

| Word | Infopédia | Entry |
| :--- | :--- | :--- |
| agnelo | `ɐˈɡnelu` | `ɐɡˈnelu` |
| afixar | `ɐfiˈksar` | `ɐfikˈsaɾ` |
| epiblasto | `ɛpiˈblaʃtu` | `ɛpiˈblaʃtu` (the cluster [bl] is an onset) |

A cluster at the start of a word stays whole (gnomo `ˈɡnomu`). The mark never moves across a prefix seam that `silabificador.morphology` lists. The build moves only the mark: each entry keeps its sounds and its stressed vowel.

## How the build selects an entry

A word that differs from the rules only in a fact that the spelling cannot show is a residual word. These facts count (`lexicon_build.lexical_class` and `lexicon_build.vowel_slots`):

- the height of a stressed mid vowel
- the value of ⟨x⟩ before a vowel or at the end of a word ([ʃ] xadrez, [ks] táxi, [z] exame, [s] próximo)
- ⟨qu gu⟩ with [w] before ⟨e i⟩ (cinquenta)
- an unstressed vowel in a slot where the rules give a default and a word can take another value: an initial ⟨o ho e he⟩ before a consonant, ⟨a e o⟩ before a coda ⟨l⟩ or a coda stop, and a vowel where AO90 dropped a silent ⟨c p⟩ (ativo from activo, afetar from afectar)

In a vowel slot, the entry may take only a value that the o2i lattice ranks at that letter. A residual word never joins a lead. A residual word with a stressed mid vowel stays a lead when a cited o2i rule decides its height. That is the case for a word that a `PT_LEX_CLOSE_*` or `PT_LEX_OPEN_*` rule lists, a written accent, and a rhizotonic present form of a first or second conjugation verb.

A word that the rules get wrong and that no lead holds must pass the tests of `screen_infopedia` in `scripts/build_lexicon.py`. A residual word must pass tests 1 to 3 only.

1. The reading is of the same headword. An Infopédia row can transcribe a neighbouring headword or a cut reading.
2. The word is not a one-letter headword, an interjection, a closed-class word, or a homograph with two readings by sense. A word in the [bifonia](https://github.com/TigreGotico/bifonia) list of heterophonic homographs is out for the same reason.
3. The only difference from the rules is not an open o2i defect (`lexicon_build.OPEN_RULE_BUGS`), a hand check did not find the reading wrong, and no second dictionary fails to support the reading while the rules read the word as that dictionary implies (`lexicon_build.KNOWN_SOURCE_DEFECTS`).
4. A second source gives the same reading: a hand-typed pt.wiktionary reading for European Portuguese or with no region, or WikiPron pt-PT where it gives the word one reading.

A residual word is out when no second source agrees with it and pt.wiktionary or WikiPron pt-PT gives the rules' reading. Here too, WikiPron counts only for a word that it gives one reading. A row that Infopédia and pt.wiktionary share repeats the Infopédia reading, so it keeps no entry on its own. Neither does the Lisbon reading of the [Portal da Língua Portuguesa](https://www.portaldalinguaportuguesa.org/), which is generator output. The sidecar field `lexical_classes` names the class of each residual entry and the second sources that agree with it.

## Kinds

| Kind | Classes |
| :--- | :--- |
| Exception | the height of a stressed mid vowel, the value of an ⟨x⟩ before a vowel (also beside other differences), ⟨qu gu⟩ with [w], an unstressed initial ⟨e⟩ or ⟨o⟩ in the classes that `entry_kinds.py` names, an unstressed vowel where AO90 dropped a silent ⟨c p⟩, and kilowatt, a unit that AO90 Base I 2.º c) names |
| Patch | a stressed vowel in an ending that `entry_kinds.DOMINANT_ENDINGS` lists, a misfire of a `PT_SUFFIX_*` or prepalatal rule, a learned first element under an initial ⟨e⟩, an initial ⟨e⟩ with the value that Mateus & d'Andrade 1998 p. 26 give ([i] with no coda, [ɛ] before a coda /L/, deleted before a coda /S/), a vowel before a coda stop or a coda ⟨l⟩, the ⟨m⟩ of ⟨mn⟩ that AO90 Base IV 2.º keeps where it is pronounced, a loan spelled outside the native system, and a word with no class |

AO90 Base IV 1.º b) drops a ⟨c p⟩ that is mute in every cultivated pronunciation (afetivo, direção, adoção). Base IV 1.º c) lets a ⟨c p⟩ go where one cultivated pronunciation drops it, and Nota Explicativa 4.1 gives "receção em Portugal, mas … recepção no Brasil". The Nota Explicativa of AO90, 4.2 b), states that the mute consonant does not decide the vowel before it: "se mantêm na língua palavras com vogal pré-tónica aberta, sem a presença de qualquer sinal diacrítico, como em corar, padeiro, oblação, pregar (= fazer uma prédica), etc., e, por outro, a conservação de tais consoantes não impede a tendência para o ensurdecimento da vogal anterior em casos como accionar, actual, actualidade, exactidão, tactear, etc." So that vowel is lexical, and its entries are exceptions. The vowel slot needs the pre-AO90 spelling of the word in the `--preao` list. Infopédia also keeps the pre-AO90 spelling as a headword of its own (afectar beside afetar), and it can read that headword with the consonant. So a pre-AO90 headword does not stop the vowel slot.

An ending is in `DOMINANT_ENDINGS` when its stressed vowel takes one value in at least 90% of at least 25 single-word Infopédia rows. The spelling then shows the value, so a rule could take it. The sidecars give the exact citation or gap of each word.

## Rows from the input file

The file `sources/pt-PT/infopedia_rows.tsv` holds 1,773 rows of the exception file. Each row has the word, the reading, the source and a URL. The build merges the file into the exception file after its own rows (`--pt-pt-rows`; `--merge-only` redoes only that merge). The merge stops when a row repeats a word of the exception file or the patch file. The sidecar field `infopedia_rows` gives the count of each class and, in `rows`, the source of each word. Each reading is the rules output with the changes that its class names. The tests in `tests/test_pt_pt_infopedia_rows.py` compare each row with the rules output of the word, with no lexicon, position by position.

An Infopédia row that a test of the packaged files refuses is not in the file (eh, oh, cupé, abordo, choro, achego, corro, desvelo, the words of the second-source conflict list and the plurals of these words). Three plurals with the nasal glide [j̃] or [w̃] are out, because the pt-PT inventory does not hold these symbols. exitoso is out, because Infopédia prints [ɨ] where the class holds [i].

### A word with a homograph gets no row

orthography2ipa looks up a word in the lexicon by its spelling before the mark stage of bifonia. So a row beats a mark of bifonia, and the row would give the wrong reading to the other word of the pair (gosto, the verb, in "Eu gosto"). A word that has a homograph gets no row. bifonia decides its reading in context. In this repository a word has a homograph when one of these holds:

1. The word is in the homograph list of bifonia (`sources/bifonia_homographs.txt`, a copy of the word column of `bifonia/data/heterophonic_homographs.csv` at the commit that its first line names).
2. The source prints two stressed-vowel heights for the word, or for the singular of a plural row. `sources/pt-PT/infopedia_two_heights.txt` lists the 88 Infopédia headwords with two readings that differ in the height of the stressed ⟨e⟩ or ⟨o⟩ (exegeta, termidor, bola, cor).
3. The word is a stem-stressed present form of a verb, of any verb that has the form (coma is a form of comar and of comer), and the height of the stressed vowel of that form differs from the row, or Cunha & Cintra pp. 430-433 do not decide it (`lexicon_build.homograph_reason`). The verbs come from `sources/pt-PT/verb_infinitives.txt`: the Infopédia headwords in -ar and -er, and each row of the unified lexicon with the part of speech VERB and one of those endings, in any region. `sources/pt-PT/not_a_verb.tsv` lists the entries of that file that are no verb, with a reason for each, and the test ignores them. In a verb of the first conjugation the vowel is open, close for ⟨e⟩ before a palatal (ch, lh, j), and close in chegar and its compounds. Before ⟨x⟩ the pages do not decide. Before a nasal consonant letter (m, n, nh) the height is not decided, because the sources disagree for Portugal: Cunha & Cintra p. 431 give tomo and remo as close, p. 85 gives both heights, and Infopédia reads toma open. So a noun that is also such a form has no row (sono, pena, zona, tomo). In a verb of the second conjugation the vowel is close in the forms in -o, -a, -as and -am, and open in the forms in -e, -es and -em. Before a nasal the pages do not decide it. A form in -emos of a first-conjugation verb counts too.
4. The row is a plural, and the plural word itself meets 1 or 3, or the word is a form of a verb and not the plural of a noun. The test lists these singulars: temo, demo, ver, for, perder (temos is a form of ter, not the plural of temo).

The test knows the verbs in -ar and -er only. A stem-stressed form of a verb in -ir is not tested.

The test `tests/test_homograph_rows.py` refuses a row of the input file that meets one of these. It also reads the rows that the packaged files hold; the words that meet the rule today are in `sources/homograph_rows_shipped.txt`. That list only shrinks. The file `sources/pt-PT/infopedia_singulars.tsv` holds the Infopédia reading of each singular that has a plural row and no row of its own (1,547 singulars). The guard of the plural rows reads the height of the singular from the row of the singular or from that file, and from no other place.

### Stressed height

96 rows. The rules read the height of a stressed ⟨e⟩ or ⟨o⟩ in many words (idioma [iˈdjomɐ], maratona [mɐɾɐˈtonɐ]), so the file keeps only the words where they read the other height. The word differs from the rules and the lexicon only in the height of the stressed ⟨e⟩ or ⟨o⟩, on the same stressed syllable (abioto [ɐˈbjotu], aconchego [ɐkõˈʃeɡu], erva [ˈɛɾvɐ]). The source is `stressed mid vowel: Infopédia`, and the URL is the Infopédia page of the word. The height of a stressed mid vowel is lexical (Cunha & Cintra p. 40), so the row stays when the rules change. Guard: the row equals the rules output except one vowel, the stressed one, and e and ɛ or o and ɔ swap. The rules for the height of a stressed vowel in plurals and verb forms are tracked in TigreGotico/orthography2ipa#3224.

### Regular plurals

1,602 rows. By the end of the plural: -eres 527 (inflected infinitives), -os 440 (a stressed e), -as 413, -es 221, -ores 1. The rules read the height of the plural of many words (sabores [sɐˈboɾɨʃ], mesas, pessoas, meses), so the file keeps only the plurals that the rules still open. The plural of an Infopédia headword with a close stressed vowel takes that vowel, where the rules open it (abafarete [ɐbɐfɐˈɾetɨ], abafaretes [ɐbɐfɐˈɾetɨʃ]). A plural has a row only when the rules output of its singular equals an Infopédia reading of the singular, or differs from it only in the height of the stressed ⟨e⟩ or ⟨o⟩. When the singular differs from Infopédia in another sound or in the place of the stress (indexador, variador, blazer), the plural has no row: the reading of the row would contradict its source outside the stressed vowel, and the word waits for the rule. The source is `regular plural of <singular>: Infopédia; rule pending in orthography2ipa`, with the URL of the singular. No grammar page is cited for this class. A row leaves the file when the rules read the word right (TigreGotico/orthography2ipa#3224). The Ciberdúvidas answer 35539 states for the e-words: «A regra não se aplica aos nomes e adjetivos que tenham e fechado no radical, o que significa que a vogal se mantém fechada mesmo no plural: … mês/meses, vez/vezes … modelo/modelos, selo/selos, termo/termos» (https://ciberduvidas.iscte-iul.pt/consultorio/perguntas/a-pronuncia-dos-plurais-de-mes-e-vez/35539).

The rules read three singulars in another way than Infopédia does (exumador [ezumɐˈdoɾ], pexe [ˈpeʃɨ], rexelo [ʁɨˈʃelu]), and their plural rows carry the same difference. The packaged lexicon gives pexe and rexelo from the stressed-height build, and exumador from its initial-ex row. The guard allows exactly those changes, and the test lists them.

The plurals of -o words with a stressed [o] are not in the class, because their plural can open (ovos, portos). Guard: the word is the singular with s, with es after r or z, or with eses for -ês; the singular is not an -o word with a stressed [o]; the row equals the rules output of the plural except the stressed vowel, which has the height of the stressed vowel of the singular reading (a row, a singulars-file entry, a build entry or the rules).

### The value of x

66 rows, 53 of them with a changed vowel before the x. The rules read the value of a written ⟨x⟩ in most words (conexão [kunɛkˈsɐ̃w̃], próximo [ˈpɾɔsimu]), so the file keeps only the words where they read another value. A word has a row only when each Infopédia reading of the word gives the same consonants (intoxicar and maximizar have two values of the x, and no row). The row changes the phones of the ⟨x⟩ ([ʃ] to [ks] in atauxiar [ɐtawkˈsjaɾ], [ks] to [ʃ] in anexirista [ɐnɨʃiˈɾiʃtɐ]) and the vowel before it (praxeologia [pɾaksjuluˈʒiɐ], antoxantina [ɐ̃tɔksɐ̃ˈtinɐ]). The source is `value of x: Infopédia; rule pending in orthography2ipa`, with the URL of the word. The rule is TigreGotico/orthography2ipa#3223. Guard: only the phones of the x and the one vowel before it differ from the rules output, and the stress stays on the same vowel.

### Initial ex

1 row. The rules read the initial ⟨e⟩ of an exame-type word as [i] (exame [iˈzɐmɨ], exigir), and the file keeps only the word where Infopédia prints [e]: exumador [ezumɐˈdoɾ], where the rules give [izumɐˈdoɾ]. The source is `initial ex: Infopédia; rule pending in orthography2ipa`, with the URL of the word. The row leaves the file when the rules read the word right. The plural exumadores has its own row. Guard: the row equals the rules output except the initial [i], which is [e].

### Close stressed o

8 rows. Cunha & Cintra list 36 nouns that keep the close [o] in the plural: the list is printed on p. 198 of the 7th edition of the *Nova Gramática do Português Contemporâneo*. The citations session read it on the page image. The Ciberdúvidas answer 12697 (https://ciberduvidas.iscte-iul.pt/consultorio/perguntas/polvos/12697) quotes the same list from p. 184 of the 1995 Lisbon edition, and the URL of the rows is that open copy. The sentence of the page is: «Note-se, porém, que muitos substantivos conservam no plural o o fechado do singular.» The source is `close stressed o: Cunha & Cintra, Nova Gramática do Português Contemporâneo, p. 198`. The class holds the plurals that the rules read open (colmos, gostos, morros) and the nouns and plurals that the rules read open in both numbers (repolho, restolho, rosto, subornos). It is a list and stays when the rules change. Guard: the word is a listed noun or its plural, and the row equals the rules output except the stressed vowel, which is [o].

lobo and molho have a second sense with the open vowel (the lobe, the bundle), and the page notes that the two senses of molho keep their vowels in the plural. So lobo, molho and their plurals have no row. suborno is also a verb form with the open vowel, so only its plural has a row. bifonia marks both senses in context (`lôbo` and `lóbo`, `môlho` and `mólho`).

### Removed rows

The file `sources/pt-PT/removed_rows.tsv` lists the words that the packaged exception file must not hold. Each row has the word and the reason. The option `--pt-pt-removed` with `--merge-only` removes the words from the packaged exception file and its sidecar, and records them under `removed_rows` in the sidecar. A word that the file does not hold is skipped, so a second run changes nothing. A word of `infopedia_rows.tsv` cannot be in the list. The test `tests/test_pt_pt_removed_rows.py` checks the list, the files and the readings.

| Word | Reading of the rules | Reason |
| :--- | :--- | :--- |
| enquete | [ẽˈkɛtɨ] | The saved Priberam page `priberam_dlpo_enquete.html` prints «enquete ( en·que·te )» and «Origem: francês enquête», with no mark of a pronounced u. The dataset row [ẽˈkwɛtɨ] comes from Infopédia alone. The plural enquetes has no row and reads [ẽˈkɛtɨʃ]. `KNOWN_SOURCE_DEFECTS` holds the word. |
| fragueiro | [fɾɐˈɡejɾu] | The page `priberam_dlpo_fragueiro.html` has two entries: «fragueiro 1» (fraga + -eiro) with no mark on the u, and «fragueiro 2 \|güei\|» (frágua + -eiro). Two entries with two values make a homograph by sense. `HOMOGRAPHS` holds the word. |


The word morno has no row and is not in the list: the adjective has the close vowel (Priberam prints «morno \|mô\|» and «Feminino: morna \|mó\|. Plural: mornos \|mó\|.», page `Papers/Languages/Portuguese/Brazil/lexicon-height-sources/priberam_morno.html`), but the word is also the first person singular of the verb mornar, with the open vowel, so it is a homograph. The rule issue is TigreGotico/orthography2ipa#3268.

The rows of fangueiro, fangueirada, augueiro, algueta, guianense, guianês, guelfo, augueira and bangué stay.

## Known limits

Some exception citations support the class more weakly than the contract asks. Cunha & Cintra p. 40 show that the height of a stressed mid vowel is distinctive. They do not state that no ending predicts it. For an unstressed initial vowel, the cited pages state the class or a variation, and the reading of the word comes from Infopédia.

No source states that the reading of a loan is lexical, so a loan is a patch. A loan that differs from the rules only in a doubled consonant letter has the lead of that spelling. The rules read an initial ⟨s⟩ before a consonant in a loan (snobismo [snuˈbiʒmu], swing [ˈswĩɡ]), so the patch file holds no entry for it. Every other loan has the gap `lead: pt-PT English loan spelling`, with ⟨tch⟩, ⟨zz⟩ or a final ⟨-ing⟩ when the word has one, and Infopédia gives its reading. That gap names the spelling of the loan, not the error of the rules. [AO90](https://www.portaldalinguaportuguesa.org/acordo.php?action=acordo&version=1990) Base I 2.º c) names kW-kilowatt among the units of measure that keep ⟨k w y⟩, so kilowatt is an exception. The Base gives the spelling and Infopédia gives the reading.

The patch file also holds the Infopédia readings of 18 loanwords that the rules misread (email, software, internet and 15 more). Their gaps cite the dataset TigreGotico/infopedia-pt-ipa at revision e8f7acad and give the form that Infopédia prints. An entry drops an optional `(ə)`, as the Infopédia notation above says, and a word with no loan spelling (email, site, design) has the no-lead gap. jazz stays out, because its Infopédia row is a merged row with no second source.

A patch with no class has the gap `no lead: the rules miss the word outside every class and lead`, which names no rule. The [rule leads](../leads.md) page gives the evidence for each lead that a gap names.

The files hold paraquedas, paraquedismo, paraquedista and the plurals of the last two as exceptions that the build does not select. Infopédia reads their first ⟨a⟩ as the full vowel of the verb para (paraquedas [paɾɐˈkɛdɐʃ]), where a prefix para- reduces it (paradoxo [pɐɾɐˈdɔksu]). Infopédia reads para-brisas, para-choque, para-sol and parapente the same way. AO90 Base XV 1.º Obs. names paraquedas and paraquedista among the compounds that lost the sense of composition and take no hyphen. No source read states the vowel of the first element, so the rules cannot reach these words, and each entry is one Infopédia reading. The build has no class for them, so a rebuild does not reproduce these entries. The plural entries are the singular reading with the plural [ʃ], because the lexicon holds no inflected form.

A lexicon on `pt-PT` does not reach a child lect such as `pt-PT-x-lisbon`.

---
[← pt-BR](pt-BR.md) · [Home](../index.md) · [Building and pruning →](../building.md)

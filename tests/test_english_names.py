"""English names in Dutch text have the sounds of docs/languages/nl-english-names.md."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import english_names as en  # noqa: E402
from orthography2ipa import G2P, Pipeline, packaged_fragments, packaged_lexicon  # noqa: E402

# The respelling of Team Taaladvies (vlaanderen.be/team-taaladvies/eigennamen). Its θ and final voiced letters are
# English; Dutch has [t] and no voice there.
TAALADVIES = [
    ("angeles", "_en_·dzjə·ləs", "ˈɛndʒələs"), ("angelina", "en·dzjə·_lie_·naa", "ɛndʒəˈlinaː"),
    ("aretha", "ə·_rie_·θə", "əˈritaː"), ("beckham", "_bek_·kəm", "ˈbɛkəm"), ("bezos", "_bee_·zos", "ˈbeizɔs"),
    ("blanchett", "_blen_·sjet", "ˈblɛnʃɛt"), ("branagh", "_bren_·nə", "ˈbrɛnə"),
    ("brisbane", "_bris_·bən", "ˈbrɪzbən"), ("cambridge", "_keem_·bridzj", "ˈkeimbrɪtʃ"),
    ("canberra", "_kem_·bə·rə", "ˈkɛmbəraː"), ("capote", "kə·_poo_·tie", "kəˈpouti"),
    ("charlize", "sja:r·_lies_", "ʃɑɹˈlis"), ("cheney", "_tsjee_·nie", "ˈtʃeini"),
    ("cincinnati", "sin·sin·_net_·tie", "sɪnsɪˈnɛti"), ("clooney", "_kloe_·nie", "ˈkluni"),
    ("connecticut", "kə·_net_·tik·kət", "kəˈnɛtɪkət"), ("corbyn", "_ko:r_·bin", "ˈkɔɹbɪn"),
    ("delaware", "_del_·lə·we:r", "ˈdɛləʋɛːɹ"), ("detroit", "die·_trojt_", "dɪˈtrɔit"),
    ("edinburgh", "_ed_·din·brə", "ˈɛdɪmbrə"), ("elon", "_ie_·lon", "ˈilɔn"), ("ethan", "_ie_·θən", "ˈitən"),
    ("exeter", "_ek_·sə·tər", "ˈɛksətəɹ"), ("george", "dzjo:rdzj", "ˈdʒɔɹtʃ"), ("gosling", "ĝ_os_·ling", "ˈɡɔslɪŋ"),
    ("hawking", "_ho:_·king", "ˈɦɒːkɪŋ"), ("idaho", "_aj_·də·hoo", "ˈɑjdəɦou"), ("iowa", "_aj_·ə·wə", "ˈɑjəʋaː"),
    ("jake", "dzjeek", "ˈdʒeik"), ("johansson", "dzjoo·_hen_·sən", "dʒouˈɦɛnsən"), ("jolie", "zjoo·_lie_", "ʒouˈli"),
    ("keira", "_kie_·raa", "ˈkiːraː"), ("keith", "kieθ", "ˈkit"), ("kenneth", "_ken_·nəθ", "ˈkɛnət"),
    ("knightley", "_najt_·lie", "ˈnɑjtli"), ("leicester", "_les_·tər", "ˈlɛstəɹ"),
    ("massachusetts", "mes·sə·_tsjoe_·sets", "mɛsəˈtʃusəts"), ("mcconaughey", "mək·_kon_·nə·hee", "məˈkɔnəɦei"),
    ("meghan", "_meĝ_·ĝən", "ˈmɛɡən"), ("microsoft", "_maj_·kroo·soft", "ˈmɑjkrousɔft"),
    ("minneapolis", "min·nie·_ep_·pə·lis", "mɪniˈɛpəlɪs"), ("minnesota", "min·nə·_soo_·tə", "mɪnəˈsoutaː"),
    ("missouri", "miz·_zoe_·rie", "mɪˈzuri"), ("moore", "_mo:r_", "ˈmɔɹ"), ("new", "njoe", "ˈnju"),
    ("nicole", "nie·_kool_", "niˈkoul"), ("ohio", "oo·_haj_·oo", "ouˈɦɑjou"), ("oregon", "_or_·riĝ·ĝən", "ˈɔrɪɡən"),
    ("orleans", "_o:r_·lənz", "ˈɔɹləns"), ("paltrow", "_pel_·troo", "ˈpɛltrou"),
    ("pelosi", "pə·_loo_·sie", "pəˈlousi"), ("rihanna", "rie·_en_·nə", "riˈɛnaː"), ("rishi", "_risj_·sjie", "ˈrɪʃi"),
    ("scarlett", "_ska:r_·lət", "ˈskɑɹlət"), ("seattle", "sie·_jet_·təl", "siˈɛtəl"),
    ("stephen", "_stie_·vən", "ˈstivən"), ("sutherland", "_sə_·δər·lənd", "ˈsʏdəɹlənt"),
    ("swansea", "_swan_·zie", "ˈsʋɑnzi"), ("thatcher", "_θet_·sjər", "ˈtɛtʃəɹ"),
    ("toronto", "too·_ron_·too", "toᵊˈrɔntou"), ("trump", "_trəmp_", "ˈtrʏmp"), ("usain", "joe·_seen_", "juˈsein"),
    ("vancouver", "veng·_koe_·vər", "vɛŋˈkuvəɹ"), ("warwick", "_wor_·rik", "ˈʋɔrɪk"),
    ("washington", "_wasj_·sjing·tən", "ˈʋɑʃɪŋtən"), ("winslet", "_winz_·lət", "ˈʋɪnzlət"),
    ("wisconsin", "wis·_kon_·sin", "ʋɪˈskɔnsɪn"),
]


@pytest.mark.parametrize("name, respelling, reading", TAALADVIES)
def test_a_name_has_the_reading_of_team_taaladvies(name, respelling, reading):
    engine = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL"), fragments=packaged_fragments("nl-NL")))
    assert engine.transcribe_word(name) == reading


@pytest.mark.parametrize("name, phones, reading", [
    ("james", "JH EY1 M Z", "ˈdʒeims"), ("john", "JH AA1 N", "ˈdʒɔn"), ("clark", "K L AA1 R K", "ˈklɑɹk"),
    ("mccarthy", "M AH0 K AA1 R TH IY0", "məˈkɑɹti"), ("jessica", "JH EH1 S IH0 K AH0", "ˈdʒɛsɪkaː"),
    ("hudson", "HH AH1 D S AH0 N", "ˈɦʏtsən"), ("corey", "K AO1 R IY0", "ˈkoᵊri"), ("hank", "HH AE1 NG K", "ˈɦɛŋk"),
    ("lawrence", "L AA1 R AH0 N S", "ˈlɔrəns"), ("lauren", "L AA1 R AH0 N", "ˈlɔrən"), ("carla", "K AA1 R L AH0", "ˈkɑɹlaː"),
])
def test_the_sound_table(name, phones, reading):
    assert en.dutch_reading(name, phones) == reading


def test_the_sounds_of_nl_be():
    assert en.belgian("ˈdʒɔɹdʒ") == "ˈdʒɔrdʒ"
    assert packaged_lexicon("nl-BE")["cooper"] == "ˈkupər̥"
    assert packaged_lexicon("nl-BE")["walters"] == "ˈwɒːltərs"


def test_possessives():
    assert en.possessives("mike", "ˈmɑjk") == {"mikes": "ˈmɑjks", "mike's": "ˈmɑjks"}
    assert en.possessives("james", "ˈdʒeims") == {}
    assert packaged_lexicon("nl-NL")["kevins"] == "ˈkɛvɪns"


def test_each_name_from_team_taaladvies_is_compared():
    lines = en.NAMES.read_text(encoding="utf-8").splitlines()[1:]
    cited = {line.split("\t")[0] for line in lines if "\tTeam Taaladvies" in line}
    assert cited <= {name for name, _, _ in TAALADVIES}


@pytest.mark.parametrize("code, frans, laurens", [("nl-NL", "ˈfrɑns", "ˈlɑurəns"), ("nl-BE", "ˈfrɑns", "ˈlɑurəns")])
def test_frans_and_laurens_are_dutch(code, frans, laurens):
    engine = G2P(code, pipeline=Pipeline(lexicon=packaged_lexicon(code), fragments=packaged_fragments(code)))
    assert [engine.transcribe_word(word) for word in ("Frans", "Laurens")] == [frans, laurens]


def test_a_dutch_word_is_no_english_name():
    assert "streep" not in packaged_lexicon("nl-NL")
    assert packaged_lexicon("nl-NL").get("news") == "ˈnjus"


@pytest.mark.parametrize("code", ["nl-NL", "nl-BE"])
def test_each_name_has_its_row_or_the_rules_read_it(code):
    rows = en.word_rows.read_rows(en.SOURCES / code / "word_rows.tsv")
    rules = G2P(code, pipeline=Pipeline(fragments=packaged_fragments(code)))
    without_row = 0
    for line in en.NAMES.read_text(encoding="utf-8").splitlines()[1:]:
        name, phones, source = line.split("\t")
        reading = en.dutch_reading(name, phones)
        reading = en.belgian(reading) if code == "nl-BE" else reading
        if name in rows:
            assert rows[name] == (reading, "loanword", source + en.NOTE)
        else:
            without_row += 1
            assert rules.transcribe_word(name) == reading, name
    assert without_row < 20

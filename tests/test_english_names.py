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
    ("george", "dzjo:rdzj", "ˈdʒɔɹtʃ"), ("clooney", "_kloe_·nie", "ˈkluni"), ("jake", "dzjeek", "ˈdʒeik"),
    ("ethan", "_ie_·θən", "ˈitən"), ("keith", "kieθ", "ˈkit"), ("thatcher", "_θet_·sjər", "ˈtɛtʃəɹ"),
    ("trump", "_trəmp_", "ˈtrʏmp"), ("detroit", "die·_trojt_", "dɪˈtrɔit"), ("idaho", "_aj_·də·hoo", "ˈɑjdəɦou"),
    ("delaware", "_del_·lə·we:r", "ˈdɛləʋɛːɹ"), ("massachusetts", "mes·sə·_tsjoe_·sets", "mɛsəˈtʃusəts"),
    ("ohio", "oo·_haj_·oo", "ouˈɦɑjou"), ("wisconsin", "wis·_kon_·sin", "ʋɪˈskɔnsən"),
    ("seattle", "sie·_jet_·təl", "siˈɛtəl"), ("vancouver", "veng·_koe_·vər", "vɛŋˈkuvəɹ"),
    ("cambridge", "_keem_·bridzj", "ˈkeimbrɪtʃ"), ("leicester", "_les_·tər", "ˈlɛstəɹ"),
    ("washington", "_wasj_·sjing·tən", "ˈʋɑʃɪŋtən"), ("hawking", "_ho:_·king", "ˈɦɒːkɪŋ"),
    ("sutherland", "_sə_·δər·lənd", "ˈsʏdəɹlənt"), ("stephen", "_stie_·vən", "ˈstivən"),
]


@pytest.mark.parametrize("name, respelling, reading", TAALADVIES)
def test_a_name_has_the_reading_of_team_taaladvies(name, respelling, reading):
    engine = G2P("nl-NL", pipeline=Pipeline(lexicon=packaged_lexicon("nl-NL"), fragments=packaged_fragments("nl-NL")))
    assert engine.transcribe_word(name) == reading


@pytest.mark.parametrize("name, phones, reading", [
    ("james", "JH EY1 M Z", "ˈdʒeims"), ("john", "JH AA1 N", "ˈdʒɔn"), ("clark", "K L AA1 R K", "ˈklɑɹk"),
    ("mccarthy", "M AH0 K AA1 R TH IY0", "məˈkɑɹti"), ("jessica", "JH EH1 S IH0 K AH0", "ˈdʒɛsɪkaː"),
    ("hudson", "HH AH1 D S AH0 N", "ˈɦʏtsən"), ("corey", "K AO1 R IY0", "ˈkoᵊri"), ("hank", "HH AE1 NG K", "ˈɦɛŋk"),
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

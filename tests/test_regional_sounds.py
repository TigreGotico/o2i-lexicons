"""The sounds of a variety in a national lexicon entry."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from regional_sounds import RegionalSounds, replacements, sounds  # noqa: E402

#: The rule readings of a few words: the variety has an apical sibilant, no [v], and [ɾ] as [h] before a consonant.
NATION = {"casa": "ˈkazɐ", "mesa": "ˈmezɐ", "asa": "ˈazɐ", "rosa": "ˈʁozɐ", "usa": "ˈuzɐ", "vaca": "ˈvakɐ",
          "vela": "ˈvɛlɐ", "vida": "ˈvidɐ", "uva": "ˈuvɐ", "carta": "ˈkaɾtɐ", "porta": "ˈpoɾtɐ", "caro": "ˈkaɾu",
          "leão": "ˈljɐ̃w̃"}
REGION = {"casa": "ˈkaz̺ɐ", "mesa": "ˈmez̺ɐ", "asa": "ˈaz̺ɐ", "rosa": "ˈʁoz̺ɐ", "usa": "ˈuz̺ɐ", "vaca": "ˈbakɐ",
          "vela": "ˈbɛlɐ", "vida": "ˈbidɐ", "uva": "ˈubɐ", "carta": "ˈkahtɐ", "porta": "ˈpohtɐ", "caro": "ˈkaɾu",
          "leão": "leˈɐ̃w̃"}


@pytest.fixture(scope="module")
def variety():
    return RegionalSounds(NATION, REGION)


@pytest.mark.parametrize("word, entry, reading", [
    ("casa", "ˈkazɐ", "ˈkaz̺ɐ"),        # the entry is the rule reading, and so is the result
    ("rosa", "ˈʁɔzɐ", "ˈʁɔz̺ɐ"),        # the vowel of the dictionary stays, and the sibilant is regional
    ("vela", "vɛˈla", "bɛˈla"),          # the stress of the dictionary stays
    ("porta", "ˈpɔɾtɐ", "ˈpɔhtɐ"),       # a sound that depends on the next consonant only
    ("caro", "ˈkɐɾu", "ˈkɐɾu"),          # the same sound before a vowel does not change
    ("leão", "ˈljɐ̃w̃", "leˈɐ̃w̃"),       # the glide is a syllable of its own, so the mark goes after it
])
def test_an_entry_gets_the_sounds_of_the_variety(variety, word, entry, reading):
    assert variety.read(word, entry) == reading


def test_neighbours_alone_never_add_a_sound():
    # Each [o] of the rules becomes [ow], but the entry of "novo" has an [o] that the rules do not have.
    nation = {"lobo": "ˈlobu", "bobo": "ˈbobu", "globo": "ˈɡlobu", "todo": "ˈtodu", "novo": "ˈnubu"}
    region = {word: reading.replace("o", "ow") for word, reading in nation.items()}
    assert RegionalSounds(nation, region).read("novo", "ˈnobu") == "ˈnobu"
    assert RegionalSounds(nation, region).read("lobo", "ˈlobu") == "ˈlowbu"


def test_a_variety_can_keep_the_close_vowels_of_the_entry():
    nation = {"dono": "ˈdonu", "sono": "ˈsonu", "tono": "ˈtonu", "mono": "ˈmonu"}
    region = {word: reading.replace("o", "ɔ") for word, reading in nation.items()}
    assert RegionalSounds(nation, region).read("dono", "ˈdonu") == "ˈdɔnu"
    assert RegionalSounds(nation, region, keep_mid=True).read("dono", "ˈdonu") == "ˈdonu"


def test_an_added_sound_goes_with_the_sound_before_it():
    assert replacements(sounds("ˈtoɾu"), sounds("ˈtwoɾu")) == ["tw", "o", "ɾ", "u"]


#: [l] is [ʎ] after [i], and [j] before a vowel is a syllable of its own. Before [o] the other words keep their [l].
NATION_L = {"lobo": "ˈlobu", "lodo": "ˈlodu", "logo": "ˈloɡu", "loto": "ˈlotu", "lona": "ˈlonɐ", "piloto": "piˈlɔtu",
            "dieta": "ˈdjɛtɐ", "fria": "ˈfɾjɐ"}
REGION_L = {**NATION_L, "piloto": "piˈʎɔtu", "dieta": "diˈɛtɐ", "fria": "ˈfɾjɐ"}


@pytest.mark.parametrize("word, entry, reading", [
    ("piloto", "piˈlotu", "piˈʎotu"),    # the change in the word itself wins over the other [lo]
    ("dieta", "ˈdjetɐ", "diˈetɐ"),       # also when a glide becomes a vowel
])
def test_a_change_of_the_word_stays_beside_another_vowel(word, entry, reading):
    assert RegionalSounds(NATION_L, REGION_L).read(word, entry) == reading


def test_the_other_words_decide_when_the_rules_change_nothing_here():
    # [s] is apical before [ɛ]. The rules read "inseto" with [ɨ], and the entry has [ɛ].
    nation = {"sela": "ˈsɛlɐ", "seta": "ˈsɛtɐ", "sete": "ˈsɛtɨ", "sebe": "ˈsɛbɨ", "cela": "ˈsɛlɐ", "inseto": "ĩsɨˈtu"}
    region = {word: reading.replace("sɛ", "s̺ɛ") for word, reading in nation.items()}
    assert RegionalSounds(nation, region).read("inseto", "ĩˈsɛtu") == "ĩˈs̺ɛtu"


def test_a_sound_that_the_entry_has_is_not_added_again():
    # The rules read ⟨ng⟩ as [ŋ], and the region as [ŋx]. The entry has both sounds of the compound.
    nation = {"rijngrens": "ˈrɛiŋrəns", "gaan": "χaːn", "goed": "χut", "geel": "χeil", "gil": "χɪl", "acht": "ɑχt"}
    region = {word: reading.replace("χ", "x").replace("ŋ", "ŋx") for word, reading in nation.items()}
    assert RegionalSounds(nation, region).read("rijngrens", "ˈrɛinχrɛns") == "ˈrɛinxrɛns"

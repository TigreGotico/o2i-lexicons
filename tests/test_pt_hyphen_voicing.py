"""A final sibilant voices at the member boundary of a hyphenated word.

[ʒ] before a voiced consonant and nothing before [ʒ] (Cruz-Ferreira 1999: 128), [z] before a vowel
(Mateus & d'Andrade 2000: ch.2): the sandhi rules of pt-PT, which the joined words follow too.
"""
import re
from pathlib import Path

import pytest

import o2i_lexicons

DATA = Path(o2i_lexicons.__file__).parent / "data"
CODES = sorted(p.name for p in DATA.iterdir() if p.name == "pt-MO" or p.name.startswith("pt-PT"))
VOICED = re.compile("(?:ʃ|s̺)[ˈˌ]?[bdɡvzʒmnɲlɫʎɾʁʀ]")
BEFORE_VOWEL = re.compile("ʃ[ˈˌ]?[aeiouɐɛɔɨəɑyø]")
#: The spellings of an [ʃ] that starts a syllable inside a member.
SPELLED = re.compile("(?:ch|sh|x)(?=[aeiouáàâãéêíóôõú])")


def hyphenated(code: str) -> dict[str, str]:
    lines = o2i_lexicons.tsv_path(code).read_text(encoding="utf-8").splitlines()
    return {word: ipa for word, ipa in (line.split("\t") for line in lines) if "-" in word}


@pytest.mark.parametrize("code", CODES)
def test_no_voiceless_sibilant_before_a_voiced_sound_at_a_boundary(code):
    rows = hyphenated(code)
    assert [w for w, ipa in rows.items() if VOICED.search(ipa)] == []
    assert [w for w, ipa in rows.items()
            if len(BEFORE_VOWEL.findall(ipa)) > len(SPELLED.findall(w))] == []


@pytest.mark.parametrize("word, reading", [
    ("agrostis-branco", "ɐɡɾɔʃˌtiʒˈbɾɐ̃ku"),
    ("agrostis-gigante", "ɐɡɾɔʃˌtiʒiˈɡɐ̃tɨ"),
    ("erva-das-azeitonas", "ˌɛɾvɐdɐzɐzejˈtonɐʃ"),
    ("pós-apocalíptico", "ˌpɔzɐpɔkɐˈliptiku"),
])
def test_the_pt_pt_reading(word, reading):
    assert hyphenated("pt-PT")[word] == reading


def reading(code: str, word: str) -> str:
    """The row of the variety, or the pt-PT row that it inherits."""
    return hyphenated(code).get(word) or hyphenated("pt-PT")[word]


@pytest.mark.parametrize("code, sound", [
    *[(f"pt-PT-x-{name}", "ʒ") for name in ("acores", "algarve", "sao-miguel")],
    *[(f"pt-PT-x-{name}", "z̺") for name in ("alfena", "aveiro", "beira", "minho", "tras-os-montes", "viana")],
    *[(f"pt-PT-x-{name}", "z") for name in ("alentejo", "braga", "lisbon", "madeira", "porto", "terceira")],
    ("pt-PT", "z"), ("pt-MO", "z"),
])
def test_the_final_s_of_a_member_before_a_vowel(code, sound):
    assert re.search("d[ɐɔu](z̺|z|ʒ)ˈ?[ɐa]", reading(code, "erva-das-azeitonas")).group(1) == sound


@pytest.mark.parametrize("name, sound", [
    *[(name, "ʒ") for name in ("acores", "sao-miguel")],
    *[(name, "z̺") for name in ("alfena", "aveiro", "beira", "minho")],
    *[(name, "z") for name in ("algarve", "tras-os-montes", "viana")],
])
def test_the_final_z_of_a_member_before_a_vowel(name, sound):
    assert re.search("ʁo(z̺|z|ʒ)ɐ", reading(f"pt-PT-x-{name}", "arroz-arbório")).group(1) == sound


@pytest.mark.parametrize("name", ["algarve", "tras-os-montes", "viana", "beira", "sao-miguel"])
def test_no_sibilant_stays_before_zh(name):
    assert "tiʒi" in reading(f"pt-PT-x-{name}", "agrostis-gigante").replace("ˈ", "")


@pytest.mark.parametrize("name", ["tras-os-montes", "viana"])
@pytest.mark.parametrize("word, part", [("anis-verde", "niʒˈ"), ("trombeta-dos-mortos", "duʒˈm")])
def test_an_apical_variety_voices_before_a_voiced_consonant(name, word, part):
    assert part in reading(f"pt-PT-x-{name}", word)


@pytest.mark.parametrize("name", ["acores", "algarve", "beira", "sao-miguel"])
def test_the_member_keeps_the_vowel_of_the_variety(name):
    assert "syʒ" in reading(f"pt-PT-x-{name}", "alcaçuz-da-américa").replace("\u033a", "")


@pytest.mark.parametrize("word, part", [("erva-dos-unheiros", "dɔz̺u"), ("trombeta-dos-anjos", "dɔˈz̺ɐ̃")])
def test_beira_reads_dos_with_its_vowel(word, part):
    assert part in reading("pt-PT-x-beira", word)


@pytest.mark.parametrize("word, ipa", [
    ("rosa-do-lobo", "ˌʁɔzɐduˈlobu"),
    ("borboleta-axadrezada", "buɾbuˌletɐɐʃɐdɾɨˈzadɐ"),
    ("estrela-do-mar-vermelha-do-mediterrâneo", "iʃˌtɾelɐduˌmaɾvɨɾˌmeʎɐdumɨditɨˈʁɐnju"),
])
def test_terceira_keeps_the_height_of_the_dictionary(word, ipa):
    assert hyphenated("pt-PT-x-terceira")[word] == ipa


@pytest.mark.parametrize("code", ["en-GB", "en-US"])
def test_strange_looking_has_no_vowel_after_the_affricate(code):
    assert hyphenated(code)["strange-looking"] == "ˈstɹeɪndʒlʊkɪŋ"

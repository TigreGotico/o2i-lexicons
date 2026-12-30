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
VOICED = re.compile("ʃ[ˈˌ]?[bdɡvzʒmnɲlɫʎɾʁʀ]")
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
    ("rosa-do-lobo", "ˌʁɔzɐduˈlobu"),
    ("borboleta-axadrezada", "buɾbuˌletɐɐʃɐdɾɨˈzadɐ"),
    ("estrela-do-mar-vermelha-do-mediterrâneo", "iʃˌtɾelɐduˌmaɾvɨɾˌmeʎɐdumɨditɨˈʁɐnju"),
])
def test_the_pt_pt_reading(word, reading):
    assert hyphenated("pt-PT")[word] == reading


@pytest.mark.parametrize("code", ["en-GB", "en-US"])
def test_strange_looking_has_no_vowel_after_the_affricate(code):
    assert hyphenated(code)["strange-looking"] == "ˈstɹeɪndʒlʊkɪŋ"

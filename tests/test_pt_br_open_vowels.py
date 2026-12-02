"""The pt-BR patch gives an open stressed vowel to words whose sources agree on it."""
import orthography2ipa as o2i

# Height from Michaelis, confirmed by NILC or pt.wiktionary. The IPA is the rules
# output (hora ˈoɾɐ, nova ˈnovɐ, ...) with only the stressed vowel opened.
OPEN = {
    "hora": "ˈɔɾɐ",
    "nova": "ˈnɔvɐ",
    "festa": "ˈfɛstɐ",
    "porta": "ˈpɔɾtɐ",
    "escola": "isˈkɔlɐ",
}
# bolo and medo read close in the rules; medo has two VOLP entries with two heights.
CLOSE_CONTROLS = ("bolo", "medo")


def patched():
    return o2i.packaged_lexicon("pt-BR", patches=True)


def test_open_vowel_words_get_the_sourced_reading():
    lexicon = patched()
    assert {w: lexicon.get(w) for w in OPEN} == OPEN


def test_words_with_a_close_or_mixed_height_have_no_open_row():
    lexicon = patched()
    assert {w: lexicon.get(w) for w in CLOSE_CONTROLS} == {"bolo": None, "medo": None}

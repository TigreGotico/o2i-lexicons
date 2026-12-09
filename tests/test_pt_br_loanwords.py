"""The pt-BR patch file gives English loanwords the reading that a Brazilian source prints."""
import json
import sys
from pathlib import Path

import pytest

from orthography2ipa import G2P, Pipeline, packaged_lexicon

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402

INPUT = ROOT / "sources" / "pt-BR" / "loanwords.tsv"
PATCHES = ROOT / "o2i_lexicons" / "data" / "patches" / "pt-BR"
EXCEPTIONS = ROOT / "o2i_lexicons" / "data" / "pt-BR"

# The first Brazil reading that the en.wiktionary pt-IPA line of each word
# prints (the oldid in the row URL of the input), without the syllable dots.
# download and upload are readings that the maintainer fixed.
# The rules read upload as uˈpload.
# The rules read these words as: download dow̃ˈload, show ˈsow, site ˈsit͡ʃi,
# software sofiˈtwaɾi, feedback feeˈd͡ʒibak, shopping ˈsopĩɡ, design ˈdeziɡn.
EXPECTED = {
    "show": "ˈʃow",
    "site": "ˈsajt͡ʃi",
    "software": "ˈsɔft͡ʃiwɛɾ",
    "feedback": "fid͡ʒiˈbɛki",
    "shopping": "ˈʃɔpĩ",
    "design": "deˈzajni",
    "online": "õˈlajni",
    "login": "loˈɡĩ",
    "mouse": "ˈmawzi",
    "link": "ˈlĩki",
    "hashtag": "ʁɛʃiˈtɛɡi",
    "playlist": "plejˈlist͡ʃi",
    "streaming": "isˈtɾĩmĩ",
    "app": "ˈɛpi",
    "chat": "ˈʃat͡ʃi",
    "backup": "beˈkapi",
    "laptop": "lɛpiˈtɔpi",
    "notebook": "nowt͡ʃiˈbuki",
    "smartphone": "izmaɾt͡ʃiˈfõni",
    "marketing": "ˈmaɾket͡ʃĩ",
    "delivery": "deˈliveɾi",
    "internet": "ĩteɾˈnɛt͡ʃi",
    "hardware": "ˈʁaɾdwɛɾ",
    "download": "dawnˈlowd͡ʒi",
    "upload": "aˈplowd͡ʒi",
    "ok": "oˈkej",
    "startup": "istaɾˈtapi",
    "mail": "ˈmejw",
    "email": "iˈmejw",
    "game": "ˈɡejmi",
    "podcast": "pod͡ʒiˈkɛst͡ʃi",
}


def patched():
    return G2P("pt-BR", pipeline=Pipeline(lexicon=packaged_lexicon("pt-BR", patches=True)))


def test_the_loanwords_read_as_the_source_prints_them():
    g2p = patched()
    assert {w: g2p.transcribe(w) for w in EXPECTED} == EXPECTED


def test_every_input_row_is_in_the_patch_file_with_its_source():
    rows = bl.read_loanwords(INPUT)
    entries = dict(line.split("\t") for line in
                   (PATCHES / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((PATCHES / "nilc.meta.json").read_text(encoding="utf-8"))
    assert len(rows) == 48 and meta["loanword_rows"]["count"] == 48
    assert {w: entries[w] for w in rows} == {w: ipa.replace("ˌ", "") for w, (ipa, _, _, _) in rows.items()}
    assert meta["gaps"]["site"] == (
        "lead: pt-BR English loan spelling; en.wiktionary revision 95868120 gives the reading; "
        "it prints /ˈsaj.t͡ʃi/ [ˈsaɪ̯.t͡ʃi]")
    assert meta["loanword_rows"]["rows"]["site"]["url"] == (
        "https://en.wiktionary.org/w/index.php?title=site&oldid=95868120")
    assert "--loanwords loanwords.tsv" in meta["build_command"]
    for word in ("download", "upload"):
        assert meta["loanword_rows"]["rows"][word] == {
            "source": "maintainer decision", "url": "", "printed": ""}
        assert meta["gaps"][word] == (
            "lead: pt-BR English loan spelling; maintainer decision gives the reading")


def test_the_input_words_are_not_exceptions():
    exceptions = {line.split("\t")[0] for line in
                  (EXCEPTIONS / "nilc.tsv").read_text(encoding="utf-8").splitlines()}
    assert not exceptions & set(bl.read_loanwords(INPUT))


def test_the_rules_alone_misread_every_input_word():
    g2p = G2P("pt-BR")
    rows = bl.read_loanwords(INPUT)
    assert [w for w, (ipa, _, _, _) in rows.items() if g2p.transcribe(w) == ipa] == []


def test_the_merge_replays_to_the_packaged_files(tmp_path):
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / name).write_bytes((PATCHES / name).read_bytes())
    bl.rewrite_loanwords(tmp_path, EXCEPTIONS, INPUT)
    for name in ("nilc.tsv", "nilc.meta.json"):
        assert (tmp_path / name).read_bytes() == (PATCHES / name).read_bytes()


def test_a_word_listed_twice_stops_the_merge(tmp_path):
    lines = INPUT.read_text(encoding="utf-8").splitlines()
    path = tmp_path / "loanwords.tsv"
    path.write_text("\n".join(lines + [lines[1]]) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="lists a word twice"):
        bl.read_loanwords(path)


def test_a_word_the_build_already_emits_stops_the_merge():
    with pytest.raises(SystemExit, match="already emits"):
        bl.merge_loanwords({"show": "ˈʃow"}, {"gaps": {}, "reasons": {}}, INPUT)


def test_the_merge_drops_the_secondary_stress_mark():
    rows = bl.read_loanwords(INPUT)
    assert [w for w, (ipa, _, _, _) in rows.items() if "ˌ" in ipa] == [
        "feedback", "laptop", "notebook", "podcast"]
    entries = dict(line.split("\t") for line in
                   (PATCHES / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    assert not [w for w, ipa in entries.items() if "ˌ" in ipa]


def test_the_game_row_prints_the_verb_form_of_gamar_too():
    meta = json.loads((PATCHES / "nilc.meta.json").read_text(encoding="utf-8"))
    assert meta["loanword_rows"]["rows"]["game"]["printed"].endswith("verb form of gamar: /ˈɡɐ̃.mi/")


def test_the_exception_sidecar_carries_the_loanwords_option_too():
    meta = json.loads((EXCEPTIONS / "nilc.meta.json").read_text(encoding="utf-8"))
    assert meta["build_command"].endswith("--loanwords loanwords.tsv")


def test_pruning_a_loanword_row_leaves_the_merge_working(tmp_path):
    import prune_check
    for name in ("nilc.tsv", "nilc.meta.json"):
        (tmp_path / name).write_bytes((PATCHES / name).read_bytes())
    entries = dict(line.split("\t") for line in
                   (tmp_path / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((tmp_path / "nilc.meta.json").read_text(encoding="utf-8"))
    del entries["mouse"]
    prune_check.forget(meta, ["mouse"])
    assert meta["loanword_rows"]["count"] == 47 and meta["loanword_rows"]["pruned"] == ["mouse"]
    bl.lb.write_lexicon(tmp_path, "nilc", entries, meta)
    exceptions = tmp_path / "exceptions"
    exceptions.mkdir()
    for name in ("nilc.tsv", "nilc.meta.json"):
        (exceptions / name).write_bytes((EXCEPTIONS / name).read_bytes())
    bl.rewrite_loanwords(tmp_path, exceptions, INPUT)
    after = dict(line.split("\t") for line in
                 (tmp_path / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    assert "mouse" not in after and after["site"] == "ˈsajt͡ʃi"
    assert json.loads((tmp_path / "nilc.meta.json").read_text(encoding="utf-8"))[
        "loanword_rows"]["count"] == 47


def test_the_reader_accepts_stripped_trailing_tabs_and_rejects_an_unknown_source(tmp_path):
    path = tmp_path / "loanwords.tsv"
    path.write_text("word\tipa\tsource\turl\tprinted\nupload\taˈplowd͡ʒi\tmaintainer decision\n",
                    encoding="utf-8")
    assert bl.read_loanwords(path) == {"upload": ("aˈplowd͡ʒi", "maintainer decision", "", "")}
    path.write_text("word\tipa\tsource\turl\tprinted\nupload\taˈplowd͡ʒi\tsomeone said so\n",
                    encoding="utf-8")
    with pytest.raises(SystemExit, match="no valid source"):
        bl.read_loanwords(path)

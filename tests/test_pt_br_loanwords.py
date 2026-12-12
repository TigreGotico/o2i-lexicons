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
    "videogame": "videoˈɡejmi",
    # A regular plural is its singular with [s]. The rules read these words as:
    # sites ˈsit͡ʃis, links ˈlĩks, apps ˈaps, downloads dow̃ˈloads, games ˈɡɐ̃mis.
    "sites": "ˈsajt͡ʃis",
    "links": "ˈlĩkis",
    "apps": "ˈɛpis",
    "shows": "ˈʃows",
    "downloads": "dawnˈlowd͡ʒis",
    "emails": "iˈmejws",
    "mails": "ˈmejws",
    "games": "ˈɡejmis",
    "gamers": "ˈɡejmeɾs",
    "logins": "loˈɡĩs",
    "notebooks": "nowt͡ʃiˈbukis",
    "videogames": "videoˈɡejmis",
}


def patch_meta():
    return json.loads((PATCHES / "nilc.meta.json").read_text(encoding="utf-8"))


def pruned():
    return frozenset(patch_meta().get("loanword_rows", {}).get("pruned", ()))


def live_rows():
    """The input rows that the packaged patch file holds: all but the pruned words."""
    return {w: row for w, row in bl.read_loanwords(INPUT).items() if w not in pruned()}


def patched():
    return G2P("pt-BR", pipeline=Pipeline(lexicon=packaged_lexicon("pt-BR", patches=True)))


def copy_files(source, target):
    target.mkdir(exist_ok=True)
    for name in ("nilc.tsv", "nilc.meta.json"):
        (target / name).write_bytes((source / name).read_bytes())
    return target


def test_the_loanwords_read_as_the_source_prints_them():
    g2p = patched()
    expected = {w: ipa for w, ipa in EXPECTED.items() if w not in pruned()}
    assert {w: g2p.transcribe(w) for w in expected} == expected


def test_every_input_row_is_in_the_patch_file_with_its_source():
    rows = live_rows()
    entries = dict(line.split("\t") for line in
                   (PATCHES / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = patch_meta()
    assert meta["loanword_rows"]["count"] == len(rows)
    assert set(meta["loanword_rows"]["rows"]) == set(rows)
    assert {w: entries[w] for w in rows} == {w: ipa.replace("ˌ", "") for w, (ipa, _, _, _) in rows.items()}
    for word, (_, source, url, printed) in rows.items():
        assert meta["loanword_rows"]["rows"][word] == {"source": source, "url": url, "printed": printed}
        gap = meta["gaps"][word]
        assert gap.startswith("lead: pt-BR English loan spelling")
        assert f"; {source} gives the reading" in gap
        assert gap.endswith(f"; it prints {printed}" if printed else "gives the reading")
    assert "--loanwords loanwords.tsv" in meta["build_command"]


def test_the_input_words_are_not_exceptions():
    exceptions = {line.split("\t")[0] for line in
                  (EXCEPTIONS / "nilc.tsv").read_text(encoding="utf-8").splitlines()}
    assert not exceptions & set(bl.read_loanwords(INPUT))


def test_the_rules_alone_misread_every_live_input_word():
    g2p = G2P("pt-BR")
    assert [w for w, (ipa, _, _, _) in live_rows().items() if g2p.transcribe(w) == ipa.replace("ˌ", "")] == []


def test_the_merge_replays_to_the_packaged_files(tmp_path):
    patches = copy_files(PATCHES, tmp_path / "patches")
    exceptions = copy_files(EXCEPTIONS, tmp_path / "exceptions")
    bl.rewrite_loanwords(patches, exceptions, INPUT)
    for name in ("nilc.tsv", "nilc.meta.json"):
        assert (patches / name).read_bytes() == (PATCHES / name).read_bytes()
        assert (exceptions / name).read_bytes() == (EXCEPTIONS / name).read_bytes()


def test_a_word_listed_twice_stops_the_merge(tmp_path):
    lines = INPUT.read_text(encoding="utf-8").splitlines()
    path = tmp_path / "loanwords.tsv"
    path.write_text("\n".join(lines + [lines[1]]) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="lists a word twice"):
        bl.read_loanwords(path)


def test_a_word_the_build_already_emits_stops_the_merge():
    word = next(iter(bl.read_loanwords(INPUT)))
    with pytest.raises(SystemExit, match="already emits"):
        bl.merge_loanwords({word: "x"}, {"gaps": {}, "reasons": {}}, INPUT)


def test_the_merge_drops_the_secondary_stress_mark():
    marked = [w for w, (ipa, _, _, _) in bl.read_loanwords(INPUT).items() if "ˌ" in ipa]
    assert marked
    entries = dict(line.split("\t") for line in
                   (PATCHES / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    assert not [w for w, ipa in entries.items() if "ˌ" in ipa]


def plural_rows():
    return {w: row for w, row in bl.read_loanwords(INPUT).items()
            if row[1].startswith(bl.LOANWORD_PLURAL)}


def test_a_plural_row_is_its_singular_row_with_s():
    rows = bl.read_loanwords(INPUT)
    plurals = plural_rows()
    assert len(plurals) == 43
    for word, (ipa, source, url, printed) in plurals.items():
        singular = source.removeprefix(bl.LOANWORD_PLURAL)
        assert word == singular + "s"
        assert (ipa, url, printed) == (rows[singular][0] + "s", *rows[singular][2:])


def test_the_final_s_of_a_plural_row_voices_before_a_vowel():
    assert patched().transcribe("os sites e os links") == "us ˈsajt͡ʃiz i uz ˈlĩkis"


def test_a_hyphenated_plural_reads_through_the_row_of_its_last_part():
    g2p = patched()
    assert g2p.transcribe("e-mails") == "i ˈmejws"
    assert g2p.transcribe("video-games") == "viˌdeu ˈɡejmis"


@pytest.mark.parametrize("row, why", [
    ("sites\tˈsit͡ʃis\tregular plural of site\t{url}\t{printed}", "another reading"),
    ("sites\tˈsajt͡ʃis\tregular plural of site\t\t", "no URL of the singular"),
    ("sitess\tˈsajt͡ʃiss\tregular plural of sites\t{url}\t{printed}", "the plural of a plural"),
    ("pens\tˈpẽjs\tregular plural of pen", "no singular row"),
    ("stories\tisˈtɔɾis\tregular plural of story\t{url}\t{printed}", "not the singular with s"),
])
def test_a_plural_row_that_is_not_its_singular_with_s_stops_the_merge(tmp_path, row, why):
    lines = [line for line in INPUT.read_text(encoding="utf-8").splitlines()
             if not line.startswith("sites\t")]
    _, _, url, printed = bl.read_loanwords(INPUT)["site" if "stories" not in row else "story"]
    extra = [row.format(url=url, printed=printed)]
    if why == "the plural of a plural":
        extra.append(f"sites\tˈsajt͡ʃis\tregular plural of site\t{url}\t{printed}")
    path = tmp_path / "loanwords.tsv"
    path.write_text("\n".join(lines + extra) + "\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="has no valid source"):
        bl.read_loanwords(path)


def test_the_game_row_prints_both_readings_of_the_page():
    printed = bl.read_loanwords(INPUT)["game"][3]
    assert printed == "/ˈɡej.mi/ [ˈɡeɪ̯.mi]; /ˈɡɐ̃.mi/"


def test_the_exception_sidecar_carries_the_loanwords_option_too():
    meta = json.loads((EXCEPTIONS / "nilc.meta.json").read_text(encoding="utf-8"))
    assert meta["build_command"].endswith("--loanwords loanwords.tsv")


def prune_one(tmp_path):
    """Prune the first live row the way prune_check does; return the copies and the word."""
    import prune_check
    patches = copy_files(PATCHES, tmp_path / "patches")
    exceptions = copy_files(EXCEPTIONS, tmp_path / "exceptions")
    word = sorted(live_rows())[0]
    entries = dict(line.split("\t") for line in
                   (patches / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((patches / "nilc.meta.json").read_text(encoding="utf-8"))
    del entries[word]
    prune_check.forget(meta, [word])
    bl.lb.write_lexicon(patches, "nilc", entries, meta)
    return patches, exceptions, word


def test_pruning_a_loanword_row_leaves_the_merge_working(tmp_path, capsys):
    patches, exceptions, word = prune_one(tmp_path)
    rows = len(live_rows())
    meta = json.loads((patches / "nilc.meta.json").read_text(encoding="utf-8"))
    assert meta["loanword_rows"]["count"] == rows - 1
    assert word in meta["loanword_rows"]["pruned"]
    bl.rewrite_loanwords(patches, exceptions, INPUT)
    after = dict(line.split("\t") for line in
                 (patches / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((patches / "nilc.meta.json").read_text(encoding="utf-8"))
    assert word not in after and meta["loanword_rows"]["count"] == rows - 1
    assert word in meta["loanword_rows"]["pruned"]
    assert f"loanword row skipped: {word} is in loanword_rows.pruned; " \
           f"restore it with --restore-loanword {word}" in capsys.readouterr().out


def test_a_restored_word_returns_and_leaves_pruned(tmp_path):
    patches, exceptions, word = prune_one(tmp_path)
    bl.rewrite_loanwords(patches, exceptions, INPUT, restore=[word])
    after = dict(line.split("\t") for line in
                 (patches / "nilc.tsv").read_text(encoding="utf-8").splitlines())
    meta = json.loads((patches / "nilc.meta.json").read_text(encoding="utf-8"))
    assert word in after
    assert set(meta["loanword_rows"].get("pruned", ())) == pruned()
    assert (patches / "nilc.tsv").read_bytes() == (PATCHES / "nilc.tsv").read_bytes()


def test_the_full_build_reads_the_pruned_words_of_the_packaged_sidecar(tmp_path):
    patches, _, word = prune_one(tmp_path)
    assert bl.pruned_loanwords(patches) == pruned() | {word}
    assert bl.pruned_loanwords(patches, restore=[word]) == pruned()
    assert bl.pruned_loanwords(tmp_path / "missing") == frozenset()
    entries, meta = {}, {"gaps": {}, "reasons": {}}
    bl.merge_loanwords(entries, meta, INPUT, pruned=bl.pruned_loanwords(patches))
    assert word not in entries and meta["loanword_rows"]["pruned"] == sorted(pruned() | {word})


def test_the_merge_only_option_needs_an_input(capsys):
    with pytest.raises(SystemExit) as stop:
        bl.main(["pt-BR", "nilc", "--merge-only"])
    assert stop.value.code == 2
    assert "--merge-only needs --open-vowels, --verb-forms, --strong-preterite, --infopedia-assumed, --loanwords, --pt-pt-rows, --country-names or --pt-pt-removed" in capsys.readouterr().err


def write_input(tmp_path, *rows):
    path = tmp_path / "loanwords.tsv"
    path.write_text("word\tipa\tsource\turl\tprinted\n" + "".join(r + "\n" for r in rows),
                    encoding="utf-8")
    return path


def test_the_reader_accepts_stripped_trailing_tabs(tmp_path):
    path = write_input(tmp_path, "upload\taˈplowd͡ʒi\tmaintainer decision")
    assert bl.read_loanwords(path) == {"upload": ("aˈplowd͡ʒi", "maintainer decision", "", "")}


URL = "https://en.wiktionary.org/w/index.php?title=site&oldid=95868120"


@pytest.mark.parametrize("row", [
    "upload\taˈplowd͡ʒi\tsomeone said so",
    "site\tˈsajt͡ʃi\ten.wiktionary revision 95868120\t\t/ˈsaj.t͡ʃi/",
    f"site\tˈsajt͡ʃi\ten.wiktionary revision 1\t{URL}\t/ˈsaj.t͡ʃi/",
    URL.join(["bug\tˈbuɡi\ten.wiktionary revision 95868120\t", "\t/ˈbu.ɡi/"]),
    "upload\taˈplowd͡ʒi\tmaintainer decision\t\t\textra",
    "upload\taˈplowd͡ʒi\tmaintainer decision\t\tprinted",
])
def test_the_reader_rejects_a_row_with_a_bad_source_or_field_count(tmp_path, row):
    with pytest.raises(SystemExit, match="no valid source|fields"):
        bl.read_loanwords(write_input(tmp_path, row))

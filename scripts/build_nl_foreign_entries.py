"""Write the nl-NL exception lexicon: foreign words whose letters Dutch spelling does not read.

Dutch spelling gives no reading for ⟨ø⟩ and ⟨î⟩, so the nl-NL rules warn and
drop them (Technische Handleiding, Taalunie 2016, §12.4 and §12.5). Each entry
here is one word with the reading of an opened Wiktionary page. The script
writes the rows and the sidecars, so a reviewer can rebuild them:

    python scripts/build_nl_foreign_entries.py [DATA_DIR]
"""
import json
import sys
from pathlib import Path

CODE = "nl-NL"
SOURCE = "wiktionary"
O2I_VERSION = "10.3.3a2"
BUILD_COMMAND = "python scripts/build_nl_foreign_entries.py"
SOURCE_URL = "https://www.wiktionary.org/"
JORGEN_URL = "https://en.wiktionary.org/wiki/J%C3%B8rgen"
CREME_FRAICHE_URL = "https://nl.wiktionary.org/wiki/cr%C3%A8me_fra%C3%AEche"

# word: (IPA, reason class, citation, reading scope)
ENTRIES = {
    "fraîche": (
        "frɛʃ", "loanword",
        f"{CREME_FRAICHE_URL}, Dutch section: IPA /krɛːmˈfrɛʃ/, crè·me fraî·che. "
        "The Technische Handleiding (Taalunie 2016, §12.4) lists crème fraîche "
        "as a French loan that keeps its French spelling.",
        "the second, stressed word of the Dutch noun crème fraîche, the only "
        "Dutch use of fraîche in the cited sources",
    ),
    "jørgen": (
        "jœrən", "proper_noun",
        f"{JORGEN_URL}, Danish section: IPA /ˈjœr.ən/.",
        "the Danish given name, read as in Danish; the Technische Handleiding "
        "(Taalunie 2016, §12.5) gives no rule for foreign names, and no opened "
        "source gives a Dutch adaptation",
    ),
}

REASON_BASIS = {
    "loanword": "The Dutch Wiktionary entry marks the word as from French "
                "(\"van Frans crème fraîche\").",
    "proper_noun": "The English Wiktionary entry is a Danish male given name.",
}


def _meta(kind: str, entries: dict) -> dict:
    reasons = {w: ENTRIES[w][1] for w in entries}
    meta = {
        "kind": kind,
        "code": CODE,
        "source": SOURCE,
        "source_url": SOURCE_URL,
        "tier": "crowd-scraped",
        "licence": "CC-BY-SA-4.0",
        "build_command": BUILD_COMMAND,
        "o2i_version": O2I_VERSION,
        "stress": "rules",
        "reasons": reasons,
        "reason_basis": {r: REASON_BASIS[r] for r in sorted(set(reasons.values()))},
    }
    if kind == "exception":
        meta["citations"] = {w: ENTRIES[w][2] for w in entries}
        meta["reading_scope"] = {w: ENTRIES[w][3] for w in entries}
    else:
        meta["gaps"] = {}
    return meta


def _write(directory: Path, kind: str, entries: dict) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    rows = "".join(f"{w}\t{ipa}\n" for w, ipa in entries.items())
    (directory / f"{SOURCE}.tsv").write_text(rows, encoding="utf-8")
    meta = json.dumps(_meta(kind, entries), ensure_ascii=False, indent=1) + "\n"
    (directory / f"{SOURCE}.meta.json").write_text(meta, encoding="utf-8")


def build(data_dir: Path) -> None:
    """Write the exception and the empty patch files of nl-NL under *data_dir*."""
    data_dir = Path(data_dir)
    _write(data_dir / CODE, "exception", {w: e[0] for w, e in sorted(ENTRIES.items())})
    _write(data_dir / "patches" / CODE, "patch", {})


if __name__ == "__main__":
    default = Path(__file__).resolve().parent.parent / "o2i_lexicons" / "data"
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else default)

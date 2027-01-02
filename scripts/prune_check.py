"""Find the entries that the installed orthography2ipa rules now get right.

    python scripts/prune_check.py            # exit 1 when an entry is stale
    python scripts/prune_check.py --write    # remove stale patches in place

Each entry is transcribed by an engine with an empty lexicon, so the check sees
the rules alone, once without and once with the packaged fragments. An entry is
stale only when both readings are right. A word with a hyphen is also read as a
text, because the engine cuts a text at the hyphen: the rules read *vis-à-vis*
as one word [vizavi], and as a text [vi a vi]. Each is compared with the entry's IPA under the board's broad,
stress-free normalisation. In a file whose sidecar gives ``"stress": "source"``,
the entry's stress is part of its reading, so the rules must also stress the
same vowel; an entry of such a file with no stress mark is compared by its
sounds. ``NOTATION`` folds the spellings of one sound. In a ``rules`` file the entry has no stress mark and the rules place
the stress anyway. An entry that now matches is stale: the rules reach it, so
the lexicon must not hold it.

The two kinds of entry are stale for different reasons. A stale patch is the
expected result: the rule of its gap landed. ``--write`` removes it and its
records, and records the installed version as the one where the remaining
patches last failed. It then reads each file it wrote back from disk and
checks it against the schema; a file that fails stops the run with exit 1
before the report is written. A stale exception means that its class is
wrong, because the spelling does give its reading. The check lists it and
exits 1, also with ``--write``, and never removes it: a person decides where
the word goes.

A pt-PT input row whose source ends in "rule pending in orthography2ipa" is an
exception that waits for a rule. When the rules read it right, it is stale like
a patch: ``--write`` removes it from the file, the sidecar and
``sources/pt-PT/infopedia_rows.tsv``. A row of another class stays an exception.
Every row of ``sources/pt-BR/verb_forms.tsv`` waits for a rule in the same way.

An entry whose word the spec's ``word_exceptions`` hold replaces the cited row
of the spec, and no file may hold one. The check lists such an entry as it lists
a stale one: ``--write`` removes such a patch, and such an exception
fails the check.

The script checks the files of this checkout, never an installed copy.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT_ROWS = ROOT / "sources" / "pt-PT" / "infopedia_rows.tsv"
VERB_FORM_ROWS = ROOT / "sources" / "pt-BR" / "verb_forms.tsv"

#: code -> spellings of one sound that the comparison folds, applied in order.
#: The en-US spec writes the r-coloured schwa [ɚ]; its rules also write [əɹ] for it.
#: [ɝ] is another sound: CMUdict has ER1 or ER2 for it, and ER0 for [ɚ].
NOTATION = {"en-US": (("əɹ", "ɚ"),)}
# The checkout goes on the path before any import of o2i_lexicons, which
# lexicon_build makes, so an installed copy cannot take its place.
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]

from orthography2ipa import G2P, Pipeline, get as get_spec  # noqa: E402
from orthography2ipa.lexicon import packaged_fragments, packaged_lexicon, parse_lexicon_text  # noqa: E402
from orthography2ipa.version import VERSION_STR  # noqa: E402

import lexicon_build as lb  # noqa: E402
import o2i_harness  # noqa: E402
import pt_br_verb_forms as pvf  # noqa: E402
import o2i_lexicons  # noqa: E402
from o2i_lexicons.schema import validate_meta, validate_tsv  # noqa: E402


def normaliser(code: str, bench):
    """The function that puts a reading of *code* in the form that the comparison uses."""
    extra = bench._prosody_marks(code)

    def norm(ipa: str, strip_stress: bool = True) -> str:
        ipa = bench.normalize(ipa, strip_stress=strip_stress, broad=True, extra_strip=extra)
        for spelling, sound in NOTATION.get(code, ()):
            ipa = ipa.replace(spelling, sound)
        return ipa

    return norm


def rules_engines(code: str) -> list[G2P]:
    """The engines of *code* with no lexicon: without fragments, and with those of the package."""
    pipelines = [Pipeline(lexicon={})]
    try:
        pipelines.append(Pipeline(lexicon={}, fragments=packaged_fragments(code)))
    except LookupError:
        pass
    return [G2P(code, expose_ambiguous_endings=False, pipeline=pipeline) for pipeline in pipelines]


def stale_entries(code: str, entries: dict[str, str], bench, stress: str) -> list[str]:
    """The words of *entries* that the rules alone now transcribe right, with the fragments and without them.

    *stress* is the ``stress`` field of the file's sidecar.
    """
    engines = rules_engines(code)
    norm = normaliser(code, bench)

    def right(engine: G2P, word: str, ipa: str) -> bool:
        try:
            rules = engine.transcribe_word(word)
        except Exception:
            return False
        hyp = norm(rules)
        if not hyp or hyp != norm(ipa):
            return False
        # In a text the rules read the parts of a word with a hyphen apart, and a link or a space joins them.
        if "-" in word and norm(engine.transcribe(word).replace(" ", "").replace("‿", "")) != norm(ipa):
            return False
        # An entry with no stress mark leaves the stress to the rules.
        return stress == "rules" or "ˈ" not in ipa or lb.same_stress(norm(rules, False), norm(ipa, False))

    return sorted(word for word, ipa in entries.items() if all(right(engine, word, ipa) for engine in engines))


def inherited_words(code: str) -> set[str]:
    """The words that *code* takes from the lexicon of its ``lexicon_base``.

    An own row of such a word stays although the rules read the word right, because
    without it the engine takes the reading of the base.
    """
    base = get_spec(code).lexicon_base
    try:
        return set(packaged_lexicon(base, patches=True)) if base else set()
    except LookupError:
        return set()


def written_problems(tsv: Path, meta_file: Path, code: str, kind: str) -> list[str]:
    """The schema problems of a lexicon file and its sidecar as they are on disk."""
    text = tsv.read_text(encoding="utf-8")
    problems = [f"{tsv.name} line {n}: {p}" for n, p in validate_tsv(text, code)]
    meta = json.loads(meta_file.read_text(encoding="utf-8"))
    return problems + validate_meta(meta, code, parse_lexicon_text(text), kind)


def shadowed_entries(code: str, entries: dict[str, str]) -> list[str]:
    """The words of *entries* that the spec's ``word_exceptions`` hold."""
    exceptions = get_spec(code).word_exceptions or {}
    return sorted(w for w in entries if w in exceptions)


def waiting_rows(meta: dict) -> set[str]:
    """The words of the sidecar's input rows that wait for a rule of orthography2ipa."""
    return {w for w, source in meta.get("infopedia_rows", {}).get("rows", {}).items()
            if source.endswith(lb.PT_PT_PENDING)} | set(meta.get("verb_form_rows", {}).get("rows", {}))


def drop_input_rows(path: Path, words: set[str]) -> None:
    """Remove the rows of *words* from the input *path*, so that a merge does not add them again."""
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    path.write_text("".join(line for line in lines if line.split("\t")[0] not in words),
                    encoding="utf-8")


def forget(meta: dict, words: list[str]) -> None:
    """Remove from the sidecar *meta* each record of *words*."""
    for word in words:
        for key in ("reasons", "citations", "gaps", "lexical_classes", "confirmation"):
            meta.get(key, {}).pop(word, None)
    used = set(meta["reasons"].values())
    meta["reason_basis"] = {r: b for r, b in meta["reason_basis"].items() if r in used}
    rows = meta.get("wikipron_rows")
    if rows:
        rows["words"] = [w for w in rows["words"] if w not in words]
    rows = meta.get("loanword_rows")
    if rows:
        gone = [w for w in words if w in rows["rows"]]
        for word in gone:
            del rows["rows"][word]
        rows["count"] = len(rows["rows"])
        rows["pruned"] = sorted({*rows.get("pruned", ()), *gone})
    rows = meta.get("infopedia_rows")
    if rows:
        for word in [w for w in words if w in rows["rows"]]:
            del rows["rows"][word]
        rows["count"] = len(rows["rows"])
        rows["classes"] = dict(Counter(lb.pt_pt_row_class(s) for s in rows["rows"].values()))
    rows = meta.get("verb_form_rows")
    if rows:
        for word in [w for w in words if w in rows["rows"]]:
            del rows["rows"][word]
        rows["count"] = len(rows["rows"])
        rows["classes"] = dict(Counter(pvf.CONJUGATIONS[v[-2:]] for v in rows["rows"].values()))
    if "wiktionary_readings" in meta:
        meta["wiktionary_readings"] = [w for w in meta["wiktionary_readings"] if w not in words]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, default=ROOT / ".cache")
    ap.add_argument("--write", action="store_true", help="remove stale entries in place")
    ap.add_argument("--report", type=Path, help="write the stale words here as JSON")
    args = ap.parse_args(argv)
    package = Path(o2i_lexicons.__file__).resolve().parent
    if package != ROOT / "o2i_lexicons":
        raise SystemExit(f"o2i_lexicons was imported from {package}, not from this checkout")

    bench = o2i_harness.load_benchmark(args.cache)
    report = {"o2i_version": VERSION_STR, "codes": {}}
    files = {"exception": (o2i_lexicons.tsv_path, o2i_lexicons.meta_path),
             "patch": (o2i_lexicons.patch_tsv_path, o2i_lexicons.patch_meta_path)}
    droppable = blocking = 0
    for kind, (tsv_of, meta_of) in files.items():
        for code in o2i_lexicons.available_codes(kind):
            tsv = tsv_of(code)
            entries = parse_lexicon_text(tsv.read_text(encoding="utf-8"))
            meta = json.loads(meta_of(code).read_text(encoding="utf-8"))
            inherited = inherited_words(code)
            stale = [w for w in stale_entries(code, entries, bench, meta["stress"]) if w not in inherited]
            shadowed = shadowed_entries(code, entries)
            report["codes"].setdefault(code, {})[kind] = {"entries": len(entries),
                                                          "stale": stale, "shadowed": shadowed}
            print(f"{code} {kind} file: {len(entries)} entries, {len(stale)} now right under "
                  f"orthography2ipa {VERSION_STR}, {len(shadowed)} shadowed by the spec's "
                  f"word_exceptions")
            for word in stale + shadowed:
                print(f"  {word}\t{entries[word]}")
            waiting = waiting_rows(meta)
            removed = sorted(w for w in {*stale, *shadowed} if kind == "patch" or w in waiting)
            droppable += len(removed)
            blocking += len(stale) + len(shadowed) - len(removed)
            if args.write and removed:
                for word in removed:
                    del entries[word]
                forget(meta, removed)
                # An input holds the rows of one lect: the same word of the other lect stays.
                for key, path in (("infopedia_rows", INPUT_ROWS), ("verb_form_rows", VERB_FORM_ROWS)):
                    if key in meta and waiting:
                        drop_input_rows(path, set(removed) & waiting)
                meta["o2i_version"] = VERSION_STR
                written = lb.write_lexicon(tsv.parent, tsv.stem, entries, meta)
                problems = written_problems(*written, code, kind)
                if problems:
                    raise SystemExit(f"the pruned {code} {kind} file fails the schema:\n  "
                                     + "\n  ".join(problems))
    if args.report:
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n",
                               encoding="utf-8")
    if blocking:
        print(f"{blocking} exceptions are right under the rules or shadowed by the "
              f"spec, so their class is wrong; move each one by hand")
    return 1 if blocking or (droppable and not args.write) else 0


if __name__ == "__main__":
    sys.exit(main())

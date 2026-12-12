"""The shared country list: a reading reaches the packaged lexicon of its lect and of no other."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import build_lexicon as bl  # noqa: E402

DATA = ROOT / "o2i_lexicons" / "data"
HEADER = "word\tpt-PT\tpt-BR\tsource\treference\n"
REF = "maintainer, test fixture"


@pytest.fixture
def out_root(tmp_path):
    root = tmp_path / "data"
    for code, dataset in bl.COUNTRY_DATASET.items():
        for sub in (Path(code), Path("patches") / code):
            (root / sub).mkdir(parents=True)
            for suffix in ("tsv", "meta.json"):
                shutil.copy(DATA / sub / f"{dataset}.{suffix}", root / sub)
    return root


def packaged(root, code):
    lines = (root / code / f"{bl.COUNTRY_DATASET[code]}.tsv").read_text(encoding="utf-8").splitlines()
    return dict(line.split("\t") for line in lines)


def run(root, tmp_path, rows):
    path = tmp_path / "country_names.tsv"
    path.write_text(HEADER + rows, encoding="utf-8")
    bl.rewrite_country_names(root, path)


def test_reading_reaches_its_lect_only(out_root, tmp_path):
    assert "zzlandia" not in packaged(out_root, "pt-PT") and "zzlandia" not in packaged(out_root, "pt-BR")
    run(out_root, tmp_path, f"zzlandia\tzɐˈlɐ̃dʒɐ\t\tmaintainer decision\t{REF}\n")
    assert packaged(out_root, "pt-PT")["zzlandia"] == "zɐˈlɐ̃dʒɐ"
    assert "zzlandia" not in packaged(out_root, "pt-BR")
    meta = json.loads((out_root / "pt-PT" / "infopedia.meta.json").read_text(encoding="utf-8"))
    assert meta["citations"]["zzlandia"] == f"maintainer decision ({REF})"
    assert "country_rows" not in json.loads((out_root / "pt-BR" / "nilc.meta.json").read_text(encoding="utf-8"))


def test_both_readings_reach_both_lects(out_root, tmp_path):
    run(out_root, tmp_path, f"zzlandia\tzɐˈlɐ̃dʒɐ\tzaˈlɐ̃dʒa\tmaintainer decision\t{REF}\n")
    assert packaged(out_root, "pt-PT")["zzlandia"] == "zɐˈlɐ̃dʒɐ"
    assert packaged(out_root, "pt-BR")["zzlandia"] == "zaˈlɐ̃dʒa"


def test_second_run_removes_a_row_that_left_the_list(out_root, tmp_path):
    run(out_root, tmp_path, f"zzlandia\tzɐˈlɐ̃dʒɐ\t\tmaintainer decision\t{REF}\n")
    run(out_root, tmp_path, "")
    assert "zzlandia" not in packaged(out_root, "pt-PT")


def test_unknown_source_is_refused(out_root, tmp_path):
    with pytest.raises(SystemExit, match="needs five fields"):
        run(out_root, tmp_path, f"zzlandia\tzɐˈlɐ̃dʒɐ\t\tlanguage model\t{REF}\n")


def test_row_without_reference_is_refused(out_root, tmp_path):
    with pytest.raises(SystemExit, match="needs five fields"):
        run(out_root, tmp_path, "zzlandia\tzɐˈlɐ̃dʒɐ\t\tmaintainer decision\t\n")


def test_committed_list_changes_no_packaged_file(out_root):
    path = ROOT / "sources" / "shared" / "country_names.tsv"
    before = {c: packaged(out_root, c) for c in bl.COUNTRY_DATASET}
    bl.rewrite_country_names(out_root, path)
    assert {c: packaged(out_root, c) for c in bl.COUNTRY_DATASET} == before
    for code in bl.COUNTRY_DATASET:
        assert packaged(out_root, code) == packaged(ROOT / "o2i_lexicons" / "data", code)

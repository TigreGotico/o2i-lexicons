"""The harness checkout holds every file that benchmark.py opens while it imports."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import o2i_harness  # noqa: E402


def test_empty_cache_checks_out_the_import_time_data_files(tmp_path, monkeypatch):
    calls = []

    def fake_run(cmd, check):
        calls.append(cmd)
        if cmd[1] == "clone":
            root = Path(cmd[-1])
            (root / "scripts").mkdir(parents=True)
            (root / "scripts" / "benchmark.py").write_text("")

    monkeypatch.setattr(subprocess, "run", fake_run)
    scripts = o2i_harness.harness_dir(tmp_path, "9.9.9")
    sparse = next(c for c in calls if "sparse-checkout" in c)
    assert scripts == tmp_path / "o2i-harness" / "9.9.9" / "scripts"
    assert sparse[sparse.index("--no-cone") + 1:] == [
        "/scripts/", "/orthography2ipa/data/gold/", "/benchmarks/gold_pins.json",
        "/benchmarks/gold_sources.json", "/tests/data/ep_dialect_sentences.csv"]

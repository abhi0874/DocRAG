import gzip
import hashlib
import json

import pytest

from scripts.benchmark_archive import archive
from scripts.common import ROOT


@pytest.mark.parametrize(
    "name,kind",
    [
        ("loadtest/step10-c.json", "load"),
        ("eval/results/baseline-local-ollama.json", "evaluation"),
    ],
)
def test_preserved_receipt_round_trip(tmp_path, name, kind):
    source = ROOT / name
    raw = source.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    archive(source, tmp_path)
    archive(source, tmp_path)
    blob = tmp_path / (digest + ".json.gz")
    assert gzip.decompress(blob.read_bytes()) == raw
    receipt = json.loads((tmp_path / (digest + ".summary.json")).read_text())
    assert receipt["kind"] == kind
    assert receipt["sha256"] == digest
    assert receipt["raw_bytes"] == len(raw)
    report = json.loads(raw)
    if kind == "evaluation":
        assert receipt["metrics"] == report["metrics"]
        assert receipt["question_count"] == len(report["questions"])
    else:
        assert [s["summary"] for s in receipt["stages"]] == [
            s["summary"] for s in report["stages"]
        ]
    blob.write_bytes(gzip.compress(b"modified"))
    with pytest.raises(ValueError, match="integrity"):
        archive(source, tmp_path)

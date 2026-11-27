"""Archive benchmark receipts outside Git with compact summaries."""

import argparse
import gzip
import hashlib
import json
import os
import tempfile
from pathlib import Path

STORE = Path(__file__).resolve().parents[1] / ".local" / "benchmark-archive"


def publish(directory, name, data):
    """Publish a complete file exactly once, including across concurrent retries."""
    path = directory / name
    with tempfile.NamedTemporaryFile(dir=directory) as temp:
        temp.write(data)
        temp.flush()
        try:
            os.link(temp.name, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise ValueError("Existing archive entry differs")


def archive(source, directory=STORE):
    raw = source.read_bytes()
    report = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    receipt = {
        "schema": 1,
        "sha256": digest,
        "raw_bytes": len(raw),
        "git_revision": report["git_revision"],
        "status": report["status"],
    }
    if "stages" in report:
        receipt["kind"] = "load"
        receipt["golden_sha256"] = report["golden_sha256"]
        receipt["stages"] = [
            {
                key: stage[key]
                for key in (
                    "users",
                    "mode",
                    "aborted",
                    "summary",
                    "validation",
                    "ramp_seconds",
                    "minimum_window_seconds",
                    "model_concurrency_cap",
                )
            }
            for stage in report["stages"]
        ]
    else:
        receipt["kind"] = "evaluation"
        receipt["question_count"] = len(report["questions"])
        for key in (
            "dataset_sha256",
            "corpus_hash",
            "config_sha256",
            "metrics",
            "cache_statistics",
            "working_tree_dirty_at_start",
        ):
            receipt[key] = report[key]
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    blob = directory / (digest + ".json.gz")
    if not blob.exists():
        publish(directory, blob.name, gzip.compress(raw, compresslevel=6, mtime=0))
    if hashlib.sha256(gzip.decompress(blob.read_bytes())).hexdigest() != digest:
        raise ValueError("Archive integrity failure")
    publish(
        directory,
        digest + ".summary.json",
        (json.dumps(receipt, indent=2) + "\n").encode(),
    )
    print(f"Archived {receipt['kind']} receipt {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    archive(parser.parse_args().source)

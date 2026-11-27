# Benchmark evidence storage

The 150 files already tracked under `eval/results/` and `loadtest/` at
`47343d8` remain authoritative. Tests, gates and historical reports reference
specific paths and bytes. A rejected run or a repeat with the same score still
has its own provenance. Do not replace these files to make the checkout smaller.

## New runs

Use the pinned toolchain and owned local services in [the command contract](COMMAND_CONTRACT.md).
For the local evaluation, use the existing golden set and reviewed corpus:

```sh
AI_PROVIDER=ollama make eval
AI_PROVIDER=ollama make eval-gate
make load RUN_ID=unique-new-run-id
```

Run each command independently and retain its exit status. The evaluation gate
compares the raw result with the pinned baseline. The load harness preserves
its stage-by-stage raw output and final status. A process killed before
finalization may leave only a partial raw file. Preserve it as incomplete.
A receipt with a passing benchmark status alone does not establish a gate pass.

The Make evaluation target and load harness archive final reports under
`.local/benchmark-archive/`. Each pair contains a gzip-compressed copy of the
exact input bytes and a compact summary named for the **uncompressed SHA-256**.
Load summaries retain per-workload metrics, validation, concurrency, timing
and abort flags. Evaluation summaries retain scores, cache statistics, sample
count, source revision, dirty-tree indicator and corpus/config/dataset hashes.
The full configuration, per-question provenance and samples remain in the raw
file. Regeneration can vary with model, cache and hardware. Byte integrity and
repeated model scores are distinct checks.

For a compatible report produced outside these entry points, run
`python3 -m scripts.benchmark_archive PATH_TO_RAW_JSON`. A retry verifies the
existing compressed copy. For specialist or partial reports with another schema,
keep their original format and use `shasum -a 256`; do not describe them as a
completed standard benchmark.

## Reproduce the grounding benchmark

For a new local run on the prepared 162-passage benchmark database, use an unused output path and the original experiment settings:

```sh
AI_PROVIDER=ollama .venv/bin/python -m eval.run_eval \
  --golden eval/golden_set.jsonl --out .local/portfolio-eval/run-01.json \
  --chunking-experiment heading-1400-280 --retrieval-experiment control \
  --reranking-experiment control --prompting-experiment step5-v1
```

Retain the raw result, source revision and fresh/cache counts. Validate its provenance before comparing it with a historical run. The [grounding repair record](gemini-repair/GROUNDING_REPAIR.md) identifies the measured revision, raw output and verified result. The [cross-version verifier](gemini-repair/CROSS_VERSION_COMPARISON.md) checks the committed artifacts and the numerical gates. Keep a new run separate from those historical files.

## Promotion and retention

New raw files under the two historical result paths are ignored. For a release
decision, commit only a reviewed compact receipt in `docs/benchmark-receipts/`.
Record the command, exit status, exact flags and environment overrides (names and
non-secret values), baseline revision, model digests, cache mode, tool versions,
hardware and gate output alongside it. If the source was dirty, preserve the
reviewed patch or rerun from a clean commit before claiming reproducibility.

Keep scratch runs locally for 30 days. Keep release baselines, failed gates
used for a decision, and published comparisons for the supported release life
and at least 90 days after replacement. There is no automatic purge. Before
discarding local evidence needed for a decision, copy **only the reviewed
archive pair** to existing operator-controlled backup storage outside the
checkout, record its locator and retention date, and verify the restored copy:

```sh
set -o pipefail
gzip -t "$archive"
gzip -dc "$archive" | shasum -a 256
```

Compare the digest with the committed receipt and check the raw byte count.
A checksum cannot recover a missing archive. If suitable backup capacity is
unavailable, retain the local copy. Never upload an entire run directory:
setup state and logs can include credentials, user content or private paths.
Review both summary and raw content before any external transfer. Public
synthetic fixtures only. No external upload, billing or scheduled deletion
is part of the benchmark commands.

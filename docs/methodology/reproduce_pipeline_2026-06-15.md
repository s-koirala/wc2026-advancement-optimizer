# Reproduce the Pipeline

How an independent party regenerates every result from the committed state. All
stochastic steps are seeded from `SEED_ROOT = 20260615`; the reach tensor is a
**deterministic** function of (committed code + committed data + seed), so a clean
clone reproduces it byte-for-byte. Large/derived artifacts (the reach tensor under
`artifacts/`, the marginals under `outputs/`) are gitignored but **regenerable**;
their SHA-256 is recorded in the tracked analysis JSON + ReproLogs so regeneration
is verifiable.

## Environment

```bash
uv sync --frozen          # recreate the env from the committed uv.lock
uv run pytest -q          # 33 tests should pass
```

## Pipeline order

| Step | Command (prefix `PYTHONPATH=src`) | Produces (→ tracked?) |
|---|---|---|
| Data: Annex C | `python scripts/build_third_place_table.py` | `data/processed/third_place_table_2026.json` (gitignored; SHA in `data/_manifest.json` ✓) |
| Manifest | `python ~/.claude/scripts/build_data_manifest.py --root .` | `data/_manifest.json` ✓ |
| **P4** simulate | `python scripts/run_simulation.py --n-sims 100000` | reach tensor (gitignored; SHA recorded), `outputs/marginals_<id>.json`, ReproLog |
| **P5–P7** analyse | `python scripts/run_analysis.py` | `reports/analysis_<id>.json` ✓ (records tensor SHA, model_hash, design SHA + embeds marginals), ReproLog |
| **P3** market | `python scripts/p3_market_check.py` | `reports/p3_market_check_<id>.json` ✓ |
| **P8** deliver | `python scripts/make_deliverables.py` | `reports/figures/*.png` ✓, `reports/wc2026_combinations_<id>.xlsx` ✓, CSVs ✓ |

`<id>` is the tensor run-id; `run_analysis` / `make_deliverables` pick the latest by
default. The external data files (`data/external/*.json`: groups, ratings, venues,
odds) are collected from Wikipedia/ESPN (snapshot 2026-06-15) and pinned by SHA in
`data/_manifest.json`; re-collection is documented in
[research_data-provenance_2026-06-15.md](../research_notes/research_data-provenance_2026-06-15.md).

## Verifying integrity

- `run_simulation` aborts unless `design_H001_2026-06-15.md` hashes to the pinned
  `FROZEN_DESIGN_SHA` (pre-registration gate).
- The tensor SHA-256 recorded in `reports/analysis_<id>.json` (`tensor_sha256`) and
  in the ReproLog (`dataset_checksums["artifacts/runs/reach_tensor"]`) must match the
  regenerated tensor. If it does not, the inputs or code diverged.
- `python ~/.claude/scripts/build_data_manifest.py --root . --check` must exit 0
  (no data drift).

## Status

All outputs are **PROVISIONAL** (reduced model — see
[model_card_2026-06-15.md](model_card_2026-06-15.md)). The pipeline is for-record
*infrastructure*; the *numbers* are not for-record until the full estimator and
historical-corpus calibration land.

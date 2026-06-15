# Audit Trail — P5–P8 (optimization, uncertainty, validation, delivery)

**Deliverable:** the P5–P8 code (combination optimizer, uncertainty, validation,
delivery artifacts).
**Date:** 2026-06-15 · **Loop:** audit-remediate-loop (cap 3 rounds)
**Auditors (Round 1, parallel):** `quant-auditor`, `code-reviewer`,
`reproducibility-verifier`.

## Round 1 — findings + disposition

| ID | Sev | Auditor | Issue | Disposition |
|----|-----|---------|-------|-------------|
| RC1 | **critical** | repro | Analysis bound the reach tensor by **filename, not content SHA** (regression vs P4) — tensor identity unverifiable | **Fixed**: `repro.file_sha256(tensor)` recorded in ReproLog `dataset_checksums` and in the analysis JSON (`tensor_sha256`) |
| RC2 | **critical** | repro | Committed state could not regenerate: reach tensor (`artifacts/`) + marginals (`outputs/`) gitignored | **Fixed**: marginals embedded in the tracked analysis JSON (deliverables decoupled from `outputs/`); tensor SHA recorded; deterministic regeneration documented in [reproduce_pipeline](../methodology/reproduce_pipeline_2026-06-15.md) |
| RC3 | major | repro | ReproLog `model_hash` / `config_resolved_sha256` = None | **Fixed**: reused from the P4 summary and written into the analysis ReproLog + JSON |
| Q1 | major | quant | Parameter ensemble re-optimized only over the fixed point-estimate top-50 → **understated** fragility (selection-of-family bias) | **Fixed**: each draw recomputes the **true global argmax** via `optimize(reach_d, top_k=1)`; fragility now measured over the full space |
| Q2 | major | quant | n=30 draws, no CI on the fragility fraction | **Fixed**: N=50 + **Wilson 95% CI** on the stays-best fraction; base-p mean reported with SE |
| Q3 | major | quant | σ=40 a single unjustified hand-set value; "parameter-honest" overstated | **Fixed**: swept σ∈{20,40,60}; renamed **`elo_perturbation_sensitivity`** (a sensitivity sweep, not a strength posterior); σ as a stated assumption |
| Q4 | major | quant | `member_threshold=0.05` argmax-frequency cutoff ≠ pre-registered decision rule | **Fixed**: replaced by a **CI-overlap** membership rule grounded in the MC SE (no arbitrary threshold); `p_argmax` retained as information |
| C1 | major | code | Manual `Tournament` reconstruction (fragile on field changes) | **Fixed**: `dataclasses.replace(T, elo=…)` |
| C2 | major | code | Duplicated `latest()` / `american_to_prob()` across scripts (drift) | **Fixed**: hoisted to `src/wc2026/io_util.py`; imported everywhere |
| C3 | major | code | `run_analysis.main()` ~123 lines, mixed responsibilities | **Fixed**: extracted `_optimize_step` / `_distinguishability_step` / `_ensemble_for_sigma` / `_sensitivity_step` / `_validate_step` |
| C4 | major | code | `make_deliverables` no empty-join guard (blank figure) | **Fixed**: warns + skips Figure 3 + MarketCheck sheet; fail-fast openpyxl import |
| C5 | major | code | Test gaps (exclusion, empty, bad-shape, distinguishability contract) | **Fixed**: 4 new tests; suite now 32 |
| minors | minor | all | empty-top guard; naming; centralized display constants; Šidák/Bonferroni conservative bound; mutual-exclusivity framed descriptive (skip prod=0); docstrings; MVN degenerate-cov note | **Fixed / addressed** |

## Accepted residuals (note only)

- **Tensor remains gitignored** — regenerable (deterministic from code+data+seed) and
  SHA-recorded; documented regeneration order. (Not committing a binary blob.)
- **`latest()` default selection** by newest file; explicit `--run-id` not added —
  acceptable since the resolved tensor SHA is logged.
- **Env drift** (`pip freeze` vs lock) — mitigated by `uv sync --frozen` (documented).
- **ET / penalty sensitivity** still deferred (needs model-parameter hooks) — the
  σ-sweep covers strength/total only.

## Verification

- `ruff` clean; **32 tests pass** (incl. new exclusion / empty / bad-shape /
  distinguishability-contract tests).
- The rigorous analysis (σ-sweep × 50 draws × per-draw global re-optimization) was
  re-run; the updated fragility (with Wilson CIs) and the CI-overlap
  indistinguishability set are recorded in `reports/analysis_<id>.json` and reflected
  in the [report card](../reports/report_card_2026-06-15.md).

No open critical or major findings remain on the P5–P8 code. Loop exits at Round 1
(no criticals after remediation; closure verified by lint/test/re-run).

## Residual risk

The **dominant uncertainty remains model fidelity** (provisional reduced model), now
*more honestly bounded*: the σ-sweep shows the specific argmax is fragile to strength
perturbations, so the deliverable reports the structure of the recommendation, not a
confident point. Absolute magnitudes are not for-record until the full bivariate-DC
estimator and historical-corpus calibration land.

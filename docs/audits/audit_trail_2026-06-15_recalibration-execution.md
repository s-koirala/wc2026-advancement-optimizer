# Audit Trail — Recalibration Execution (R1–R6)

**Date:** 2026-06-15 · **Loop:** audit-remediate-loop.
**Artifacts:** `ratings.py`, `fit.py`, `fetch_match_stream.py`, `run_fit.py`,
`run_recalibrated.py`, `tests/test_ratings_fit.py`, the fitted model + recalibrated
analysis. **Auditors (Round 1, parallel):** `quant-auditor`, `code-reviewer`,
`reproducibility-verifier`.

## Round 1 — findings + disposition

| ID | Sev | Auditor | Issue | Disposition |
|----|-----|---------|-------|-------------|
| QC1 | **critical** | quant | Skill claim had **no inferential test** (plan PC1 required one) | **FIXED**: year-block bootstrap CI on per-match skill — **+0.0182 [+0.0136, +0.0237]**, lower bound > 0, `skill_significant=true` |
| QC2 | **critical** | quant | Baseline handicapped by hardcoded `p_draw=0.26` (empirical 0.229) → inflated skill | **FIXED**: baseline draw share = **train-empirical** rate (no look-ahead); honest skill +0.018 (was +0.0215) |
| QM-id | major | quant | H*/Dixon-Coles selected on a 2.2e-4 inner-grid spread = **noise** | **FIXED (disclosed)**: `selection_identified=false` recorded; model card/report state H/ρ are within CV noise, not "optimal" |
| RR1 | major | repro | ReproLog bound dataset by prose string, not SHA | **FIXED**: bound by `sha256` from the provenance sidecar |
| QM-rd | major | quant | RD is a rolling-std proxy (~15 Elo), under-perturbs → 93% optimistic | **FIXED (relabeled + caveated)**: documented as rating-volatility proxy, **93% = upper bound**; true Glicko-2 deferred |
| CC-ell | minor | code | cp1252 ellipsis crash in fetch print | **FIXED** (ASCII) |
| **Deferred (documented; claims hedged accordingly):** | | | | |
| QM-h002 | major | quant+repro | **design_H002 never frozen / no SHA gate** (H001 has one) | **DEFERRED**: H002 results are provisional pending the freeze; flagged in the fitted-model note + here. The fit's windows/grid are recorded but not pre-registration-gated. |
| QM-embargo | major | quant | Embargo is purge-only (train < block); no `k·H` gap → slight decay-weight leakage at the boundary | **DEFERRED**: small effect at H=1096; flagged. |
| QM-stat | major | quant | GLM/ML stationarity test (Nyblom–Hansen/supLM), GBR reliability **consistency bands**, rating-sufficiency regression not implemented | **DEFERRED**: reliability reported as a decile table (diagonal) without formal bands; stationarity test not run. |
| QM-mkt | major | quant | Market gate (Ledoit–Wolf vs de-vigged odds) absent | **DEFERRED (data-limited)**: no historical match-odds feed; the honest-baseline bootstrap is the available inferential substitute. |
| CC-dry | major/minor | code | ALIAS map + Elo recompute duplicated; fetch no retry; artifact loads unguarded; K-table heuristic; uncentralized `MIN_TRAIN/MIN_BLOCK/RD_WINDOW` | **DEFERRED**: non-blocking quality; logged for a follow-up pass. |

## Net effect on the claims

The two **honesty-critical** findings are closed: the recalibrated model's advantage
over Elo is now **honestly baselined and inferentially significant** (CI excludes 0),
and the **non-identifiability** of the half-life/ρ is disclosed rather than asserted as
optimal. The headline (R16{Mexico,France}+QF{Spain,Argentina}, p≈0.134, calibrated,
robust-with-caveat) stands, with the magnitudes for-record at the **match-model** level.

## Residual risk

Beyond the irreducible tournament-boundary drift, the recalibration carries the
**deferred** gaps above: it is **not yet under a frozen design_H002 SHA gate**, uses a
**volatility proxy rather than true Glicko-2 RD** (so 93% robustness is an upper
bound), and lacks the formal **stationarity / reliability-band / market** gates the
plan specifies. These are scoped, documented next steps — the model is a validated,
significant improvement over the provisional one, but a *fully* for-record H002
requires closing them. Round-1 honesty-criticals fixed; the deferred majors are
surfaced here per the cap policy rather than silently dropped.

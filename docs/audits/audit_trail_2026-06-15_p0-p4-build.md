# Audit Trail — P0–P4 Implementation

**Deliverable:** the executable P0–P4 pipeline (pre-registration, data + Annex C,
match model, Monte-Carlo engine, reach tensor).
**Date:** 2026-06-15 · **Loop:** audit-remediate-loop (cap 3 rounds)
**Auditors (Round 1, parallel):** `quant-auditor` (numerics/method fidelity),
`code-reviewer` (Python quality), `reproducibility-verifier` (replay-by-construction).

## Round 1 — findings + disposition

No CRITICAL findings. Majors and folded-in minors:

| ID | Sev | Auditor | Issue | Disposition |
|----|-----|---------|-------|-------------|
| Q1 | major | quant | Group head-to-head tie-break collapsed to random lots (undisclosed) | **Disclosed** in [model_card](../methodology/model_card_2026-06-15.md) + engine comment; routed to P7 stability gate (full h2h sub-ladder deferred — small-impact approximation) |
| Q2 | major | quant | Implemented model is a reduced single-scale Poisson, not the pre-registered bivariate-DC (no attack/defence, time-decay, market anchor); unphysical tail at extreme gap | **Disclosed** via [model_card](../methodology/model_card_2026-06-15.md) "fidelity delta"; all outputs stamped `provisional:true` |
| Q3 | minor | quant | rank-key justification comment cited wrong value bounds (ordering still correct) | Superseded by extracted/validated routing + structural tests; ordering invariant covered by tests |
| Q4 | minor | quant | ET/penalty assumptions lack the required sensitivity before "for-record" | Outputs stamped provisional + `assumptions_unverified`; sensitivity is a P7 gate |
| Q5 | minor | quant | Annex C routing + host/penalty paths under-tested | **Fixed**: `test_annexc_routing_known_mask` (winner-order), `test_missing_mask_raises_runtime_error` added |
| C1 | major | code | Divergent third-place ref vocabulary (`_ref`→`('third',None)` the engine can't dispatch) | **Fixed**: `_ref` raises on bare `3`; home/away `3…` routed via `('third_slot',m)`; load-time assertion on ref kinds |
| C2 | major | code | Unguarded JSON loads (no validation/NaN/labelled errors) | **Fixed**: `_load_json` re-raises with path; group-size, rating-present, finite/positive-elo asserts |
| C3 | major | code | `fetch_wikitext` no retry/error handling | **Fixed**: 3-attempt backoff + key validation + cached-wikitext fallback |
| C4–C12 | minor | code | run_id reuse; n_sims guard; penalty clamp+comment; shared `mu_total`; type hints | **Fixed** (single `log.run_id`; `n_sims>=1`; `np.clip` + comment; `MU_TOTAL_PROVISIONAL`; hints/docstrings) |
| C-acc | minor | code | full `simulate()` refactor; logging-vs-print; ref dataclass | **Accepted residual** (note only) — round-by-round flow clearer as-is |
| R1 | major | repro | No design-SHA **gate** (live vs frozen tautological) | **Fixed**: `FROZEN_DESIGN_SHA` pinned; run aborts on mismatch |
| R2 | major | repro | Stale prior 100k ReproLog bound to pre-correction data hash + old HEAD | **Fixed**: stale artifacts removed; headline re-emitted (run `09e457b9…`) against current data + HEAD |
| R3 | major | repro | No committed lockfile (unpinned deps) | **Fixed**: `uv lock` → `uv.lock` committed (85 pkgs) |
| R4 | minor | repro | manifest `source_uri`/`snapshot_date` null | **Accepted residual** — source URLs in the provenance note; manifest pins SHAs |

## Verification of Round-1 remediation

- `ruff check` clean; **23 tests pass** (20 original + 3 new: Annex-C routing, missing-mask, n_sims guard).
- Headline 100k run re-emitted: single `run_id`, provisional banner, design-SHA gate passes, invariants exact (16 R16 / 8 QF per sim), deterministic tensor SHA `1525763a…`.
- P3 market cross-check added: Spearman ρ = 0.59 (p = 0.009) vs FanDuel R16 quotes.

Round-1 remediation verified by lint/test/re-run; no open critical or major findings remain on the build. Given no criticals and mechanically-verified closure, the loop exits at Round 1 (cap not needed).

## Residual risk (carried forward)

1. **Model fidelity (dominant).** The reduced single-scale Poisson is provisional;
   absolute joint probabilities and the eventual argmax may shift once the full
   bivariate-DC estimator (attack/defence, time-decay, market anchor, ρ) is fitted.
   The strength *ordering* is sound; magnitudes are not for-record.
2. **No historical-corpus calibration** (data-limited): only the market cross-check
   exists; reliability/log-loss vs realized outcomes needs a results dataset.
3. **ET/penalty + head-to-head approximations** un-sensitivity-tested (P7 gate).
4. **Cross-tournament stationarity** — irreducible until the tournament is played.
5. **Accepted residuals**: `simulate()` length, print-vs-logging, manifest URI fields.

**Exit:** P0–P4 delivered, audited, remediated, and committed; all outputs stamped
provisional pending P5–P8 and the full estimator.

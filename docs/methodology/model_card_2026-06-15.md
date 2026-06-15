# Model Card — WC2026 Advancement Engine (P0–P4 build)

**Date:** 2026-06-15 · **Status: PROVISIONAL.** This card documents what the P0–P4
implementation *actually* computes versus what design_H001 pre-registered, so that
no result is over-read. Surfaced by the P0–P4 audit (quant-auditor model-fidelity
finding; reproducibility provisional-output finding).

## Intended use

Provisional advancement-probability estimates and a working, verified bracket
simulator. **Not for-record / not for publication** until the gaps in
"Pre-registered but not yet implemented" below are closed (P3 historical calibration,
ET/penalty sensitivity, and the full estimator). Outputs are stamped
`"provisional": true`.

## Implemented model (P2)

- **Scoreline model:** (near-)independent Poisson goals with
  `log λ_i = b0 ± 0.5·b1·dr`, `dr = R_i − R_j + H`.
- **Strength `R`:** World Football Elo (eloratings.net mirror), snapshot 2026-06-15.
- **`b0 = log(mu_total/2)`** with `mu_total = 2.75` **provisional** (a documented
  placeholder pending the P3 historical-corpus estimate — `match_model.MU_TOTAL_PROVISIONAL`).
- **`b1` solved (not chosen):** fit so the Poisson win-probability supremacy
  `P(i win) − P(j win)` matches the Elo supremacy `2·We − 1` over the field's
  pairwise rating gaps. Elo predictive validity: Hvattum & Arntzen 2010.
- **Host advantage `H = +100` Elo** (eloratings.net constant): group stage applied
  to the three hosts in all their group matches (group venues not collected —
  documented approximation); knockout applied per the known venue country.
- **Dependence `ρ = 0`** (independent Poisson).
- **Extra time:** goals at 30/90 of the regulation per-minute intensity (stated assumption).
- **Penalties:** fair coin, `p = 0.5` (stated assumption).

## Pre-registered (design_H001 §5) but NOT yet implemented — the fidelity delta

| Pre-registered component | Status |
|---|---|
| Bivariate Poisson + Dixon–Coles τ low-score correction | not implemented (ρ=0) |
| Diagonal-inflated bivariate Poisson (negative dependence) | not implemented |
| Attack/defence strength decomposition | not implemented (symmetric single-scale) |
| Time-decay half-life ξ via walk-forward CV | not implemented |
| Market-anchor weight on de-vigged odds | not implemented |
| `mu_total` / `b1` ML-fit on a historical goal corpus | not implemented (b1 Elo-matched; mu_total provisional) |

The single-scale fit reproduces Elo win/draw/loss probabilities well in the bulk but
its **tail is unphysical**: at the extreme rating gap in the field (~836 Elo incl.
host bonus) it implies `λ_i ≈ 8.4` goals/match. The argmax selection may shift once
the full attack/defence + time-decay + market-anchored estimator is fitted.

## Calibration & validation status (P3 partial)

- **Done:** structural invariants verified (exactly 16 reach R16, 8 reach QF per sim);
  determinism (identical seed → byte-identical tensor); Annex C table validated
  (495 rows, group conservation, per-slot eligibility, known-row reproduction).
- **Partial (market cross-check, done):** model P(reach R16) vs the 18 FanDuel
  "reach R16" quotes ([p3_market_check.py](../../scripts/p3_market_check.py)):
  **Spearman ρ = 0.59 (p = 0.009)**, MAE = 0.09, mean(model − market) = −0.01
  (model sits just below the vig-inflated market, as expected). Rank agreement is
  moderate; notable gaps (model under-rates Germany; ranks Spain over France on
  Elo) flag where the reduced single-scale model diverges from market information.
- **Not done (data-limited):** reliability diagram / log-loss / Brier against a
  **historical** results corpus — no historical match dataset was ingested; this is
  the main P3 gap, requiring a results dataset to close.
- **Cross-tournament stationarity** (calibrating on past tournaments for a 48-team
  format never previously played) remains the dominant unverifiable assumption.

## Known approximations (route through the P7 assumption-stability gate)

1. Group **head-to-head** tie-break (FIFA criteria 4–6) is approximated by random
   lots; only points → GD → GS are computed exactly. Impact: limited to replicates
   with a pts+GD+GS tie; to be quantified.
2. Extra-time 30/90 rescale and fair-coin penalties — **no sensitivity analysis yet**.
3. ρ = 0 (no low-score dependence).

## Data provenance

groups / ratings / venues / odds: data agent from Wikipedia + ESPN (snapshot
2026-06-15), checksummed in [data/_manifest.json](../../data/_manifest.json). Annex C
third-place table: parsed from the Wikipedia template via the MediaWiki API and
validated ([build_third_place_table.py](../../scripts/build_third_place_table.py)).
Bracket verified vs ESPN + Wikipedia (user-confirmed ESPN as FIFA-accurate).

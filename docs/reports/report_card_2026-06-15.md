# Report Card — WC2026 Advancement-Combination Optimizer

**Date:** 2026-06-15 · **Status: PROVISIONAL** (reduced model — see
[model_card](../methodology/model_card_2026-06-15.md)). Run `09e457b9`, N = 100,000.

## Question

Pick 4 distinct teams — 2 to *reach the Round of 16*, 2 to *reach the Quarter-final*
— maximizing the **joint** probability that all four bets hit.

## Recommendation (read the caveat)

**Point optimum:** R16 = {**Mexico**, **France**}, QF = {**Spain**, **Argentina**},
joint **p̂ = 0.247**, 95% MC CI [0.244, 0.249].

Under Monte-Carlo noise this is the clear argmax (P(argmax)=1.00; the 95% CI does not
overlap any runner-up, so the indistinguishability set is a singleton). **But it is
fragile to strength uncertainty.** An Elo-perturbation sweep (50 draws per σ, each
re-simulating *and re-optimizing over the full combination space*) shows the exact
four-team set stays optimal in:

| Elo σ | stays-best (Wilson 95% CI) |
|---|---|
| 20 | **48%** [35, 61] |
| 40 (headline) | **24%** [14, 37] |
| 60 | **12%** [6, 24] |

Even at the optimistic σ=20 the argmax holds only ~half the time; at a realistic σ=40,
~¼. Per the pre-registered decision rule (design_H001 §10), a fragile argmax is
reported as a **set, not a point** — this is a *sensitivity sweep*, not a strength
posterior (no posterior over ratings is available).

**Robust signal (what survives the uncertainty):** the *composition*, not the exact
four names —
- **QF legs:** two elite teams in **opposite bracket halves** so they are not mutually
  exclusive — Spain, Argentina, France are the recurring choices.
- **R16 legs:** two **high-floor** teams — host **Mexico** (Elo 1881 but P(R16)=0.74
  on host advantage + an easy group), **France**, **England**.

The top-15 combinations and their CIs:
[topk_combos](../../reports/figures/topk_combos_09e457b939b84d97a979b2c3f560845f.png) ·
full table in [the workbook](../../reports/wc2026_combinations_09e457b939b84d97a979b2c3f560845f.xlsx).

## Per-team marginals (top 6)

| Team | Elo | P(R16) | P(QF) |
|---|---|---|---|
| Spain | 2157 | 0.86 | 0.68 |
| Argentina | 2115 | 0.75 | 0.64 |
| France | 2063 | 0.80 | 0.58 |
| England | 2024 | 0.73 | 0.43 |
| Brazil | 1991 | 0.64 | 0.40 |
| Mexico (host) | 1881 | 0.74 | 0.39 |

Figure: [marginals](../../reports/figures/marginals_09e457b939b84d97a979b2c3f560845f.png).

## Validation (P7)

- **Marginal bound** P(joint) ≤ min(leg marginals) holds for all reported combos.
- **Dependence is real and captured:** the most mutually-exclusive high-probability QF
  pair is **Uruguay/Argentina**, whose joint-QF probability is only **0.34×** the
  product of their marginals — they share a bracket half, so a product-of-marginals
  heuristic would overstate their joint by ~3×. This is exactly why the simulation,
  not a marginal product, is required.
- **Market cross-check:** model P(reach R16) vs 18 FanDuel quotes — Spearman ρ = 0.59
  (p = 0.009); model sits just below the vig-inflated market. Figure:
  [calibration](../../reports/figures/calibration_09e457b939b84d97a979b2c3f560845f.png).
- **Assumption stability:** strength/total covered by the parameter ensemble above;
  **extra-time and penalty sensitivity deferred** (needs model-parameter hooks).

## Limitations (do not over-read)

1. **Provisional reduced model** — single-scale Poisson, not the pre-registered
   bivariate-Dixon-Coles with attack/defence, time-decay, ρ, and market anchoring.
   Absolute probabilities (and possibly the argmax) will move when the full estimator
   is fitted. The *ordering* is sound.
2. **No historical-corpus calibration** (no results dataset); only the market
   cross-check exists.
3. **Approximations:** group head-to-head tie-break → lots; ET 30/90; penalties a fair
   coin; ρ = 0. Cross-tournament stationarity is irreducible until the event is played.
4. **σ = 40 Elo** in the parameter ensemble is itself a stated assumption (no posterior
   over ratings).

## Provenance

Reach tensor [reach_tensor_09e457b9…](../../artifacts/runs/) (SHA-bound), design-SHA
gated, ReproLogs in `logs/reproducibility/`, data checksums in
[data/_manifest.json](../../data/_manifest.json). Bracket + Annex C verified vs ESPN +
Wikipedia (495 rows validated). Deliverables:
[workbook](../../reports/wc2026_combinations_09e457b939b84d97a979b2c3f560845f.xlsx),
[combos CSV](../../reports/topk_combos_09e457b939b84d97a979b2c3f560845f.csv),
[marginals CSV](../../reports/marginals_09e457b939b84d97a979b2c3f560845f.csv).

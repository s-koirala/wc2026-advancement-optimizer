# Report Card — WC2026 Advancement-Combination Optimizer

**Date:** 2026-06-15. Updated for the **recalibrated H002** model (match-stream-fitted,
OOS-validated). The earlier provisional H001 numbers are kept below for the record.
See [model_card](../methodology/model_card_2026-06-15.md).

## Question

Pick 4 distinct teams — 2 to *reach the Round of 16*, 2 to *reach the Quarter-final*
— maximizing the **joint** probability that all four bets hit.

## Recommendation — RECALIBRATED (H002)

**R16 = {Mexico, France}, QF = {Spain, Argentina}**, joint **p̂ = 0.134**
(95% MC CI [0.132, 0.136]). The structure is identical to the provisional model, but:

- the model is **fitted on ~49,400 international matches** and **out-of-sample
  validated** (log-loss 0.860, diagonal reliability), and it **significantly beats an
  honest Elo baseline**: +0.0182 log-loss, year-block bootstrap CI **[+0.014, +0.024]**
  (lower bound > 0). So the magnitude is calibrated, not just an Elo transform;
- **caveat on the fit:** the half-life / Dixon-Coles choice is **within CV noise**
  (not identified) — the skill comes from fitting on real goals, not the specific H/ρ;
- under the data-driven **rating-volatility proxy** the argmax **stays best in 93%** of
  strength draws (vs 24% under the arbitrary σ=40) — robust, **but** the proxy
  under-states full strength uncertainty (it is process volatility, not a Glicko-2
  posterior RD), so 93% is an **upper bound**;
- absolute joint p is **lower** (0.134 vs the provisional 0.247) — calibrated, less
  extreme (more realistic draw/upset rates).

**The one remaining caveat** (irreducible): tournament-boundary effects — squad
cohesion, fatigue, knockout psychology, late injuries — cannot be detected by any
match-stream diagnostic and are bounded only by sensitivity. H002 is for-record at the
match-model level; the live-tournament magnitudes retain this stated bias.

## Wagering verdict (EV vs FanDuel) — NO ACTIONABLE BET

With prices available the objective shifts to **expected value vs the de-vigged
market**, not raw probability. De-vigging the FanDuel reach-R16/QF board (survivor-count
normalization) and pricing the model's marginals against it:

- a handful of singles show positive EV (reach-R16: 4/18; reach-QF: 7/25), **but they
  cluster on host/host-adjacent teams** (Canada +0.17, Mexico, Colombia, Ecuador) —
  exactly where the model's crude fixed +100-Elo host bonus is least trustworthy. So the
  apparent edge most plausibly reflects **model bias, not market mispricing**; a sharp
  book prices hosts well.
- they are **not actionable**: no parameter-honest CI + multiplicity control, marginals
  not yet live-conditioned on the 12 played matches, de-vig is approximate.
- **parlays are information-only** — there is no quoted joint price, and the
  realized-outcome validation gate is **infeasible** without a historical odds archive
  (none exists). Per [plan_wagering](../methodology/plan_wagering_2026-06-15.md), no
  correlation/parlay wager is actionable until that archive is sourced.

**Verdict: no actionable bet on present evidence** — the honest, expected outcome
against a sharp book with thin single-tournament data. Details:
[wagering_ev_2026-06-15.json](../../reports/wagering_ev_2026-06-15.json).

---

## (Provisional H001) Recommendation — retained for the record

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

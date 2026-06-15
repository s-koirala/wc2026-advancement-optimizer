# Methodology — Market-Implied Probabilities and De-vigging

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Scope:** Converting bookmaker odds into probability forecasts, removing the
overround (bookmaker margin / "vig"), and the calibration evidence that
de-vigged odds are strong forecasts. Defines how market probabilities serve as
primary inputs and/or as anchor and validation for the structural goal model in
[methodology_match-outcome-models_2026-06-15.md](methodology_match-outcome-models_2026-06-15.md).

---

## 1. The overround problem

Decimal odds o_k on the k outcomes of a market imply raw probabilities
q_k = 1/o_k. For a market with a positive bookmaker margin, Σ_k q_k = 1 + m > 1,
where m is the **overround**. The raw q_k therefore cannot be used as
probabilities directly; the margin must be removed to recover a normalised
forecast {p_k}, Σ p_k = 1. The non-trivial question is *how* the margin is
distributed across outcomes, because different de-vigging models make different
assumptions about where the margin sits (uniformly, or concentrated on
favourites vs longshots).

---

## 2. De-vigging methods

### 2.1 Proportional normalisation (basic)

p_k = q_k / Σ_j q_j. Distributes the margin in proportion to the raw implied
probability. Simple and parameter-free, but assumes the margin is spread
multiplicatively and ignores the favourite–longshot bias. Used as a baseline
only.

### 2.2 Power method (Clarke, Kovalchik & Ingram 2017)

Each fair probability is modelled as p_k = q_k^{1/τ} (equivalently, raw
probabilities raised to a fixed power), with τ chosen so that Σ_k p_k = 1. The
power transform (i) never returns probabilities outside [0,1] when applied in
either direction, and (ii) accommodates the favourite–longshot bias, which
proportional normalisation cannot. Across three large single-sport bookmaker
datasets, Clarke et al. (2017) report that the power method universally
outperforms the multiplicative/proportional method and is comparable to or
better than Shin's method. The exponent τ is solved per market by the
normalisation constraint — it is a fitted quantity, not a hand-set number.
Clarke, S. R., Kovalchik, S. & Ingram, M. (2017), *American Journal of Sports
Science*, 5(6), 45–49,
[doi:10.11648/j.ajss.20170506.12](https://doi.org/10.11648/j.ajss.20170506.12).

### 2.3 Shin (1993) insider-adjusted method

Shin (1993) derives the margin from a market microstructure model in which a
fraction *z* of trade comes from better-informed (insider) bettors. The
bookmaker sets prices to protect against this informed flow, which produces a
margin that is **larger on longshots** — i.e. the model endogenously generates
the favourite–longshot bias rather than assuming it. Recovering {p_k} requires
solving for the insider-incidence parameter z that satisfies the model's
normalisation; z is estimated per market, not assumed. Shin, H. S. (1993),
*The Economic Journal*, 103(420), 1141–1153,
[doi:10.2307/2234240](https://doi.org/10.2307/2234240).

### 2.4 Selection among de-vigging methods — no magic numbers

Which de-vigging map (proportional / power / Shin) is used is decided
empirically: compare the calibration (log-loss, Brier, reliability) of each
method's outputs against realised outcomes on a held-out, time-ordered sample
(walk-forward), consistent with [rules/quant-project.md](../../rules/quant-project.md).
The method's internal parameters (τ for power; z for Shin) are solved per market
from the constraint. No fixed margin-split is assumed a priori.

---

## 3. Calibration evidence: de-vigged odds are strong forecasts

- **Štrumbelj (2014)** evaluates de-vigging maps directly and finds that
  probabilities recovered with **Shin's model are more accurate forecasts** than
  those from basic normalisation or regression de-vigging, while also showing
  bookmakers differ as probability sources and that exchange odds are not always
  best (especially in smaller markets). This is the primary citation justifying
  (a) preferring a bias-aware de-vig (Shin or power) over plain normalisation,
  and (b) treating market-implied probabilities as a high-quality forecast.
  Štrumbelj, E. (2014), *International Journal of Forecasting*, 30(4), 934–943,
  [doi:10.1016/j.ijforecast.2014.02.008](https://doi.org/10.1016/j.ijforecast.2014.02.008).
- **Wunderlich & Memmert (2018)** show that betting-odds-derived ratings
  frequently match or beat mathematical models in soccer forecasting and build a
  forecasting system that explicitly ingests odds, corroborating the use of
  market information as a forecast input and anchor. Wunderlich, F. & Memmert, D.
  (2018), *PLOS ONE*, 13(6), e0198668,
  [doi:10.1371/journal.pone.0198668](https://doi.org/10.1371/journal.pone.0198668).

---

## 4. Role in this project: primary input vs anchor/validation

Market data enter the pipeline in one of two interchangeable roles, decided by
the calibration comparison of §2.4 and the anchoring requirement of the
match-outcome methodology:

1. **As primary probabilities — restricted to liquid props that pass their own
   calibration check.** Where a **liquid** market exists for the exact quantity
   needed — e.g. an advancement **prop** ("Team A to reach the Round of 16",
   "Team B to be eliminated in groups") — the de-vigged prop probability **may**
   be used directly as the marginal advancement probability for that team **only
   if that prop class passes its own reliability-diagram holdout check** (§5).
   This restriction matters because the calibration evidence cited in §3
   (Štrumbelj 2014; Wunderlich & Memmert 2018) is for **1X2 / match markets**, not
   for thin advancement props; their accuracy does **not** transfer
   automatically. **Thin-prop calibration is therefore an explicit assumption to
   validate, not an established fact:** a prop that is illiquid, stale, or fails
   its reliability check is demoted to anchor/validation use (role 2) rather than
   used as a primary marginal. Such props are typically two-outcome (yes/no)
   markets; de-vigging proceeds as in §2 on the two-leg book.
2. **As an anchor / validation target.** The structural goal model produces its
   own implied per-match and per-team advancement probabilities. These are
   calibrated against de-vigged **match** odds (1X2) and validated against
   de-vigged **advancement props** via reliability diagrams and out-of-sample
   log-loss. The structural model is preferred for the *joint* / bracket
   simulation because props price each team's advancement **marginally**;
   only a simulation over the bracket captures the dependence between teams (see
   [methodology_montecarlo-bracket-sim_2026-06-15.md](methodology_montecarlo-bracket-sim_2026-06-15.md)).

**Why props alone are insufficient for the objective.** The optimiser maximises a
**joint** advancement probability across a 4-team combination. Market advancement
props give only the **marginals** P(team reaches round); they do not price the
joint distribution, and in particular they do not encode within-group
competition for the same slots or the mutual exclusivity of same-quadrant teams
at the quarterfinal. Props therefore anchor and validate the marginals, while the
structural Monte Carlo supplies the dependence the objective requires.

---

## 5. Assumptions to validate explicitly

Per CLAUDE.md verification rules, the following are stated and checked, not
assumed:

- **Margin model fit.** Confirm the chosen de-vig (power/Shin) reproduces
  Σ p_k = 1 and yields better holdout calibration than proportional
  normalisation before adoption (§2.4, §3).
- **Thin-prop calibration (gate for §4.1 primary use).** Before any de-vigged
  advancement prop is used as a primary marginal, confirm the prop is liquid and
  that its de-vigged probabilities pass a reliability-diagram holdout check on
  realised advancement outcomes. The cited calibration evidence (§3) is for
  1X2/match markets and does **not** establish thin-prop calibration; a prop that
  fails or lacks sufficient resolved history is restricted to anchor/validation
  use (role 2).
- **Market efficiency / stationarity.** Calibration is validated on a
  time-ordered holdout; any drift in margin or calibration across the sample is
  reported.
- **Snapshot point-in-time.** Odds are captured at a documented snapshot
  timestamp (vendor + snapshot date) so that no post-event information leaks
  into a probability used as an input — consistent with the no-look-ahead rule.

---

## References

- Shin, H. S. (1993). Measuring the incidence of insider trading in a market for
  state-contingent claims. *The Economic Journal*, 103(420), 1141–1153.
  [doi:10.2307/2234240](https://doi.org/10.2307/2234240) — *Tier 1.*
- Clarke, S. R., Kovalchik, S. & Ingram, M. (2017). Adjusting bookmaker's odds to
  allow for overround. *American Journal of Sports Science*, 5(6), 45–49.
  [doi:10.11648/j.ajss.20170506.12](https://doi.org/10.11648/j.ajss.20170506.12)
  — **Tier 1 (caveat).** (Identical tier label to entry 7 of
  [../literature/literature_references_2026-06-15.md](../literature/literature_references_2026-06-15.md):
  method independently reproduced and treated as Tier 1; small/independent venue
  caveat noted there.)
- Štrumbelj, E. (2014). On determining probability forecasts from betting odds.
  *International Journal of Forecasting*, 30(4), 934–943.
  [doi:10.1016/j.ijforecast.2014.02.008](https://doi.org/10.1016/j.ijforecast.2014.02.008)
  — *Tier 1.*
- Wunderlich, F. & Memmert, D. (2018). The betting odds rating system: using
  soccer forecasts to forecast soccer. *PLOS ONE*, 13(6), e0198668.
  [doi:10.1371/journal.pone.0198668](https://doi.org/10.1371/journal.pone.0198668)
  — *Tier 1.*

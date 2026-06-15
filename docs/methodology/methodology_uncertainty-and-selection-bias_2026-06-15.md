# Methodology — Monte Carlo Uncertainty and Selection Bias

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Scope:** Quantifying the uncertainty of an estimated joint advancement
probability p̂_C, sizing the number of simulations N, attaching a confidence
interval to the selected combination, and correcting the **winner's-curse /
selection bias** introduced by taking an argmax over a very large set of labelled
combinations. **Scope note (§5):** the project-mandated data-snooping tests
(White 2000 Reality Check; Hansen 2005 SPA; Ledoit–Wolf 2008) per
[rules/quant-project.md](../../rules/quant-project.md) apply to a
**realised-outcome backtest of the selected rule across tournaments**, NOT to
ranking combinations inside a single model's simulation (which has no realised
out-of-sample outcome — see §5). Within-model selection bias is handled by the MC
and parameter-resampling machinery of §1–§4.

---

## 1. Monte Carlo standard error of a single p̂

Each per-replicate joint indicator J_C[s] ∈ {0,1} is a Bernoulli draw with success
probability p_C; p̂_C is their sample mean over N i.i.d. replicates. The Monte
Carlo standard error is the textbook binomial-proportion result

    SE_MC(p̂_C) = sqrt( p_C (1 − p_C) / N ),

estimated by plugging in p̂_C. This is the sampling error of the *estimator
given the model* — it is **not** model/parameter uncertainty (that is handled by
the anchoring/calibration and bootstrap in §3–4). The maximum of p(1−p) is at
p=0.5, giving the conservative bound SE_MC ≤ 1/(2√N).

---

## 2. Choosing N — sized to the inter-combination gap, not hand-set

N is a tunable and is **not** assigned a round number by fiat. The selection
rule: N must be large enough that the Monte Carlo error is small relative to the
**gap** between the leading combinations, so the argmax is not an artefact of
simulation noise.

Operationally:

1. Run a pilot of N₀ replicates. Estimate the top combination's p̂_(1) and the
   runner-up p̂_(2), and the gap δ̂ = p̂_(1) − p̂_(2).
2. The two estimates share the same N replicates, so the relevant quantity is the
   SE of the **paired difference** of indicators,
   SE(δ̂) = sqrt( Var(J_(1) − J_(2)) / N ) with
   Var(J_(1) − J_(2)) = Var J_(1) + Var J_(2) − 2·Cov(J_(1), J_(2)). The **sign of
   Cov(J_(1), J_(2)) is not known a priori** and must be estimated from the pilot:
   pairing tightens the SE only if the covariance is positive. For the genuine
   top-2 competitors the structural dependence documented in the bracket-sim doc
   (§4 — within-group slot competition is negatively associated; same-quadrant QF
   berths are mutually exclusive) makes a **negative** covariance the more likely
   case, in which case Var(J_(1) − J_(2)) **exceeds** the independent sum and the
   required N is **larger**, not smaller. Estimate Cov(J_(1), J_(2)) — hence
   Var(J_(1) − J_(2)) — from the pilot and let its empirical sign determine the N.
3. Choose N so that SE(δ̂) is a small fraction of δ̂ — i.e. so that the ordering
   of the top combinations is resolved with the desired confidence. The target
   ratio (how many standard errors of separation) is itself justified by the
   confidence level required for the decision (e.g. a z for a stated one-sided
   confidence), not picked arbitrarily; document the chosen confidence level and
   the resulting N from the pilot variance.

**Two corrections to the naive top-2 rule (do not size N on the top-2 gap
alone):**

(i) **The confidence level / decision loss must be PRE-REGISTERED before the run.**
The "desired confidence" / target separation ratio above is otherwise a deferred
magic number — a tunable left unspecified until after seeing results, which the
project's pre-registration mandate (design.md per
[CLAUDE.md](../../CLAUDE.md) and the quant rules) forbids. The confidence level (or,
preferably, an explicit decision-loss function over choosing a sub-optimal
combination) is **frozen in design.md and hashed before the N-sizing run**, not
chosen post hoc to rationalise whatever N was affordable.

(ii) **Size N against a MULTIPLICITY-ADJUSTED separation, not the top-2 gap.** The
optimiser is an argmax over ~10^6 candidates (§4): this is a **max-of-many**
problem, so resolving only the gap δ̂ = p̂_(1) − p̂_(2) between the top two is
insufficient — many near-tied competitors below the runner-up also inflate the
chance that the empirical argmax is not the true argmax. N must instead be sized
so that SE(p̂) is small relative to the gap to the **k-th nearest competitor**
under a **multiplicity adjustment**. Because the candidate p̂'s are strongly
dependent (shared replicates plus the structural §4 associations), the
independence-assuming Šidák/Bonferroni corrections are severely conservative here;
the **primary** adjustment is therefore the dependence-aware **max-statistic** —
the bootstrap distribution of the maximum over the candidate set — with
Šidák/Bonferroni reported only as conservative bounds. The choice is pre-registered
in design.md. Equivalently, target a family-wise (not per-pair) error rate for "the
reported argmax is the true argmax." The effective number of near-ties is estimated from
the pilot (count of combinations within a few SE of the leader), so the
adjustment is data-driven, not assumed.

This ties N to estimated quantities (δ̂, the pilot variance, and the
multiplicity-adjusted competitor gap) and to a pre-registered confidence/loss
rather than a magic constant, satisfying the no-magic-number mandate. The pilot
variance, the **pre-registered** target confidence/loss, the effective number of
near-ties, and the solved N are all logged.

---

## 3. Bootstrap CI on the selected combination's joint probability

Report an interval, not a point, for the chosen p̂_C. Because the reach tensor's
rows (replicates) are i.i.d. tournaments, resample **simulation rows** with
replacement to form a nonparametric bootstrap distribution of p̂_C and take a
percentile (or BCa) interval (Efron & Tibshirani 1993). For a simple Bernoulli
mean this nearly coincides with the binomial interval of §1; the bootstrap is
retained because (a) the selected statistic is an argmax-conditioned quantity and
(b) it generalises to any downstream functional of the reach tensor (e.g.
combination rankings). Efron, B. & Tibshirani, R. J. (1993), *An Introduction to
the Bootstrap*, Chapman & Hall,
[ISBN 978-0-412-04231-7](https://search.worldcat.org/isbn/9780412042317).

**Note (scope — this corrects only the MC winner's-curse under a FIXED model).**
The row-resampling bootstrap quantifies **Monte Carlo sampling uncertainty only**,
holding the fitted strength parameters fixed. It does **not** remove the larger
selection bias that arises from optimising over ~10^6 combinations under
**uncertain strength parameters**: resampling simulation rows re-uses the *same*
point-estimated strengths in every bootstrap replicate, so it cannot see
parameter risk. Model / parameter uncertainty (strength estimates, de-vig choice)
is the **dominant** uncertainty source and is propagated separately in the
parameter-uncertainty layer (§4.2) by re-simulating under resampled/perturbed
strength draws; it is reported alongside the MC interval, never conflated with it.

---

## 4. The selection problem: winner's curse over ~10^6 combinations

The optimiser evaluates an argmax over a combinatorially large set of labelled
4-team combinations (order of 10^6, given the choose-2-for-R16 and
choose-2-for-QF structure over ~48 teams). Taking the maximum of many noisy
estimates yields an **optimistically biased** estimate of the chosen
combination's true joint probability — the winner's curse / post-selection
inference problem. The reported p̂ for the argmax overstates p in expectation,
and the more combinations searched, the larger the inflation.

**Two distinct selection biases — do not conflate them.** (A) The
**Monte-Carlo winner's-curse** under a *fixed* fitted model: even with the true
strengths known, taking the max over many noisy p̂ inflates the leader. (B) The
**parameter-uncertainty selection bias**: optimising over ~10^6 combinations while
the strengths themselves are *estimated* means the argmax partly chases favourable
**parameter** noise, and this is the larger effect. The remedies below are split
accordingly — §4.1 addresses (A); §4.2 addresses (B). Row-resampling bootstrap and
disjoint-block honest re-estimation **under a fixed model correct only (A) and do
NOT remove (B).**

### 4.1 Remedies for the Monte-Carlo winner's-curse (fixed model)

1. **Report runner-ups within MC error.** Present not just the argmax but the set
   of combinations whose p̂ lies within the Monte Carlo error band of the leader
   (§1–2). If several combinations are statistically indistinguishable, the
   decision is reported as a set, not a spuriously precise single winner.
2. **Disjoint-replicate honest estimate (fixed-model bias only).** Select the
   combination on one independent block of replicates and **re-estimate its
   joint probability on a second, disjoint block** of replicates (or a fresh-seed
   re-simulation), *holding the fitted strengths fixed*. The held-out estimate is
   unbiased for the selected combination **with respect to MC noise** because
   selection and estimation use disjoint samples. **Caveat:** because both blocks
   share the same point-estimated strengths, this removes only the MC
   winner's-curse (A), **not** the parameter-driven selection bias (B).
3. **Bias-corrected reporting.** Where a full split is too costly, report the
   MC selection-inflation magnitude from the pilot (gap between in-search max and
   held-out value) so the reader can discount the headline p̂.

### 4.2 Remedy for parameter-uncertainty selection bias (the dominant effect)

The honest re-estimation that actually targets bias (B) must move to the
**parameter layer**: do not re-evaluate the selected combination under the same
strengths, re-evaluate it under **independently drawn strengths**.

4. **Select under one strength draw, re-evaluate under independent strength
   draws.** Draw the team strengths from their bootstrap or posterior distribution
   (or refit on a **fresh walk-forward window disjoint** from the selection
   window). Run the full simulation and pick the argmax combination **under that
   draw**. Then **re-evaluate that selected combination's joint probability under
   a set of independently resampled strength draws** (or an independent
   walk-forward fit). The drop from the in-selection p̂ to the
   independent-strength-draw p̂ is the honest, parameter-aware estimate and
   exposes selection bias (B). This is the sample-splitting cure applied at the
   layer where the dominant uncertainty lives, not at the (cheaper, smaller) MC
   layer.
5. **Report the full decomposition.** Headline in-selection p̂; MC-honest p̂
   (§4.1.2); parameter-honest p̂ (§4.2.4). The gap §4.2 reveals is the one the
   reader should weight most heavily.

---

## 5. Two distinct questions, and the correct scope of White / Hansen / Ledoit–Wolf

A common error is to reach for the project's mandated data-snooping tests
(White 2000 Reality Check; Hansen 2005 SPA; Ledoit–Wolf 2008) to rank the ~10^6
combinations **inside one model's simulation**. That is a **misapplication**, for
a structural reason: those tests require a **loss differential of forecasts versus
realised out-of-sample results**. The Monte Carlo replicates here are **i.i.d.
draws from the team's OWN fitted model** — there is no realised, out-of-sample
tournament outcome to form a loss against. Applying White/Hansen/Ledoit–Wolf to
within-model combination ranking would test only **Monte-Carlo sampling noise of
the model against itself**, which is **circular** and answers nothing about
genuine predictive ability. Two genuinely different questions must be kept apart:

**(a) Is the argmax distinguishable from its runner-ups under Monte-Carlo noise?**
This is an *internal* question about the simulation, and it is answered by the
machinery already in this document — **not** by White/Hansen/Ledoit–Wolf:
- the binomial / paired-difference standard error of §1–§2 (the SE of the
  indicator difference between leading combinations), and
- the row-resampling bootstrap of §3,
both framed as a **max-statistic over many candidates** (the multiplicity-adjusted
N-sizing and family-wise "is the reported argmax the true argmax" criterion of §2,
and the selection-bias decomposition of §4). These quantify whether the ordering
survives MC noise and parameter resampling; they make no reference to realised
outcomes because none exist inside the simulation.

**(b) Is the MODEL itself calibrated to reality?** This is the *external*
question — whether the fitted score-line / advancement model matches what actually
happens — and it is answered by **out-of-sample log-loss / Brier against realised
results**, which lives in the match-outcome and de-vig methodology documents
([methodology_match-outcome-models_2026-06-15.md](methodology_match-outcome-models_2026-06-15.md)
§6 walk-forward predictive-likelihood; and the de-vig calibration in
[methodology_market-implied-and-devig_2026-06-15.md](methodology_market-implied-and-devig_2026-06-15.md)
§3). Within-model combination ranking cannot substitute for this.

**Where White / Hansen / Ledoit–Wolf DO apply (re-scoped, not deleted).** These
tests apply **only to a backtest of the strategy's REALIZED performance against
actual tournament outcomes** — i.e. when the *output* of this whole pipeline (the
chosen-combination rule) is run across **many historical tournaments** and scored
against what really happened, producing a genuine forecast-vs-realised loss
series. In that setting:

- **White (2000) Reality Check** controls the family-wise error from searching
  many candidate *strategies/rules* against a benchmark, using realised
  performance. White, H. (2000), *Econometrica*, 68(5), 1097–1126,
  [doi:10.1111/1468-0262.00152](https://doi.org/10.1111/1468-0262.00152).
- **Hansen (2005) SPA**, the studentised, more powerful refinement less sensitive
  to dominated alternatives, is the project's registered correction method
  (Hansen SPA gate over the strategy family, per the project CLAUDE.md) — applied
  to the **realised-outcome backtest**, not to within-model ranking. Hansen, P. R.
  (2005), *Journal of Business & Economic Statistics*, 23(4), 365–380,
  [doi:10.1198/073500105000000063](https://doi.org/10.1198/073500105000000063).
- **Ledoit & Wolf (2008)** studentised time-series bootstrap is the pairwise tool
  for comparing two *realised* strategy performance series, again on actual
  outcomes. Ledoit, O. & Wolf, M. (2008), *Journal of Empirical Finance*, 15(5),
  850–859,
  [doi:10.1016/j.jempfin.2008.03.002](https://doi.org/10.1016/j.jempfin.2008.03.002).

In short: §1–§4 settle question (a) (MC + parameter noise inside the model);
out-of-sample calibration settles question (b) (model vs reality); and
White/Hansen/Ledoit–Wolf are reserved for question (c) — a realised-outcome
backtest of the rule across tournaments — which is the only place a genuine
forecast-vs-realised loss differential exists. The citations are retained for that
role; they are **not** invoked to rank combinations within a single simulation.

---

## 6. Reporting checklist

For the selected combination, report: p̂ (in-search), MC-honest held-out p̂
(§4.1), **parameter-honest p̂ under independent strength draws (§4.2)**, MC
standard error (§1), N and its **pre-registered, multiplicity-adjusted** sizing
rationale (§2), bootstrap CI (§3), and the within-error runner-up set (§4.1).
**Do NOT report a White/Hansen/Ledoit–Wolf verdict over the within-model
combination ranking — those tests do not apply there (§5);** a White/Hansen/SPA
verdict is reported only if/when the selected rule is backtested against
**realised** outcomes across tournaments (§5, question (c)). RNG seed, pilot
variance, and the **pre-registered** confidence level / decision loss are logged
in the ReproLog per CLAUDE.md.

---

## References

- Efron, B. & Tibshirani, R. J. (1993). *An Introduction to the Bootstrap.*
  Chapman & Hall / CRC, New York. ISBN 978-0-412-04231-7. — *Tier 1 (canonical
  monograph).*
- White, H. (2000). A reality check for data snooping. *Econometrica*, 68(5),
  1097–1126. [doi:10.1111/1468-0262.00152](https://doi.org/10.1111/1468-0262.00152)
  — *Tier 1.*
- Hansen, P. R. (2005). A test for superior predictive ability. *Journal of
  Business & Economic Statistics*, 23(4), 365–380.
  [doi:10.1198/073500105000000063](https://doi.org/10.1198/073500105000000063)
  — *Tier 1.*
- Ledoit, O. & Wolf, M. (2008). Robust performance hypothesis testing with the
  Sharpe ratio. *Journal of Empirical Finance*, 15(5), 850–859.
  [doi:10.1016/j.jempfin.2008.03.002](https://doi.org/10.1016/j.jempfin.2008.03.002)
  — *Tier 1.*

### Internal cross-references

- [methodology_montecarlo-bracket-sim_2026-06-15.md](methodology_montecarlo-bracket-sim_2026-06-15.md)
  — reach tensor, joint-frequency estimator, §4 structural dependence (basis for the
  Cov sign discussion in §2).
- [methodology_match-outcome-models_2026-06-15.md](methodology_match-outcome-models_2026-06-15.md)
  §6 — walk-forward predictive-likelihood (calibration, question (b)).
- [methodology_market-implied-and-devig_2026-06-15.md](methodology_market-implied-and-devig_2026-06-15.md)
  §3 — de-vig reliability-diagram / log-loss calibration (question (b)).

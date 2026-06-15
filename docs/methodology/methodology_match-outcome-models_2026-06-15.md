# Methodology — Match-Outcome Models

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Scope:** Specification of the per-match generative model(s) that feed the Monte
Carlo bracket simulation. This document fixes the model class, parameterisation,
estimation procedure, and the rule that every tunable is selected empirically
(no hand-set magic numbers), per the project's CLAUDE.md evidence hierarchy and
[rules/quant-project.md](../../rules/quant-project.md).

---

## 1. Why a goal model rather than a W/D/L model

The optimiser's objective is the **joint** probability that a chosen 4-team
combination reaches specified rounds. Two structural features make a goal-level
generative model necessary rather than a pure win/draw/loss (1X2) categorical
model:

1. **Group-stage tie-breaks.** FIFA group ranking is resolved primarily on
   points, then on **goal difference** and **goals scored** (FIFA competition
   regulations). A model that emits only W/D/L cannot rank teams level on points
   and therefore cannot determine which teams advance. A goal model emits the
   full score line, so goal difference and goals scored fall out directly.
2. **Knockout margins and extra-time / penalties.** Knockout ties that are level
   after 90 minutes proceed to extra time and possibly penalties. A score-line
   model supplies the margin distribution required to resolve "drawn after 90"
   into a single qualifier (see
   [methodology_montecarlo-bracket-sim_2026-06-15.md](methodology_montecarlo-bracket-sim_2026-06-15.md)).

A 1X2 model discards exactly the information (the score line) that the
tournament's own progression rules consume. The goal model is therefore the
primitive; W/D/L probabilities are recovered as a marginal of the score-line
distribution when needed.

---

## 2. Independent-Poisson baseline (Maher 1982)

The foundational specification treats the two teams' goal counts as independent
Poisson variates whose means decompose into multiplicative team-specific
attack and defence strengths plus a home-advantage term (Maher 1982). For a
match between home team *i* and away team *j*:

- X_ij ~ Poisson(λ_ij), λ_ij = α_i · β_j · γ   (home goals)
- Y_ij ~ Poisson(μ_ij), μ_ij = α_j · β_i        (away goals)

where α denotes **attack strength** (larger α_i ⇒ team *i* scores more) and β
denotes **defence weakness** — the single consistent meaning used throughout this
document: **larger β_j ⇒ team *j* concedes more**, so β_j enters as a multiplier
on the *opponent's* goal mean (a weaker defence inflates the goals scored against
that team). γ is the home/host advantage. Maher (1982) introduced this
attack/defence/home decomposition and also noted the empirical inadequacy of full
independence, motivating a correlation term.

**Identifiability — both normalisation constraints (Dixon & Coles 1997).** The
multiplicative form is invariant to rescaling all attacks by a constant and all
defences by its reciprocal, so two constraints are required to fix the scale, not
one. Following Dixon & Coles (1997), impose **both**: mean log-attack = 0
(equivalently the geometric mean of {α_i} = 1) **AND** mean log-defence = 0
(geometric mean of {β_i} = 1). Stating only the attack constraint (as some
summaries do) leaves the defence scale unidentified; both are enforced here.

**Tournament note.** World Cup matches are played at neutral or host-nation
venues; the host-advantage term is retained only for the host (USA/Canada/Mexico
co-hosting) and otherwise set to the no-advantage value. Whether a residual host
effect is estimated or fixed is itself a model-selection question resolved by the
information-criterion procedure in §6, not by assumption.

---

## 3. Dixon–Coles correction and time-weighting (Dixon & Coles 1997)

Dixon & Coles (1997) extend Maher with two changes that are directly relevant to
this project:

1. **Low-score dependence correction.** Independence over-states the probability
   of certain low scores (notably 1–1) and under-states others (0–0, 1–0, 0–1).
   They introduce a multiplicative adjustment τ(x, y; λ, μ, ρ) applied to the
   probability mass on the four cells {(0,0),(0,1),(1,0),(1,1)}, governed by a
   single dependence parameter ρ. This correction matters here because group
   tie-breaks and knockout outcomes hinge on exactly these low-margin score
   lines.
2. **Time-decay weighting.** Recent matches are more informative about current
   strength. Dixon & Coles down-weight each historical observation by an
   exponential function of its age, exp(−ξ · Δt), in the pseudo-likelihood. The
   half-life implied by ξ is **not** assigned by hand: §6 fixes ξ by
   out-of-sample predictive-likelihood maximisation under walk-forward
   evaluation.

Full citation: Dixon, M. J. & Coles, S. G. (1997), *Journal of the Royal
Statistical Society: Series C (Applied Statistics)*, 46(2), 265–280,
[doi:10.1111/1467-9876.00065](https://doi.org/10.1111/1467-9876.00065).

---

## 4. Bivariate Poisson (Karlis & Ntzoufras 2003)

Karlis & Ntzoufras (2003) replace the independence assumption with a genuine
bivariate Poisson distribution, in which a common component λ₃ induces
non-negative correlation between the two teams' scores:

- X = W₁ + W₃, Y = W₂ + W₃, with W₁,W₂,W₃ independent Poisson(λ₁,λ₂,λ₃).

The marginal means are λ₁+λ₃ and λ₂+λ₃, and Cov(X,Y)=λ₃. They give an EM
algorithm for maximum-likelihood estimation and discuss diagonal-inflated
extensions to capture excess draws.

**These are NOT substitutable mechanisms for "the same" dependence — different
dependence regimes.** The common component induces only **non-negative**
correlation: Cov(X,Y) = λ₃ ≥ 0 by construction, so the plain bivariate Poisson
**cannot represent negative score dependence**. The Dixon–Coles ρ, by contrast,
admits **negative** low-score dependence and in football data is **typically
estimated negative** (Dixon & Coles 1997 report ρ < 0; the τ-correction lowers
the 1–1 cell and raises 0–0/1–0/0–1). The two parameters therefore capture
*opposite-signed* dependence regimes and are **not** alternative encodings of one
mechanism. Two consequences for model selection:

1. **Scope the comparison correctly.** A head-to-head "DC τ vs plain bivariate λ₃"
   is not like-for-like, because only one of the two can express the sign of
   dependence the data actually exhibit. The plain bivariate Poisson is a fair
   competitor only in the (uncommon) regime of positive score dependence.
2. **Like-for-like competitor to DC = diagonal-inflated bivariate Poisson
   (Karlis & Ntzoufras 2003).** The diagonal-inflated extension adds mass on the
   draw diagonal and can reproduce the low-score draw behaviour DC targets; it is
   the appropriate bivariate-Poisson competitor to the DC τ-correction, not the
   plain λ₃ model. The candidate set is therefore {independent Poisson,
   DC-corrected independent Poisson, diagonal-inflated bivariate Poisson}, with
   the plain (non-inflated) bivariate Poisson retained only to expose the sign
   restriction.

**Selection-table requirement.** The §6 model-selection table must **report the
estimated sign and magnitude of the dependence parameter** (ρ for DC; λ₃ and the
diagonal-inflation weights for the bivariate models). A model that can only
produce λ₃ ≥ 0 must be flagged as such when the data favour negative dependence.
The DC τ-correction and the bivariate-Poisson components are compared, not
stacked.

Full citation: Karlis, D. & Ntzoufras, I. (2003), *Journal of the Royal
Statistical Society: Series D (The Statistician)*, 52(3), 381–393,
[doi:10.1111/1467-9884.00366](https://doi.org/10.1111/1467-9884.00366).

---

## 5. Elo-logistic alternative and World Cup hybrids

A non-generative alternative derives match probabilities from rating
differentials. Hvattum & Arntzen (2010) construct Elo ratings from past results
and feed the rating difference into an ordered-logit regression; they document
that dynamic Elo-derived covariates carry stronger predictive information than
static historical aggregates. Hvattum, L. M. & Arntzen, H. (2010),
*International Journal of Forecasting*, 26(3), 460–470,
[doi:10.1016/j.ijforecast.2009.10.002](https://doi.org/10.1016/j.ijforecast.2009.10.002).

For international-tournament forecasting specifically, Groll, Ley, Schauberger &
Van Eetvelde (2019) propose a **hybrid**: a random forest over team covariates
augmented with ability parameters estimated by a Poisson ranking method,
applied to World Cup forecasting. This hybrid is the reference benchmark against
which the structural goal model is validated; it also justifies including an
Elo/ability covariate as an anchor (§7). Groll, A., Ley, C., Schauberger, G. &
Van Eetvelde, H. (2019), *Journal of Quantitative Analysis in Sports*, 15(4),
271–287, [doi:10.1515/jqas-2018-0060](https://doi.org/10.1515/jqas-2018-0060).

The Elo-logistic model emits 1X2 probabilities, not score lines. If selected as
primary it must be coupled with a margin model (e.g. a goal-supremacy
distribution conditioned on the rating difference) to satisfy the tie-break and
extra-time requirements of §1. This coupling cost is one reason the goal model is
the default primitive and the Elo hybrid is retained as benchmark/anchor.

---

## 6. Estimation and empirical selection of every tunable

**Parameters estimated from data:** attack {α_i}, defence {β_i}, home/host
effect γ, dependence parameter (ρ for Dixon–Coles, or λ₃ for bivariate Poisson),
under the relevant normalisation constraint. Estimation is by (weighted,
penalised) maximum likelihood / EM as specified by the chosen model class.

**Tunables and their selection rule — no magic numbers:**

| Tunable | Selection procedure |
|---|---|
| Time-decay rate ξ (half-life) | Maximise out-of-sample predictive log-likelihood over a grid of ξ under **walk-forward** evaluation (never k-fold; time-ordered, disjoint splits per quant rules). Report the selected half-life with its CV curve. |
| Dependence structure (independence vs DC τ vs diagonal-inflated bivariate Poisson; plain bivariate λ₃ only to expose the sign restriction) | Model comparison by information criterion (AIC/BIC) and out-of-sample log-loss / Brier on the walk-forward holdout. **The selection table must report the estimated sign and magnitude of the dependence parameter (ρ for DC; λ₃ + diagonal-inflation weights for bivariate) and flag any model whose Cov = λ₃ ≥ 0 restriction conflicts with a data-favoured negative ρ (§4).** |
| Inclusion of host effect | Same IC / holdout comparison; not assumed. |
| Any regularisation / prior strength on strengths | Selected on the walk-forward validation objective. |

This satisfies the CLAUDE.md mandate that every tunable carry an empirical-
selection rationale (grid/CV/IC), documented with citations, and that no
threshold be hand-set.

---

## 7. Anchoring / calibration requirement

Strength parameters estimated from international match history alone can drift
from current consensus (injuries, form, squad changes). Per the project's
anchoring requirement, the fitted strengths (and therefore the implied match
probabilities) **must be calibrated/anchored** against an external benchmark
before being used in simulation. The market-implied probabilities documented in
[methodology_market-implied-and-devig_2026-06-15.md](methodology_market-implied-and-devig_2026-06-15.md)
serve as that anchor and as an out-of-sample calibration check (reliability
diagram / log-loss against de-vigged market forecasts). The Groll et al. (2019)
hybrid and Hvattum–Arntzen (2010) Elo provide a second, model-based benchmark.
Calibration weight (how much to shrink the structural estimate toward the
anchor) is itself selected on the walk-forward objective, not fixed by hand.

---

## References

- Maher, M. J. (1982). Modelling association football scores. *Statistica
  Neerlandica*, 36(3), 109–118.
  [doi:10.1111/j.1467-9574.1982.tb00782.x](https://doi.org/10.1111/j.1467-9574.1982.tb00782.x)
  — *Tier 1 (peer-reviewed).*
- Dixon, M. J. & Coles, S. G. (1997). Modelling association football scores and
  inefficiencies in the football betting market. *Journal of the Royal
  Statistical Society: Series C (Applied Statistics)*, 46(2), 265–280.
  [doi:10.1111/1467-9876.00065](https://doi.org/10.1111/1467-9876.00065)
  — *Tier 1.*
- Karlis, D. & Ntzoufras, I. (2003). Analysis of sports data by using bivariate
  Poisson models. *Journal of the Royal Statistical Society: Series D (The
  Statistician)*, 52(3), 381–393.
  [doi:10.1111/1467-9884.00366](https://doi.org/10.1111/1467-9884.00366)
  — *Tier 1.*
- Hvattum, L. M. & Arntzen, H. (2010). Using ELO ratings for match result
  prediction in association football. *International Journal of Forecasting*,
  26(3), 460–470.
  [doi:10.1016/j.ijforecast.2009.10.002](https://doi.org/10.1016/j.ijforecast.2009.10.002)
  — *Tier 1.*
- Groll, A., Ley, C., Schauberger, G. & Van Eetvelde, H. (2019). A hybrid random
  forest to predict soccer matches in international tournaments. *Journal of
  Quantitative Analysis in Sports*, 15(4), 271–287.
  [doi:10.1515/jqas-2018-0060](https://doi.org/10.1515/jqas-2018-0060)
  — *Tier 1.*

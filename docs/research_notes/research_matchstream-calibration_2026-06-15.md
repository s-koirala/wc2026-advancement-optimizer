# Research Note — Match-Stream Calibration of the Generative Match Model

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Author:** SKIE
**Status:** literature collection for design decision (estimand / population shift)

---

## 0. Scope and the estimand shift

A Monte-Carlo World Cup forecaster cannot be calibrated or hypothesis-tested on
*past tournaments*: rosters are non-stationary across 4-year editions, the
cross-tournament sample is on the order of one event per cycle, and roster
imputation for retired squads is infeasible, so any tournament-level test lacks
external validity (small-n, non-stationary population).

The resolution adopted here is to **change the estimand and the population**:

- **Population for fitting:** all recent international matches — qualifiers,
  friendlies, UEFA/CONCACAF Nations League, continental cups — thousands of
  matches per cycle.
- **Estimand:** the parameters of the *generative match model*, i.e. the mapping

  `(team-strength difference, home advantage) → scoreline distribution`,

  realised as a (bivariate) Poisson / Dixon–Coles process with goal rate, low-score
  dependence (`rho`/`tau`), and a home-advantage term. Roster identity is *not* a
  parameter of this object; it enters only through a **continuously-updated team
  rating** (Elo / FIFA / SPI) that already encodes the current roster.
- **Validation:** out-of-sample on the match stream (temporal holdout /
  walk-forward), not on tournaments.

**Stationarity assumption, stated at the match-model level:** conditional on the
rating difference and home indicator available at time *t*, the conditional
scoreline distribution `P(goals_home, goals_away | Δrating_t, home_t; θ)` is
governed by a parameter vector `θ` (goal rate, dependence, home advantage,
draw-inflation) that is **time-invariant, or drifts slowly enough to be tracked
by time-localised estimation.** Roster non-stationarity is absorbed by the rating
input; only the *mapping* `θ` is assumed (locally) stationary. This is the
testable assumption — see §4.

---

## 1. The estimand / population argument: models are fitted on the match stream, and the rating→outcome mapping is the roster-invariant object

**Claim 1.1 — Football scoreline models are fitted on the league/international
match stream with time-localised parameters, not on tournaments.** Dixon & Coles
fit a Poisson-based scoreline model to English league and cup matches 1992–1995
and explicitly introduce a time component so that recent matches dominate the
estimate of each team's attack/defence strength; the model is re-fitted as the
stream advances rather than estimated once per season.
*[Dixon & Coles 1997, JRSS-C 46(2):265–280, https://doi.org/10.1111/1467-9876.00065 — Tier 1 (peer-reviewed).]* Verified against publisher abstract.

**Claim 1.2 — The bivariate-Poisson scoreline structure is the canonical
generative match model.** Karlis & Ntzoufras replace the independent-Poisson
assumption with a bivariate Poisson, adding a covariance term that improves fit
and, crucially, the modelled number of draws — the low-score dependence that
Dixon–Coles handled with their `tau` correction.
*[Karlis & Ntzoufras 2003, JRSS-D (The Statistician) 52(3):381–393, https://doi.org/10.1111/1467-9884.00366 — Tier 1.]* Verified (Wiley listing + author-hosted PDF).

**Claim 1.3 — A continuously-updated rating is the roster-current strength input
to the scoreline model; the rating→outcome map is what must generalise.** Hvattum
& Arntzen take Elo ratings — updated match-by-match from the result stream — as
the *covariate* feeding an ordered-logit outcome model, and show Elo-derived
strength predicts match results out-of-sample. The roster enters only through the
rating; the fitted mapping is estimated and validated on the match stream.
*[Hvattum & Arntzen 2010, Int. J. Forecasting 26(3):460–470, https://doi.org/10.1016/j.ijforecast.2009.10.002 — Tier 1.]* Title/venue/volume/pages verified via RePEc and ScienceDirect listings; **DOI inferred from the journal/volume and not byte-confirmed on the publisher page — see Open items.**

**Claim 1.4 — For *international* football specifically, the operational recipe is
bivariate-Poisson scorelines + a weighted-maximum-likelihood Elo-type rating, and
this is the basis of published World Cup forecasts.** Ley, Van de Wiele & Van
Eetvelde compare 10 strength-based models (Thurstone–Mosteller, Bradley–Terry,
independent and bivariate Poisson) estimated by *weighted* maximum likelihood with
a match-importance weight and a time-depreciation weight; they find the bivariate
and independent Poisson models best by Ranked Probability Score, and the resulting
ratings are used to forecast international tournaments.
*[Ley, Van de Wiele & Van Eetvelde 2019, Statistical Modelling 19(1):55–73, https://doi.org/10.1177/1471082X18817650 — Tier 1.]* Verified (SAGE + ORBilu + arXiv:1705.09575 preprint).

**Claim 1.5 — Hybrid World Cup forecasters combine a learner with a ranking-method
strength parameter, and validate on the held-out tournament's match set.** Groll et
al. combine a random forest with Poisson-ranking ability parameters that "reflect the
current strength of the teams," train on all matches of World Cups 2002–2014, and use
the 2018 tournament's 64 matches as an independent validation set, outperforming the
betting odds.
*[Groll, Ley, Schauberger & Van Eetvelde 2019, "A hybrid random forest to predict soccer matches in international tournaments," J. Quantitative Analysis in Sports 15(4):271–287, https://doi.org/10.1515/jqas-2018-0060 — Tier 1.]* This peer-reviewed JQAS paper is the method source. Verified (De Gruyter + RePEc).
**Companion paper (separate, not the JQAS preprint):** Groll et al., "Prediction of the FIFA World Cup 2018 — A random forest approach with an emphasis on estimated team ability parameters," arXiv:1806.03208 — an applied World-Cup-2018 forecast companion to the JQAS method paper. Cite it as a distinct work, not as the preprint of doi:10.1515/jqas-2018-0060.

**Claim 1.6 — Operational forecaster (SPI) updates offensive/defensive ratings off
the match stream and maps them to a scoreline distribution.** FiveThirtyEight's Soccer
Power Index assigns each team an offensive rating (expected goals scored vs. an average
team on a neutral field) and a defensive rating (expected goals conceded); match
projections derive from these ratings, and the ratings are revised after every match in
a database of international matches.
*[FiveThirtyEight, "How Our Club Soccer Predictions Work" + `soccer-spi` data README — Tier 2 (official methodology), but a *commercial/journalistic* source, not peer-reviewed.]* **Primary unavailable (site wound down by ABC News, 2023); the SPI Poisson-mapping detail is asserted from secondary / Internet-Archive snapshots — verify before relying.** The GitHub `fivethirtyeight/data/soccer-spi/README.md` confirms match-by-match SPI ratings/forecasts but defers the goal-distribution mechanics to the prose methodology article, which could not be byte-confirmed live — see Open items.

**Claim 1.7 — The World Football Elo and the post-2018 FIFA ranking are the
roster-current strength signals available off the shelf.** World Football Elo
applies Elo to internationals with a match-importance weight `K`, a home-advantage
adjustment, and a goal-difference multiplier `G`. Since 16 August 2018 the FIFA
Men's World Ranking adopted an Elo-type "SUM" update (add/subtract per match by
expected vs. actual result, scaled by an importance coefficient).
*[eloratings.net "About"; FIFA "World Ranking Procedures (Men)" — Tier 2 (official documentation).]* Verified (eloratings.net, inside.fifa.com, corroborated by Wikipedia "FIFA Men's World Ranking"). Both are tertiary-to-official; **no peer-reviewed derivation of the exact constants — treat constants as documentation, not literature.**

---

## 2. Time-decay / recency weighting (slow drift in the mapping and in strength)

**Claim 2.1 — Exponential time-decay down-weighting of older matches is the
standard device for slow drift.** Dixon & Coles weight each match's
log-likelihood contribution by `exp(−ξ·Δt)`, with `Δt` the time before the
forecast date, so recent matches dominate while the full history is still used.
The decay rate `ξ` is a tunable hyperparameter, **not** a magic number: it is
selected by out-of-sample predictive performance.
*[Dixon & Coles 1997, https://doi.org/10.1111/1467-9876.00065 — Tier 1.]*
The original `ξ` value is reported in *half-week* time units and is specific to
their English-league data; it **must be re-optimised for the international match
stream** rather than copied. *(The frequently-quoted numeric `ξ` originates in
secondary blog write-ups — Tier 4 at best; do not import the constant.)*

**Claim 2.2 — Weighted maximum likelihood with a time-depreciation weight is the
documented practice for international ratings, and the weight is chosen by
predictive score.** Ley et al. estimate all 10 rating models by weighted ML with a
time-depreciation factor and select the configuration by Ranked Probability Score
on held-out matches — i.e. the decay is fixed by a proper score on the match
stream, satisfying the "no arbitrary thresholds" constraint.
*[Ley, Van de Wiele & Van Eetvelde 2019, https://doi.org/10.1177/1471082X18817650 — Tier 1.]*

**Claim 2.3 — A fully specified generative scoreline model with explicit
out-of-sample (calibration-curve) validation of the time-weighted fit.** Kharrat,
Boshnakov & McHale build a bivariate Weibull-count scoreline model (a generative
alternative to bivariate Poisson with tunable dispersion), and assess
out-of-sample performance via calibration curves and a betting test — a concrete
template for validating the goal-generating process itself, not just the 1X2 label.
*[Kharrat, Boshnakov & McHale 2017, Int. J. Forecasting 33(2):458–466, https://doi.org/10.1016/j.ijforecast.2016.11.006 — Tier 1.]* Verified (RePEc + ScienceDirect + Manchester repository).

**Note on "optimal decay":** the operative principle across §2 is that the
half-life/`ξ` is set by walk-forward minimisation of a proper score (RPS /
log-loss / Brier), with cross-validation, never hand-tuned. No single published
"optimal" value transfers across data sets; the optimisation procedure is the
citable object.

**Correction — half-life candidate anchors and the operative rule (do not import a constant).**
Two values circulate for the national-team time-decay half-life: **~1096 days
(≈ 3 yr)** and **~500 days**. Neither is a Ley-*confirmed* national-team constant
for this project's use: the ~1096 d figure and the ~500 d figure both come from
**secondary search summaries** of the Ley et al. weighted-Poisson work and its
women's-WC application, and the exact published half-period has not been
byte-confirmed against the paper's table (see Open items). **Present both 500 d and
~1096 d only as candidate anchors with stated attribution uncertainty.** The
operative rule is that the half-life `H` is **SELECTED by walk-forward proper-score
cross-validation over a grid** (e.g. [370, 1825] days), not imported as a constant;
the anchors bracket the grid, they do not fix `H`. The JSON priors file encodes this
as `time_decay_halflife_days = {grid, default:null, selection:"walk-forward
proper-score CV", note}` — no scalar default.

---

## 3. Proper scoring + calibration for match forecasts

**Claim 3.1 — Brier score: the canonical strictly-proper score for probability
forecasts.** Brier defined the mean-squared-error of probabilistic forecasts over
mutually exclusive categories; it is strictly proper (minimised in expectation by
the true probabilities).
*[Brier 1950, Monthly Weather Review 78(1):1–3, https://doi.org/10.1175/1520-0493(1950)078<0001:VOFEIT>2.0.CO;2 — Tier 1.]* Verified (AMS journal page; standard DOI form).

**Claim 3.2 — Logarithmic / Ignorance score: the local strictly-proper score.**
The general framework of (strictly) proper scoring rules — including the logarithmic
score and the connection between proper scores and the simultaneous assessment of
calibration and sharpness — is set out by Gneiting & Raftery.
*[Gneiting & Raftery 2007, JASA 102(477):359–378, https://doi.org/10.1198/016214506000001437 — Tier 1.]* Title/authors/venue/volume/pages verified (RePEc, author-hosted PDF); **DOI is the standard JASA DOI for this article but not byte-confirmed on the Taylor & Francis page — see Open items.**

**Claim 3.3 — Ranked Probability Score: the distance-sensitive score for ordered
categories.** Epstein introduced the RPS for probability forecasts over *ranked*
categories — rewarding probability mass placed *near* the realised category.
*[Epstein 1969, J. Applied Meteorology 8(6):985–987, https://doi.org/10.1175/1520-0450(1969)008<0985:ASSFPF>2.0.CO;2 — Tier 1.]* Verified (AMS journal page).

**Claim 3.4 — RPS is the recommended score for football 1X2 forecasts because the
outcome is ordinal (home / draw / away).** Constantinou & Fenton argue that scores
ignoring the ordinal structure are inadequate and advocate the RPS for football
forecast evaluation.
*[Constantinou & Fenton 2012, J. Quantitative Analysis in Sports 8(1), https://doi.org/10.1515/1559-0410.1418 — Tier 1.]* Cited by DOI only; the former "Article 12" designation has been dropped — it was a RePEc index number, not the publisher's article number. Verified (RePEc/EconPapers + QMRO repository; DOI confirmed via search index, **publisher page returned 405/redirect so not byte-fetched — see Open items**).

**Claim 3.5 — The RPS recommendation is contested; report log-loss/Brier
alongside RPS.** Wheatcroft argues the RPS can be a *worse* discriminator than the
ignorance (log) score for football and that the ordinal-distance rationale is weaker
than claimed. **Practical consequence:** report multiple proper scores (Brier, log,
RPS) rather than relying on RPS alone.
*[Wheatcroft 2021, J. Quantitative Analysis in Sports 17(4):273–287, https://doi.org/10.1515/jqas-2019-0089 — Tier 1.]* Verified (De Gruyter DOI + arXiv:1908.08980).

**Claim 3.6 — "Well-calibrated" = statistical consistency between forecast
probabilities and observed frequencies; assessed via reliability diagrams / PIT,
subject to maximising sharpness.** The calibration-and-sharpness diagnostic
paradigm (reliability diagram, PIT histogram; "maximise sharpness subject to
calibration") is the standard definition.
*[Gneiting, Balabdaoui & Raftery 2007, JRSS-B 69(2):243–268, https://doi.org/10.1111/j.1467-9868.2007.00587.x — Tier 1.]* Verified (Wiley/Oxford listing + author-hosted PDF). Publisher full-text was paywalled (HTTP 402); metadata confirmed.

**Operationalisation (no magic numbers).** "Tested out-of-sample" means a temporal
holdout / walk-forward on the match stream: fit `θ` on matches up to time *t*,
score the forecast for matches in (`t`, `t+Δ`] with Brier + log + RPS, slide
forward. Calibration is read from reliability diagrams on the pooled out-of-sample
forecasts; bin count and any CI band must themselves be justified (e.g. consistency
bands), not fixed arbitrarily.

---

## 4. Testing the stationarity assumption on the fitted match-model coefficients

The §0 assumption (`θ` time-invariant or slowly drifting) is **testable** by
treating the fitted coefficients — goal rate `λ`, home advantage, dependence
`rho`/`tau`, draw-inflation — as time series and applying parameter-stability /
structural-break diagnostics.

**Claim 4.1 — CUSUM / CUSUM-of-squares of recursive residuals and moving-window
regressions are the canonical tests of regression-coefficient constancy over
time.** Brown, Durbin & Evans introduced recursive residuals and the CUSUM /
CUSUM-of-squares tests, plus moving-regression diagnostics, specifically to test
whether regression relationships are constant through time.
*[Brown, Durbin & Evans 1975, JRSS-B 37(2):149–163 (publisher article pagination; 149–192 incl. discussion), https://doi.org/10.1111/j.2517-6161.1975.tb01532.x — Tier 1.]* Verified (Wiley DOI). **Practical translation:** roll the match-model fit over the stream, plot each coefficient with a moving window, and apply CUSUM to detect a regime change in the *mapping* (as distinct from a change in team strength, which the rating already tracks). **Note — fidelity correction:** the Brown–Durbin–Evans recursive-residual CUSUM is an *OLS* test; the match model is a weighted-Poisson / bivariate-Poisson MLE, so the OLS CUSUM is not the appropriate stability test here — see §4.3.

**Claim 4.2 — A single-known-breakpoint test (Chow) and its modern
unknown-breakpoint generalisations (sup-/exp-/ave-LM, F-statistics) complement
CUSUM when a candidate break date exists.** *(Chow 1960, Econometrica 28(3):591–605,
https://doi.org/10.2307/1910133 — Tier 1; cited from standard econometrics, **not
re-fetched this session — see Open items.** The unknown-break generalisations
[Andrews 1993; Bai & Perron 1998] are the rigorous route but were not pulled here.)*

**Operationalisation.** Candidate break events for the match-model coefficients
include rule changes (e.g. concussion substitutions, VAR roll-out), schedule shocks
(the COVID-19 fixture compression), and the August-2018 FIFA-rating methodology
change (which alters the *input* distribution feeding the mapping). A detected break
in `θ` invalidates pooling across the break and mandates a regime-localised refit;
time-decay (§2) partially insures against slow drift but not against a discrete
break.

### 4.3 Correction — use a GLM/ML-appropriate structural-stability test, not the OLS CUSUM

**The Brown–Durbin–Evans recursive-residual CUSUM (Claim 4.1) is derived for the
*OLS* linear model.** The match model here is a *weighted-Poisson / bivariate-Poisson
MLE*, for which OLS recursive residuals are not defined in the assumed way and the
CUSUM null distribution does not hold. The fidelity-correct test is the
**generalised empirical-fluctuation-process / ML-scores CUSUM** applied to the
cumulative sum of the estimating-equation (score) contributions of the fitted MLE,
i.e. the M-fluctuation framework of Zeileis & Hornik, implemented in the
**strucchange** package (`gefp` / `efp` on the ML scores).
*[Zeileis & Hornik 2007, "Generalized M-fluctuation tests for parameter instability,"
Statistica Neerlandica 61(4):488–508, https://doi.org/10.1111/j.1467-9574.2007.00371.x
— Tier 1; strucchange: Zeileis et al. 2002, J. Statistical Software 7(2),
https://doi.org/10.18637/jss.v007.i02 — Tier 1/2.]*
Equivalent parameter-constancy tests on the ML score: the **supLM** statistic
(Andrews 1993 sup-Wald/LM family, unknown break) and the **Nyblom–Hansen** test of
parameter constancy against a random-walk-coefficient alternative
*[Nyblom 1989, JASA 84(405):223–230, https://doi.org/10.1080/01621459.1989.10478759;
Hansen 1992, J. Policy Modeling 14(4):517–533, https://doi.org/10.1016/0161-8938(92)90019-9
— Tier 1; both cited from standard econometrics, not re-fetched this session — see Open items].*

**Family-wise control.** The full coefficient vector `θ` (goal rate `λ`, home
advantage, dependence `rho`/`tau`, draw-inflation) is tested. Either (a) run a
**joint test on the full `θ` vector** (the generalised fluctuation process is
natively multivariate, giving one joint statistic), or (b) if coefficients are tested
individually, apply **Bonferroni** family-wise correction across the per-coefficient
tests. Report which was used and the family size.

**Action if stationarity is rejected.** A detected break invalidates pooling across
the break and mandates a **regime-localised refit** (fit `θ` only on the post-break
regime, or carry a regime indicator). This is the same action as §4.2; the only change
is that the *detector* is now the GLM/ML-appropriate test, not the OLS CUSUM.

### 4.4 Rating sufficiency — bounded-by-sensitivity with an optional diagnostic

The §0 framing assumes the rating is a *sufficient* strength summary (roster identity
enters only through it). This is **not cleanly testable** as a coefficient-stability
question; downgrade it from "testable" to **bounded-by-sensitivity** (§6), OR run the
concrete diagnostic: **regress out-of-sample scoreline residuals on a
squad-continuity / lineup-change proxy** (e.g. number of starting-XI changes vs. the
team's recent baseline, or minutes-weighted roster turnover). A **significant
coefficient** on the continuity proxy signals that the rating is *not* a sufficient
summary — strength information about freshly-assembled squads is leaking into the
residual that the rating does not carry — and routes the effect to the sensitivity
layer (§6.1) rather than into fitted `θ`.

---

## 5. The market as a roster-current benchmark/anchor — and the caveat

**Claim 5.1 — Bookmaker/exchange odds, de-margined, are a strong, roster-current
probability benchmark.** Štrumbelj shows that probabilities extracted from betting
odds — particularly via Shin's model rather than naïve normalisation — are accurate
match-outcome forecasts and a hard baseline to beat.
*[Štrumbelj 2014, Int. J. Forecasting 30(4):934–943, https://doi.org/10.1016/j.ijforecast.2014.02.008 — Tier 1.]* Title/venue/volume/pages verified (ScienceDirect + scispace). DOI corrected to `10.1016/j.ijforecast.2014.02.008` (the previously cited `...2014.04.005` was wrong).

**Claim 5.2 — Odds-derived forecasts are well-calibrated and can themselves serve
as a forecasting signal.** Wunderlich & Memmert demonstrate that a rating system
built *from* betting-odds forecasts forecasts match outcomes well, evidencing the
informational efficiency and calibration of the odds.
*[Wunderlich & Memmert 2018, PLOS ONE 13(6):e0198668, https://doi.org/10.1371/journal.pone.0198668 — Tier 1.]* Verified (PLOS + PMC5988281).

**Caveat (load-bearing).** The market is a *benchmark and anchor*, not the
ground truth. The forecaster must be scored against **realised match outcomes** with
proper scores (§3) on the out-of-sample stream; agreement with the market is a
*relative* skill check (and a leakage check) but cannot establish calibration on its
own. Groll et al. (Claim 1.5) is the existence proof that a model can beat the odds,
so collapsing the estimand onto "match the market" would forfeit attainable skill and
would also import the market's own miscalibrations (e.g. favourite–longshot bias,
which Štrumbelj's Shin correction exists precisely to remove).

---

## 5b. Leakage controls, point-in-time discipline, and the nested-CV protocol

These are corrections folded in from the audit; they govern *how* §2–§5 are fitted
and scored so that no information from the scored fixture or from the test fold
contaminates the estimate.

### 5b.1 Point-in-time ratings (no rating leakage)

**Rule.** Predict match *t* with the rating `R(t⁻)` built **only** from matches dated
**strictly before** *t*. The rating is updated with match *t*'s result **only after**
the forecast for *t* has been issued and scored. No part of match *t* (its goals, its
result) may enter `R(t⁻)`.

**Purge / embargo at the rating→θ handoff.** At the point where the rating feeds the
theta-fit / scoring, impose a purge+embargo so that **no match contributes to both
`R(t⁻)` and the theta-fit/scoring window for *t***. The embargo length must cover the
rating's effective memory at the join so a match cannot leak through the rating into
the same fold it is scored in.

**Required unit test.** `R(t⁻)` must be **invariant to match *t*'s own score**:
perturb `home_score`/`away_score` of match *t* and assert `R(t⁻)` is unchanged. A
failing test is a point-in-time leak.

### 5b.2 Snapshot isolation (forecast-time-only artifact)

`data/external/team_ratings_2026.json` (the 2026-06-11 Elo snapshot) is a
**FORECAST-TIME-ONLY artifact**: usable **only** for the live WC2026 forecast,
**NEVER** in any historical walk-forward fit or score. The historical Elo series used
for fitting/scoring must be **recomputed in-pipeline from `results.csv`** (point-in-time,
§2.1 of the data-sources note). The 2026-06-11 snapshot is reconciled against the
in-pipeline recompute **as a consistency check only** — log the discrepancy; the
snapshot never substitutes for the recomputed series in any historical fold.

### 5b.3 Nested / embedded walk-forward CV (no tuning on test)

Use a **nested (embedded) walk-forward** design:

- **Inner expanding window** selects all hyperparameters — time-decay half-life `H`
  (§2), the dependence structure (independent vs bivariate Poisson / Dixon–Coles
  `rho`/`tau`), host-inclusion choice, and any market-shrinkage weight (§5b.4) — by
  proper score (Brier / log / RPS).
- **Disjoint, strictly LATER outer window** reports the **final** calibration / skill
  with all hyperparameters **frozen** from the inner selection. The outer fold is never
  touched during selection.

**Report both** the inner CV curve (the selection surface, e.g. proper score vs `H`)
and the **untouched outer-fold scores**. The headline calibration/skill claim is the
outer-fold number; the inner curve is diagnostic only. This is the fix for
tuning-on-test.

### 5b.4 Market-anchor isolation (incremental-skill visibility)

The realised-outcome proper-score evaluation (§3, §5) must be reported **separately**
for **(a)** the **unshrunk structural model** and **(b)** the **market-anchored**
(shrunk-toward-de-margined-odds) model, so that incremental skill *over the market* is
visible and **not double-counted**. The fold on which the anchor / shrinkage weight is
**selected** must be **disjoint** from the fold on which final skill is **reported**
(consistent with §5b.3). Without this split, a model that merely reproduces the market
can appear skilful.

### 5b.5 Sigma / rating uncertainty — prefer Glicko-2 RD, demote the scalar

**Primary path: per-team Glicko-2 Rating Deviation (RD).** The rating's estimation
uncertainty entering any perturbation ensemble should be the **fitted, time-varying
per-team RD** of Glicko-2, **not** a global scalar `σ`. **Drop the scalar `σ` as the
primary path.** If a scalar is mentioned at all, it is a **fallback** that must be
**calibrated empirically** — from the **RD distribution** or from the **out-of-sample
rating-prediction-error dispersion** — **not** from the K-factor heuristic. The legacy
`σ = 40` (and even the derived [25, 60] band) is K-factor-derived and is therefore
demoted to a fallback only; the JSON `rating_volatility_elo` is updated to mark
Glicko-2 RD primary and the scalar band as an empirically-calibrated fallback.

---

## 6. Explicit limits — what this approach does NOT solve

The match-stream calibration validates the *rating→scoreline mapping*. It does
**not** address tournament-specific deviations from that mapping:

1. **Squad cohesion / "team-ness" beyond the rating.** Continuously-updated ratings
   aggregate recent results but need not reflect a freshly-assembled tournament squad's
   chemistry. This is unmodelled; the bias is bounded only insofar as recent
   internationals (qualifiers, Nations League) used the same core squad. **Flag, do not
   silently model.**

2. **Fatigue / congestion and travel.** Tournament fixture density and travel are not
   in the friendly/qualifier population in the same form. SPI conditions on surface,
   travel and rest *for club data* (Tier 2 methodology, Claim 1.6); for an international
   World Cup model these adjustments are largely out-of-distribution and should be
   treated as a sensitivity axis, not a fitted effect.

3. **Knockout psychology / format effects.** Win-or-go-home matches, extra time and
   penalty shoot-outs are a different data-generating process from the group-stage /
   league stream the model is fitted on. Shoot-outs in particular are near-coin-flip and
   should be modelled separately (or flagged as irreducible variance), not pushed through
   the goals-Poisson.

4. **Major roster disruption near the event (key injuries, suspensions).** A
   star-player injury days before kickoff is a strength shock the slow-updating rating
   cannot yet have absorbed. Bound this by a manual rating override / scenario layer and
   flag affected fixtures; it is outside the stationarity claim entirely.

5. **Input non-stationarity from rating-methodology changes.** The Aug-2018 FIFA "SUM"
   switch and any future SPI/Elo recalibration change the *input* distribution; a `θ`
   fitted across such a change may be biased even if the mapping itself is stationary (a
   §4 break in the regressor, not the coefficient). Pin the rating-system version in the
   ReproLog.

**General bounding principle.** Where an effect is out-of-distribution for the match
stream, it is reported as a flagged sensitivity / scenario, never absorbed into the
fitted `θ` — consistent with the no-arbitrary-parameter constraint.

### 6.1 Irreducible residual (DGP shifts no match-stream diagnostic can detect)

Tournament-boundary **data-generating-process shifts** — knockout psychology
(win-or-go-home, extra time, shoot-outs), squad cohesion / "team-ness" of a freshly
assembled tournament squad, fixture-congestion fatigue and travel, and late injuries /
suspensions — are an **irreducible residual** for this approach. They are kept **OUT
of fitted `θ`** and **routed to the sensitivity / scenario layer**. Crucially, **no
match-stream diagnostic can detect them**: the §4 structural-stability tests operate on
the in-sample match-stream coefficients, but these tournament-boundary effects are
out-of-distribution for that stream by construction, so a "no break detected" result on
the match stream is *not* evidence of their absence. The rating-sufficiency diagnostic
(§4.4) can flag squad-continuity leakage where a continuity proxy exists, but the
remaining knockout/fatigue/late-injury components have no match-stream detector and are
bounded only by sensitivity analysis.

---

## Source-tier ledger

| Tier | Definition | Citations here |
|---|---|---|
| 1 | Peer-reviewed literature | Dixon–Coles 1997; Karlis–Ntzoufras 2003; Hvattum–Arntzen 2010; Ley et al. 2019; Groll et al. 2019 (JQAS, method); Kharrat–Boshnakov–McHale 2017; Brier 1950; Epstein 1969; Gneiting–Raftery 2007; Gneiting–Balabdaoui–Raftery 2007; Constantinou–Fenton 2012; Wheatcroft 2021; Brown–Durbin–Evans 1975; Chow 1960; Zeileis–Hornik 2007; Zeileis et al. 2002 (strucchange); Nyblom 1989; Hansen 1992; Štrumbelj 2014; Wunderlich–Memmert 2018 |
| 2 | Official documentation | FiveThirtyEight SPI methodology; eloratings.net; FIFA World Ranking procedures |
| 3 | Professional standards | (none invoked) |
| 4 | Vetted technical forums | (Dixon–Coles blog write-ups noted only to *reject* their numeric constants) |

---

## Open items / unverified

1. **Hvattum & Arntzen 2010 DOI** (`10.1016/j.ijforecast.2009.10.002`) — venue,
   volume(26), issue(3), pages(460–470) verified via RePEc/ScienceDirect listings;
   the DOI string was **inferred** from the journal/volume and not byte-confirmed on
   the Elsevier landing page. Confirm before citing in a manuscript.
2. **Štrumbelj 2014 DOI** — **corrected to `10.1016/j.ijforecast.2014.02.008`**
   (the previously cited `...2014.04.005` was wrong and has been replaced
   everywhere). Title/venue/30(4):934–943 verified; confirm the corrected DOI on the
   Elsevier landing page before manuscript typesetting.
3. **Gneiting & Raftery 2007 JASA DOI** (`10.1198/016214506000001437`) — article
   metadata verified (RePEc, author PDF); DOI is the standard form but **not
   byte-confirmed** on the Taylor & Francis page.
4. **Constantinou & Fenton 2012** — DOI `10.1515/1559-0410.1418` appears in the
   De Gruyter index and RePEc; the publisher page returned HTTP 405 / a host
   redirect, so the landing page was **not byte-fetched**. The **"Article 12"
   designation has been dropped** — it was a RePEc index number, not the publisher's
   article number; cite by DOI only (JQAS 8(1)).
5. **Brier 1950 / Epstein 1969 DOIs** — given in AMS `1520-0493`/`1520-0450`
   legacy form; these are stable AMS DOIs but the bracket/encoding of the suffix
   should be checked against the AMS landing page before final typesetting.
6. **Chow 1960** — cited from standard econometrics knowledge for the
   single-breakpoint test; **not fetched this session.** For an unknown break date,
   prefer Andrews (1993) sup-Wald / Bai–Perron (1998) — **neither pulled here**;
   collect before implementing the §4 break test.
7. **FiveThirtyEight SPI Poisson-mapping detail** — **primary unavailable (site
   wound down under ABC News, 2023)**; the canonical prose methodology article ("How
   Our Club Soccer Predictions Work") now redirects. The GitHub data README confirms
   match-by-match SPI ratings/forecasts but defers the goal-distribution mechanics to
   that article. The Poisson-mapping detail is **asserted from secondary /
   Internet-Archive snapshots — verify before relying.** Source a citable Internet
   Archive snapshot if the methodology page is required.
8. **Groll et al. — two distinct works, now separated.** The **method source** is
   the peer-reviewed JQAS paper, "A hybrid random forest to predict soccer matches in
   international tournaments," doi:`10.1515/jqas-2018-0060` (*verified*; the one to
   cite for the method). **arXiv:1806.03208**, "Prediction of the FIFA World Cup 2018
   — A random forest approach…," is a **SEPARATE companion paper** (applied
   WC-2018 forecast), **not** the preprint of the JQAS article; it is cited as a
   distinct work. arXiv id cited from memory, not re-verified this session.
9. **World Football Elo / FIFA SUM constants** (`K`, `G`, importance coefficients)
   are documentation (Tier 2), not peer-reviewed; treat exact numeric constants as
   version-pinned configuration, never as literature-backed parameters.
10. **Time-decay half-life attribution** — both **~1096 d** and **~500 d** national-team
    half-life figures come from **secondary search summaries** of Ley et al. and the
    women's-WC application; neither is byte-confirmed against the published table.
    Treated as **candidate grid anchors with stated attribution uncertainty only**; `H`
    is CV-selected over [370, 1825] d, not imported (see §2 correction; JSON
    `time_decay_halflife_days.default = null`).
11. **Structural-stability test references** (§4.3) — Zeileis–Hornik 2007
    (doi:`10.1111/j.1467-9574.2007.00371.x`), strucchange (Zeileis et al. 2002,
    doi:`10.18637/jss.v007.i02`), Nyblom 1989 (doi:`10.1080/01621459.1989.10478759`)
    and Hansen 1992 (doi:`10.1016/0161-8938(92)90019-9`): metadata cited from standard
    econometrics; Nyblom/Hansen DOIs **not re-fetched this session** — confirm before
    manuscript use.

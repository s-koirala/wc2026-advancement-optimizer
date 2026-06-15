# Research Note — Wagering Objective and Market Integration

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Author role:** idea / prose (research synthesis; no code or runs produced here)
**Scope:** Methods foundation for extending the Monte-Carlo advancement
forecaster from a *probability-maximising* selector into a *wager-selection /
growth-optimising* engine. The forecaster already produces a reach tensor
`R[s, t, r]`, `r ∈ {R16, QF}` (see
[../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
§6) over a match-stream-calibrated bivariate-Poisson match model
([../methodology/methodology_match-outcome-models_2026-06-15.md](../methodology/methodology_match-outcome-models_2026-06-15.md);
[research_matchstream-calibration_2026-06-15.md](research_matchstream-calibration_2026-06-15.md))
and a verified FIFA-2026 bracket
([research_fifa2026-format-bracket_2026-06-15.md](research_fifa2026-format-bracket_2026-06-15.md)).
This note states *why* the objective changes, *how* to stake, *how* to
de-vig and integrate the FanDuel "to reach round X" props while disturbing the
simulation's dependence as little as possible (KL-minimal raking, with a mandated
before/after dependence check), *how* to condition on already-played matches, and
*how* the multiple-testing machinery already in the project
([../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md))
extends to a wager grid. Every load-bearing claim carries a verified
DOI/identifier and an evidence-tier label per the project's hierarchy
(1 = peer-reviewed; 2 = official docs; 3 = standards; 4 = vetted technical
forums). Tier labels and DOIs for citations **already adopted by the project**
are inherited verbatim from
[../literature/literature_references_2026-06-15.md](../literature/literature_references_2026-06-15.md)
(refs 6–13); new citations introduced here are verified in §10 and the
consolidated table.

---

## 0. Notation and the decision object

- Decimal odds `o_i` on bettable claim `i` (e.g. "Mexico reaches QF"). The net
  payoff per unit staked on a winning bet is `b_i = o_i − 1`.
- **Model probability** `p_i`: the forecaster's marginal/joint reach probability
  for the event underlying claim `i`, read from the reach tensor (a marginal for
  a single-team prop, a co-occurrence frequency for a parlay).
- **De-vigged market probability** `q_i`: the bookmaker's *fair* (margin-removed)
  probability for the same event (§5).
- **Edge** of claim `i`: the divergence between `p_i` and `q_i`. A claim is a
  *candidate positive-EV bet* iff `p_i · o_i > 1`, equivalently `p_i > 1/o_i`
  (raw implied), and is *credible* only to the extent `p_i` is trusted over `q_i`
  (§1, §4).
- The reach tensor supplies not only each `p_i` but the **full joint law** of all
  candidate claims (their pairwise and higher co-occurrence frequencies across
  replicates `s`). This is the object that makes the *simultaneous* staking
  problem (§2–§3) exactly computable rather than approximated.

---

## 1. The bet-selection objective is expected value / edge, not raw probability

The existing optimiser maximises a **joint reach probability** `p̂_C` over 4-team
combinations
([../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
§1, §6). For **wagering** that objective is wrong: the highest-probability
combination is typically the one the market also prices as most likely, sells at
the shortest odds, and therefore offers the *least* edge. The quantity that
governs profit is the relation between the model probability and the **price**.

- **The price embeds a margin (the vig/overround).** Decimal odds imply a raw
  probability `1/o_i`; across the outcomes of a market these sum to `1 + m > 1`,
  where `m` is the overround
  ([../methodology/methodology_market-implied-and-devig_2026-06-15.md](../methodology/methodology_market-implied-and-devig_2026-06-15.md)
  §1). Betting at `o_i` therefore loses money in expectation **even when the
  model and market agree on the true probability**, because the bettor is paid at
  margin-loaded, not fair, odds. A positive expectation requires the model
  probability to exceed the *raw* implied probability by more than the margin
  loading on that leg — i.e. `p_i > 1/o_i`, with the gap to the *de-vigged* `q_i`
  measuring how much of any apparent edge is real signal versus margin. The
  decision variable is thus EV (`p_i · o_i − 1`) relative to a de-vigged
  benchmark, not `p_i` itself.

- **The de-vigged price is a strong forecast, so beating it is hard.** The
  project already adopts the calibration evidence that margin-removed odds are
  high-quality probability forecasts: Shin-de-vigged odds beat naive
  normalisation/regression (Štrumbelj 2014,
  [doi:10.1016/j.ijforecast.2014.02.008](https://doi.org/10.1016/j.ijforecast.2014.02.008)
  — *Tier 1*), and odds-derived ratings match or beat mathematical models
  (Wunderlich & Memmert 2018,
  [doi:10.1371/journal.pone.0198668](https://doi.org/10.1371/journal.pone.0198668)
  — *Tier 1*). The corollary is the wagering thesis: a model edge measured
  against a *liquid, de-vigged* price is the exception, not the rule, and must be
  defended, not assumed.

- **Sharp markets are hard to beat — directly evidenced.** Moskowitz (2021),
  using sports-betting markets precisely because terminal values are exogenous
  and carry no systematic risk, documents cross-sectional anomalies (momentum) in
  betting prices but finds the returns are **a fraction of those in financial
  markets and fail to overcome transaction costs**, so arbitrage does not
  eliminate them — i.e. detectable inefficiencies are not reliably *exploitable*
  net of cost. Moskowitz, T. J. (2021), "Asset pricing and sports betting," *The
  Journal of Finance*, 76(6), 3153–3209,
  [doi:10.1111/jofi.13082](https://doi.org/10.1111/jofi.13082) — *Tier 1*. This is the central caution for the whole wagering extension: the
  bar for a *credible* edge is high, and the EV of a candidate bet must be net of
  the bookmaker margin **and** of the transaction/closing-line cost.

- **Favourite–longshot bias shapes where mispricing is even plausible.** The odds
  bias against longshots (overbet) and for favourites (underbet) is a robust
  empirical regularity; the published evidence attributes it primarily to
  probability *misperception* (prospect-theory) rather than risk-love (Snowberg &
  Wolfers 2010, *Journal of Political Economy*, 118(4), 723–746,
  [doi:10.1086/655844](https://doi.org/10.1086/655844) — *Tier 1*). The project's
  de-vig already encodes this structurally (Shin's insider model and the power
  method both generate the bias endogenously,
  [../methodology/methodology_market-implied-and-devig_2026-06-15.md](../methodology/methodology_market-implied-and-devig_2026-06-15.md)
  §2.2–§2.3). For wagering the implication is directional: a *raw* "edge" on a
  heavy longshot prop is partly the known bias and partly margin, so the de-vig
  must be applied before any EV is computed, and bias-aware (Shin/power), not
  proportional.

**Operational restatement of the objective.** Replace "argmax `p̂_C`" with
"select the wager (or wager portfolio) that maximises expected log-growth
(§2) given the model's joint law and the de-vigged prices, subject to the edge
being credible (§4) and net of margin and cost." Raw probability is demoted to an
*input* to EV, not the maximand.

---

## 2. Kelly and fractional Kelly; the simultaneous (vector) problem under correlated payoffs

### 2.1 Single-bet Kelly

For one bet with win probability `p`, net odds `b = o − 1`, the growth-optimal
stake fraction maximises the expected log of terminal wealth,
`E[log(1 + f·b·𝟙_win − f·𝟙_loss)] = p·log(1 + f b) + (1 − p)·log(1 − f)`, whose
maximiser is the Kelly fraction `f* = (p·b − (1 − p))/b = (p(b+1) − 1)/b`
(equivalently `p − (1−p)/b`). Kelly, J. L. (1956), "A new interpretation of
information rate," *Bell System Technical Journal*, 35(4), 917–926,
[doi:10.1002/j.1538-7305.1956.tb03809.x](https://doi.org/10.1002/j.1538-7305.1956.tb03809.x)
— *Tier 1*. Kelly proves this fraction **maximises the asymptotic exponential
growth rate of capital** and, equivalently here, the per-period expected log
return; `f* ≤ 0` exactly when `p·o ≤ 1` (no positive edge → no bet), which ties
staking back to the EV gate of §1.

### 2.2 Why fractional Kelly under estimation error

Full Kelly is growth-optimal **only when `p` is known exactly**. The project's
**primary staking rule is risk-constrained Kelly with a pre-registered drawdown /
loss tolerance** (§2.3–§2.4, Busseti, Ryu & Boyd 2016); the fractional-Kelly
multiplier `λ` is a **derived knob, not a fiat default** — it is whatever scaling
the pre-registered drawdown statement (or the expected-log-growth criterion
integrated over the strength-draw posterior) implies, and `λ = 0.5`, full Kelly,
and the no-leverage single-best pick are carried only as **bracketing cases** for
the growth-vs-drawdown frontier, never asserted as the operating point. Two
results motivate scaling the stake below full Kelly ("fractional Kelly") at all:

- Full Kelly maximises long-run growth but is **relatively risky in the short
  term and prescribes large, volatile wagers**; fractional Kelly yields a less
  volatile, safer wealth path at the cost of some growth (MacLean, Thorp &
  Ziemba 2010, *Quantitative Finance*, 10(7), 681–687,
  [doi:10.1080/14697688.2010.506108](https://doi.org/10.1080/14697688.2010.506108)
  — *Tier 1*; MacLean, Ziemba & Blazenko 1992, *Management Science*, 38(11),
  1562–1585, [doi:10.1287/mnsc.38.11.1562](https://doi.org/10.1287/mnsc.38.11.1562)
  — *Tier 1*, who formalise the growth-versus-security trade-off and show
  fractional Kelly trades growth for drawdown control).
- Thorp's synthesis treats the practical case directly: when `p` is **estimated**
  (as here — it is a Monte-Carlo statistic under fitted, uncertain strengths),
  over-betting from sampling/parameter error is asymmetrically punished because
  log-utility ruin is severe, so a fraction below 1 is the standard defence.
  Thorp, E. O. (2006), "The Kelly criterion in blackjack, sports betting, and the
  stock market," Ch. 9 in *Handbook of Asset and Liability Management*, Vol. 1,
  North Holland/Elsevier, pp. 385–428, ISBN 978-0-444-50875-1 (no DOI; see
  § Open items) — *Tier 1 (handbook chapter; venue caveat — edited volume, not a
  journal)*.

The fraction `λ` is itself a **tunable that must be justified, not hand-set**
(CLAUDE.md no-magic-number mandate). The project already quantifies the dominant
uncertainty source — **parameter risk** — by re-simulating under
resampled/perturbed strength draws
([../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md)
§4.2). `λ` should therefore be tied to that estimated parameter-uncertainty
distribution (e.g. the Bayesian/`bootstrap`-expected-log-growth criterion: choose
`λ` to maximise expected log-growth *integrated over the strength-draw posterior*
rather than at the point estimate, which automatically shrinks the stake when the
`p̂` are uncertain), or to a drawdown constraint (§2.4). No fixed fraction
(e.g. "half-Kelly") is adopted by fiat.

### 2.3 The simultaneous / vector Kelly problem with correlated outcomes

The wager menu here is **not** one bet but many *simultaneous* claims settling on
the **same tournament** — multiple single props and multiple parlays, all
functions of one reach tensor and therefore **strongly dependent**. The correct
object is the multivariate log-growth maximisation over a stake vector
`f = (f_1, …, f_K)`:

    maximise_f   E_s[ log( 1 + Σ_i f_i · g_i(s) ) ]
    subject to   f_i ≥ 0  (no shorting books),
                 1 + Σ_i f_i · g_i(s) > 0  for every replicate s  (per-replicate solvency),
                 Σ_i f_i ≤ L                (explicit, separate total-exposure cap),

where `g_i(s)` is the **realised net return per unit on claim `i` in replicate
`s`** — `g_i(s) = b_i` if claim `i` wins in replicate `s`, else `g_i(s) = −1` —
and the expectation is the **empirical average over the reach-tensor replicates**.

**On the feasibility constraint (corrected).** The earlier `Σ_i f_i ≤ 1` is **not**
the right solvency condition. The condition that the bankroll stays positive in
every state is the **per-replicate solvency** `1 + Σ_i f_i·g_i(s) > 0 for all s`,
which the **`log` objective enforces automatically** (it is `−∞` at any `f` that
drives the argument to `0` in some realised replicate), so it never needs to be
imposed by hand as `Σ_i f_i ≤ 1`. The genuine reasons to bound `Σ_i f_i` are
**operational, not solvency** — a stated maximum-exposure / liquidity / venue cap —
and that belongs as a **separate, explicit cap** `Σ_i f_i ≤ L` whose `L` is set
operationally (and logged), distinct from the growth objective. Critically,
`Σ_i f_i ≤ 1` is also **wrong for mutually-exclusive sub-menus**: when the claims
in a sub-menu partition the sample space (the horse-race / back-the-field case,
§ below), at most one pays out per replicate, so staking fractions can **safely
sum to more than 1** — the Smoczynski–Tomkins (2010) / Whelan (2025) closed-form
multi-outcome solution gives the correct allocation there and is **not** subject to
a unit-sum cap. Imposing `Σ_i f_i ≤ 1` on such a sub-menu would needlessly
under-stake; the per-replicate solvency constraint already guarantees no
single-state ruin.
Because all `g_i(s)` are read from the *same* simulated tournaments, the
expectation **already embeds the exact joint payoff covariance** (within-group
slot competition, same-quadrant QF exclusivity, shared sub-tree paths — the
dependencies catalogued in
[../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
§4). No separate correlation model is needed: the reach tensor *is* the joint
distribution, so the objective is evaluated by averaging over its rows.

- This is exactly the **generalisation of Kelly staking to many simultaneous
  events**: Whitrow (2007) formulates the multi-bet log-utility allocation,
  proves it is the right generalisation, and gives stochastic-gradient and
  simplex algorithms for it. Whitrow, C. (2007), *Journal of the Royal
  Statistical Society: Series C (Applied Statistics)*, 56(5), 607–623,
  [doi:10.1111/j.1467-9876.2007.00594.x](https://doi.org/10.1111/j.1467-9876.2007.00594.x)
  — *Tier 1*.
- **The problem is concave**, hence has a unique global optimum and is solvable by
  off-the-shelf convex optimisation: `log(1 + Σ_i f_i g_i(s))` is concave in `f`
  for each fixed `s` (composition of `log` with an affine map), and a
  nonnegative-weighted average (over replicates) of concave functions is concave;
  the constraints are a simplex. This is the **sample/empirical form of
  risk-constrained Kelly** of Busseti, Ryu & Boyd (2016), who pose Kelly with a
  general outcome distribution as a convex program, add a **drawdown-probability
  constraint** that remains convex, and show the resulting bets dominate
  fractional Kelly at matched drawdown risk. Busseti, E., Ryu, E. K. & Boyd, S.
  (2016), *The Journal of Investing*, 25(3), 118–134,
  [doi:10.3905/joi.2016.25.3.118](https://doi.org/10.3905/joi.2016.25.3.118) —
  *Tier 1 (journal; preprint [arXiv:1603.06183](https://arxiv.org/abs/1603.06183))*.
  Their drawdown constraint is the principled, *single-parameter* alternative to
  an arbitrary `λ` (§2.2, §2.4): the risk-aversion knob has an explicit drawdown
  interpretation, so it can be set to a *stated tolerance* rather than guessed.
- **Mutual exclusivity / horse-race structure.** Where a sub-menu of claims is
  mutually exclusive (e.g. "exactly `X` of a fixed set reach R16" partitions the
  sample space; or back-the-field allocations), the closed-form multi-outcome
  Kelly solution of Smoczynski & Tomkins (2010) applies — it gives the explicit
  KKT solution and the inclusion rule (a claim enters the optimal set only if its
  expected revenue rate exceeds the fraction of unallocated wealth). Smoczynski,
  P. & Tomkins, D. (2010), "An explicit solution to the problem of optimizing the
  allocations of a bettor's wealth when wagering on horse races," *The Mathematical
  Scientist*, 35(1), 10–17 — *Tier 1 (caveat — small/low-circulation venue; the
  derivation is standard KKT and is independently reproducible, so treat the
  **method** as Tier 1 with a venue caveat, mirroring the project's handling of
  Clarke et al. 2017 in
  [../literature/literature_references_2026-06-15.md](../literature/literature_references_2026-06-15.md)
  ref 7)*. **DOI: none located (§ Open items).** For a **DOI-bearing anchor of the
  same mutually-exclusive-outcome (horse-race) Kelly result**, see Whelan, K.
  (2025), "On optimal betting strategies with multiple mutually exclusive
  outcomes," *Bulletin of Economic Research*,
  [doi:10.1111/boer.12474](https://doi.org/10.1111/boer.12474) — *Tier 1*; this
  re-derives the closed-form multi-outcome allocation, so the result is citable
  with a resolving DOI while Smoczynski & Tomkins (2010) is retained for priority.

### 2.4 Settlement-loss control of full vs fractional Kelly

Full Kelly avoids single-state ruin on a simultaneous round whenever the
**per-replicate solvency** `1 + Σ_i f_i·g_i(s) > 0` holds (§2.3) — the `log`
objective guarantees this; it does **not** require the discarded `Σ_i f_i ≤ 1`
condition — but its **realised settlement loss can still be large and its
short-horizon variance high** (MacLean, Thorp & Ziemba 2010; MacLean, Ziemba &
Blazenko 1992, both above).

**Horizon note (single settlement, not repeated play).** These wagers settle on
**one tournament** — a **single settlement event**, not a repeated-play sequence.
The honest risk object is therefore the **settlement bankroll-loss distribution**
of `Σ_i f_i·g_i(s)` across replicates: report its **VaR / expected-shortfall and
`P(loss > threshold)`**, *not* a multi-period "ruin probability" or "max-drawdown,"
which presuppose a sequence of independent settlements the project does not have
(see §10/§14 risk-metric note). Multi-period ruin/drawdown language is reserved for
an **explicit repeated-play assumption** and must be labelled as such. Two governed
ways to control the settlement-loss tail, both avoiding a magic fraction:

1. **Risk-constrained Kelly (preferred — the project's PRIMARY staking rule):**
   impose the Busseti–Ryu–Boyd convex loss-/drawdown-probability constraint with
   the tolerance set from a **pre-registered** decision-loss / acceptable-loss
   statement (here read as a constraint on the single-settlement loss
   distribution), consistent with the project's pre-registration mandate
   ([../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md)
   §2(i)). The fractional-Kelly `λ` it induces is a **derived** output, not a set
   number.
2. **Parameter-aware fractional Kelly (derived view):** scale by `λ` chosen to
   maximise expected log-growth under the strength-draw posterior (§2.2). The two
   coincide in spirit; (1) is primary because its single knob maps to an explicit
   stated loss tolerance. `λ = 0.5`, full Kelly, and the single-best pick are
   reported only as **bracketing cases** of the loss-vs-growth frontier — no numeric
   `λ` is asserted by fiat (no-magic-number mandate).

---

## 3. Single pick vs spread vs hedge is the *solution* of the simultaneous Kelly portfolio

"Bet one combination" vs "spread across several" vs "hedge an exposure" are **not
heuristics to choose between** — they are different regions of the optimum `f*`
of the §2.3 program. Solve the concave problem once over the full candidate menu;
the optimiser returns a single pick when one claim dominates and a spread when
several carry independent positive edge.

- **When diversification helps:** if candidate bets have positive edge and their
  payoffs are **weakly or negatively dependent**, the log-growth objective rewards
  spreading because diversification reduces the variance of `Σ_i f_i g_i(s)`
  without proportionally reducing its mean — the standard concavity/Jensen
  argument, and exactly the multi-event benefit Whitrow (2007,
  [doi:10.1111/j.1467-9876.2007.00594.x](https://doi.org/10.1111/j.1467-9876.2007.00594.x))
  formalises. Independent positive-edge bets → the optimum allocates to several.
- **When a "spread" is illusory (dilution):** parlays that **share a team or a
  bracket sub-tree** are strongly *positively* dependent (they tend to win and
  lose together), so adding them is not diversification — it is **concentration**
  of the same exposure under another name. The §2.3 objective sees this through
  the co-occurrence frequencies and will *not* reward it; it may even reduce a
  shared-leg position. This is the formal reason a naive "spread your picks"
  rule misfires for same-team combinations, and why the **joint law (not the
  marginals) must drive the allocation**.
- **Hedging** is the same machinery with the constraint that some `g_i(s)` are
  negatively related to an existing position; the optimum trades expected growth
  for variance reduction only to the extent the concave objective dictates.

The deliverable is therefore **one optimisation**, not a taxonomy decision: report
`f*` and read off whether it concentrated or spread. The structural dependence
that the reach tensor encodes (notably same-quadrant QF exclusivity, a structural
zero for quadrant-invariant teams,
[../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
§4) is what makes this non-trivial and what a marginals-only staking rule would
get wrong.

---

## 4. Where the edge is: sharp books price single props; correlation is the soft target

**Argument (reasoned; see flag below).** Liquid single props ("Team A to reach
the Round of 16") sit in deep, heavily-traded markets that the efficiency
evidence of §1 (Štrumbelj 2014; Wunderlich & Memmert 2018; Moskowitz 2021) says
are well-calibrated and hard to beat after margin and cost. A structural model's
durable advantage is therefore **least** credible on a single liquid marginal and
**most** credible on the **joint/dependence structure** — multi-team parlays and
same-game-parlay (SGP) style combinations — because:

1. The forecaster's comparative advantage *is* dependence: it plays internally
   consistent tournaments, so its co-occurrence frequencies encode within-group
   competition, same-quadrant exclusivity, and shared-path correlation that **no
   single-prop price contains** (a prop prices a marginal, by construction;
   [../methodology/methodology_market-implied-and-devig_2026-06-15.md](../methodology/methodology_market-implied-and-devig_2026-06-15.md)
   §4 "Why props alone are insufficient").
2. If a book builds a parlay/SGP price by combining marginals under an **assumed**
   correlation (or under independence), and the model's *simulated* correlation
   differs, the discrepancy is a model-vs-market edge **on the joint**, even when
   each leg's marginal matches the market. Hence: **bet the joint, not the
   marginals** — buy the combination whose *co-occurrence* the book misprices,
   not the legs the book prices well. **But an edge exists only against a price the
   book actually quotes.** A model-vs-market edge on the joint is defined **only
   where a real SGP / parlay price `o_w` exists** for that combination. **Where the
   book quotes no joint price, the model joint probability is INFORMATION ONLY** —
   it is *not* turned into an edge by comparing it to a **synthetic independent-leg
   product** `∏_i (1/o_i)`, because that product assumes leg independence the
   correlated legs violate and **manufactures a spurious edge whose sign is not
   established** (on positively-correlated legs the true joint exceeds the
   independence product, so the "edge" can be an artefact of the wrong benchmark).
   Restrict actionable correlation bets to combinations with a genuine quoted joint
   price; otherwise report `p_w` for information and stop.

**Evidence status — FLAGGED AS REASONED, NOT CITED.** A targeted search found
**no peer-reviewed study establishing exploitable parlay/SGP correlation
mispricing in favour of the bettor.** What exists:
- The closest peer-reviewed anchor is Moskowitz (2021,
  [doi:10.1111/jofi.13082](https://doi.org/10.1111/jofi.13082) — *Tier 1*), which
  supports *general* small, cost-bound inefficiencies but does **not** study
  parlay-correlation edge.
- Industry/practitioner sources (Wizard of Odds; OpticOdds; sportsbook patents on
  "correlated proposition bet analysis") explicitly argue the **opposite**
  direction for the bettor: correlated legs are where the **book** holds the most
  pricing information and the largest hold, and SGP house edges run several times
  the single-bet hold. These are **Tier 4 at best (commercial blogs/patents),
  not evidence of bettor edge**, and are cited only to document that the
  practitioner consensus *cautions against* assuming free correlation edge.

**Net position for the project.** The "edge lives in correlation" thesis is the
*motivation* to wager the joint (it is where the model can in principle diverge
from a marginals-built book price), but it is **not** an empirically established
profit source and must be **validated out-of-sample on realised tournaments**
before any capital is committed — i.e. routed through the realised-outcome
backtest and the White/Hansen gate of §8, never asserted. Treat §4 as a
*hypothesis to test*, consistent with the project's hypothesis-register
discipline.

---

## 5. De-vigging multi-outcome / advancement props (nested rounds)

Each FanDuel "to reach round X" prop is a **two-outcome (YES/NO) market** per
team; de-vigging proceeds on that two-leg book exactly as in
[../methodology/methodology_market-implied-and-devig_2026-06-15.md](../methodology/methodology_market-implied-and-devig_2026-06-15.md)
§2 (proportional baseline; **power method** Clarke, Kovalchik & Ingram 2017,
[doi:10.11648/j.ajss.20170506.12](https://doi.org/10.11648/j.ajss.20170506.12) —
*Tier 1, venue caveat*; **Shin, H. S. (1993)**, "Measuring the incidence of
insider trading in a market for state-contingent claims," *The Economic Journal*,
103(420), 1141–1153, [doi:10.2307/2234240](https://doi.org/10.2307/2234240) —
*Tier 1*), with the
de-vig map **selected by holdout calibration**, not assumed (ibid. §2.4). New
structure specific to advancement props:

- **Per-team YES/NO overround removal.** For team `t` and round `r`, raw
  `q^raw_{t,r} = 1/o^YES_{t,r}` and `1 − ` (from the NO side / its own price);
  remove the two-leg margin to get a coherent `q_{t,r} = P(t reaches r)`. The
  de-vig parameter (τ for power, z for Shin) is solved per YES/NO book by the
  normalisation constraint — a fitted quantity, not a number.
- **Nested-round monotonicity (the new coherence constraint) — restricted to
  rounds with a real market.** Reaching the QF *implies* reaching the R16, so the
  fair marginals must satisfy `q_{t,QF} ≤ q_{t,R16}` (and, where deeper-round props
  exist, `… ≤ q_{t,SF} ≤ … ≤ q_{t,Final}` in the obvious order) for every team.
  Independent per-round de-vigging does **not** guarantee this (prices are set in
  separate books and may invert after margin removal). **Market-gap caveat (must be
  honoured): there is no clean reach-R32 / qualify-from-group market.** The only
  group-stage market is **win-group**, which is *not* an advancement event (it is a
  rank-within-group bet, satisfied by neither a necessary nor a sufficient relation
  to "reach R32"), and the next available reach market is **reach-R16**. **Do not
  splice an R32 node into the chain and do not use win-group as an R32 proxy** —
  both manufacture a target the book does not price. Concretely:
  - The reach tensor itself carries only `r ∈ {R16, QF}`
    ([../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
    §6), so the operative isotonic chain is **R16 ← QF** (extend to SF ← Final only
    if those props and tensor rounds are added); **R32 is dropped from the
    monotonicity chain entirely**.
  - **Isotonic projection (over market-bearing rounds only).** Project the
    de-vigged vector restricted to the rounds that **have a credible market target**
    — here `(q_{t,R16}, q_{t,QF})` — onto the monotone-nonincreasing cone
    (pool-adjacent-violators / isotonic regression) so the nested constraint holds
    with minimal `L2` (or KL) adjustment. This is the order-restricted analogue of
    the marginal-coherence the project already imposes when summing a market to 1,
    and it has the same *constraint-solved-not-assumed* character. Rounds with **no**
    market (R32, and any group-stage advancement) are **left out of the projection**
    and stay **model-only marginals**, flagged as such — they are never given a
    de-vigged target, never raked (item below), and never wagered against a price.
  - Equivalently, treat the **market-bearing** nested marginals as the **margins of
    a survival function over elimination round** and de-vig the *increments*
    `P(eliminated exactly at r) = q_{t,r} − q_{t,next(r)} ≥ 0` over those rounds as a
    single multi-outcome market summing to 1, which builds monotonicity in by
    construction (the increments are nonnegative and sum to 1). This is the cleaner
    formulation only if the book offers an "eliminated in round r" / "stage of
    elimination" market directly; absent an R32/group leg, the survival increments
    are anchored only at the rounds that are actually priced.
- **Assumptions to validate (per §5 of the de-vig doc).** Thin-prop calibration
  is **not** inherited from the 1X2 evidence: a reach prop is used as a *primary*
  marginal only if liquid and if it passes its own reliability-diagram holdout;
  otherwise it is demoted to anchor/validation. The monotonicity projection is a
  *coherence* fix, not a calibration fix — it does not rescue an mis-calibrated
  prop, it only removes internal contradiction across rounds.

---

## 6. Market–model integration: match the market's marginals, disturb the simulation's dependence as little as possible

Two distinct operations, kept separate:

### 6.1 Combining a model marginal and a market marginal into one number (pooling)

Where both the simulation and a (calibrated, liquid) prop give a marginal
`P(t reaches r)`, combine them by an **opinion pool**:

- **Linear opinion pool (LinOP):** `p̄ = w·p_model + (1−w)·q_market` — the
  weighted arithmetic mean; preserves the support and is the most robust default
  (Stone, M. (1961), "The opinion pool," *The Annals of Mathematical Statistics*,
  32(4), 1339–1342,
  [doi:10.1214/aoms/1177704873](https://doi.org/10.1214/aoms/1177704873) —
  *Tier 1*).
- **Logarithmic opinion pool (LogOP):** `p̄ ∝ p_model^w · q_market^{1−w}` — the
  weighted geometric mean (normalised); externally Bayesian and unimodal-
  preserving, sharper than LinOP. Both pools and their axiomatic trade-offs are
  catalogued in the canonical survey Genest & Zidek (1986), *Statistical
  Science*, 1(1), 114–135,
  [doi:10.1214/ss/1177013825](https://doi.org/10.1214/ss/1177013825) — *Tier 1*.
- **Weight selection — no magic weight.** `w` is chosen by **calibration on a
  time-ordered holdout** (minimise out-of-sample log-loss/Brier of the pooled
  forecast against realised reach outcomes), the same walk-forward discipline the
  project uses to pick the de-vig map
  ([../methodology/methodology_market-implied-and-devig_2026-06-15.md](../methodology/methodology_market-implied-and-devig_2026-06-15.md)
  §2.4) and the match model
  ([../methodology/methodology_match-outcome-models_2026-06-15.md](../methodology/methodology_match-outcome-models_2026-06-15.md)
  §6). **Precision / inverse-variance weighting** (`w ∝ 1/σ²_model`,
  `1−w ∝ 1/σ²_market`) is the principled prior when each source's forecast
  variance is estimable (model variance from the parameter-draw posterior of
  [../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md)
  §4.2; market variance from price dispersion across books/time) and reduces to
  the calibration-optimal `w` under Gaussian-ish errors. Document the chosen
  rule and its holdout score.

### 6.2 Making the *simulation's* marginals match the market while disturbing its dependence as little as possible

This is the crux. Pooling (§6.1) fixes individual marginals but, applied
independently per team, would **break the joint law** the reach tensor exists to
provide. To move the simulation's marginals onto the market (or pooled) targets
**with the least possible distortion of the simulated dependence**, **reweight the
reach-tensor replicates** rather than editing marginals directly. Note up front
(detailed in assumption 4 below): reweighting preserves the joint **support**
exactly and is the **KL-minimal** marginal adjustment, but it does **not** hold the
copula fixed — moving the marginals does move dependence, so "preserve the
dependence" is a *minimisation*, not a guarantee, and is checked by a before/after
diagnostic.

- **Importance / raking weights on replicates.** Assign each replicate `s` a
  weight `ω_s ≥ 0` (initially `1/N`) and choose `{ω_s}` so the **weighted**
  marginal reach frequencies hit the targets,
  `Σ_s ω_s · R[s,t,r] = target_{t,r}` for the constrained `(t,r)` set, while
  every other functional of the tensor (all co-occurrences, hence the entire
  dependence structure) is **carried by the same weighted empirical measure**.
  **Constrain only `(t,r)` pairs that have a credible, calibration-passing market
  target.** A round with no market (R32 / group-stage advancement, per §5) and a
  prop that fails its reliability holdout (§5) contribute **no** raking constraint;
  their marginals stay **model-only** and ride along under whatever weights the
  *market-bearing* constraints induce — they are reported as model-only and are
  never themselves devigged or wagered against a price. Raking the tensor on a
  fabricated target (e.g. a win-group-derived pseudo-R32 marginal) is forbidden:
  it would tilt the whole joint to satisfy a constraint the market never set.
  Because reweighting acts on whole tournaments, it cannot introduce any
  joint configuration the simulation did not produce, nor destroy the
  correlations among teams within a replicate — it only re-balances *how often*
  each already-consistent tournament counts.
- **Algorithm: iterative proportional fitting / raking.** Fitting nonnegative
  weights to match a set of marginal constraints is exactly the **IPF / raking**
  problem (Deming & Stephan 1940, *The Annals of Mathematical Statistics*, 11(4),
  427–444, [doi:10.1214/aoms/1177731829](https://doi.org/10.1214/aoms/1177731829)
  — *Tier 1*). When the constraints are consistent, IPF converges to the **unique
  weighting that is closest to the uniform `1/N` in Kullback–Leibler / I-
  divergence** — i.e. it is the **minimum-information (I-projection)** adjustment,
  the *least*-distorting way to hit the marginals (Csiszár 1975, *The Annals of
  Probability*, 3(1), 146–158,
  [doi:10.1214/aop/1176996454](https://doi.org/10.1214/aop/1176996454) —
  *Tier 1*, who establishes the I-projection geometry and IPF's convergence as
  alternating I-projections). KL-minimality is the precise (and *only*) sense in
  which dependence is "preserved": among all reweightings matching the targets, IPF
  changes the joint law as little as possible **in KL** — it does **not** leave the
  copula invariant (assumption 4), so the dependence among the wagered legs can
  still shift and must be diagnosed before/after.
- **Exponential-tilt / max-entropy equivalent.** The same solution is the
  maximum-entropy (minimum-relative-entropy) exponential reweighting
  `ω_s ∝ exp(Σ_{(t,r)} γ_{t,r} R[s,t,r])` with multipliers `γ` solved to satisfy
  the marginal constraints — convex dual of the I-projection, and numerically
  interchangeable with IPF. This is the cleanest statement that the reweight is a
  *tilt* of the simulated measure, not a re-specification of it.

**Stated assumptions (must hold / be checked).**
1. **Support / overlap.** The targets must lie inside the convex hull of the
   simulated marginals (the simulation must actually *produce* tournaments
   consistent with the targets); if a target marginal exceeds what any reweighting
   of the existing replicates can reach (e.g. the market implies a reach
   probability the model essentially never realises), IPF has **no feasible
   solution** and the discrepancy is a *model-vs-market conflict to investigate*,
   not to paper over. Check feasibility before reweighting.
2. **Constraint consistency & monotonicity.** The target marginals fed to IPF must
   themselves be coherent — in particular they must satisfy the nested-round
   monotonicity of §5 (else the constraints are mutually contradictory and IPF
   will not converge to a proper measure). Apply the §5 isotonic projection to the
   targets *first*.
3. **Effective sample size.** Reweighting reduces ESS (`(Σω_s)² / Σω_s²`); a heavy
   tilt concentrates weight on few replicates and inflates the Monte-Carlo
   variance of every downstream `p̂` and of the staking solution. Report ESS after
   reweighting and, if it collapses, **increase `N`** (the project already sizes
   `N` against resolution needs,
   [../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md)
   §2) rather than accept a degenerate weighting.
4. **What raking does and does *not* preserve (corrected).** Reweighting whole
   replicates preserves the joint **support** exactly — it can introduce no team
   configuration the simulation never produced, and delete none — and it is the
   **KL-minimal (I-projection)** marginal adjustment, i.e. the least-divergent
   reweighting that hits the targets (Csiszár 1975). It does **not**, however, hold
   the **copula fixed**: changing the marginal constraints reweights the joint cells
   (each replicate's mass moves), which **can shift the dependence — pairwise
   co-occurrence, conditional probabilities, and especially joint tails** — even
   though the support is unchanged. The earlier framing "preserves the copula /
   dependence-preserving" **overstated** this and is withdrawn. The honest statement
   is: raking defers to the market on the margins and changes the joint law **as
   little as possible in KL**, but a non-trivial tilt *does* move dependence, so the
   "trust the model's correlation" assumption must be **verified, not assumed**.
   **Required dependence diagnostic (before/after, mandatory alongside the ESS
   check of assumption 3):** for every leg-pair that enters a wagered parlay,
   compute the pairwise **co-occurrence frequency and the log odds-ratio** under the
   uniform `1/N` measure and under the raked weights, and report the shift; a
   material change in the wagered legs' dependence flags that the raking has
   distorted the very joint structure §3–§4 stake on, and the wager must be
   re-examined (or the marginal conflict that forced the heavy tilt investigated)
   rather than traded through.

This makes the integration a **measure-reweighting**, fully consistent with the
existing reach-tensor machinery (the bootstrap of
[../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md)
§3 resamples rows; raking *weights* the same rows), and it perturbs the dependence
that §3–§4 require for correct staking **as little as KL permits** — with the
before/after dependence diagnostic (assumption 4) standing as the gate that the
residual perturbation on the wagered legs is tolerable.

---

## 7. Conditioning the Monte-Carlo bracket on already-played matches

By 2026-06-15 (and through the tournament) some matches are decided. The
simulation conditions on them by **fixing realised outcomes and simulating only
the remainder** — a direct restriction of the per-replicate pipeline of
[../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
§3:

- **Fix completed results.** For every played match, set its score line (or at
  least its points outcome and, where needed for tie-breaks, its goal
  difference/goals) to the realised value instead of drawing it. Each replicate
  then samples only the *unplayed* matches. The reach tensor `R[s,t,r]` becomes
  the **conditional** advancement law given results-to-date; all of §1–§6 operate
  on this conditional tensor unchanged.
- **Subtleties (small but real):**
  1. **Partially-determined group standings.** Group tables are updated with
     played points; remaining group matches are simulated and *added* to the fixed
     partial standings before the FIFA tie-break ladder is applied
     (points → GD → goals → …,
     [../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
     §3.1). A team can be *already qualified* or *already eliminated* by
     arithmetic; such teams' group-stage reach indicators are then **degenerate
     (0 or 1) in every replicate**, which correctly collapses their marginal and
     tightens the joint.
  2. **Third-place / Annex-C routing becomes more determined.** As groups finalise,
     the set of qualifying third-placed teams and the combinatorial R32 routing
     (the source of the quadrant *variability* flagged in
     [../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md](../methodology/methodology_montecarlo-bracket-sim_2026-06-15.md)
     §4) narrows; some same-quadrant pairs that were "scenario-dependent small
     positive" can **become structural zeros** (or determinate) once routing is
     fixed. The structural-feasibility pre-check must therefore be **recomputed on
     the conditional bracket**, not reused from the pre-tournament state.
  3. **Knockout fixtures may be fully pinned.** Once R32 pairings are set, the
     bracket wiring is no longer probabilistic for those slots; only match
     outcomes are simulated.
  4. **Ratings/strengths updated through played matches — single-use, no
     double-counting.** A played match carries information in exactly **one**
     channel and must not be counted twice. The earlier phrasing risked a
     **double-use error**: using each played result *once* to refit the strengths
     *and again* as a fixed conditioning outcome while *also* re-fixing/re-drawing
     those fixtures would inject the same data into the variance reduction twice and
     spuriously over-tighten the conditional law. The coherent scheme is:
     - **Posterior update (the one channel).** Treat the played results as the
       observation that updates the strength **posterior** — a Bayesian
       filtering/sequential update of the match-stream-calibrated strengths through
       the last played match (the natural recursive form of the existing
       parameter-draw machinery,
       [../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md)
       §4.2). All the information in played matches enters **here**.
     - **Fixtures are then held, not re-randomised.** Conditional on that posterior,
       the played fixtures are **fixed to their realised outcomes** (bullet 1) and
       are **not independently re-fixed and re-simulated** on the same data; only the
       **unplayed** matches are drawn, using strengths sampled from the updated
       posterior. The variance reduction comes from the **sharpened posterior**, not
       from separately fixing-and-refitting the already-played games — those two
       would be the same evidence applied twice.
     - **Over-tightening check (required).** Because mis-handling here manufactures
       false confidence, verify that the **conditional marginals are not
       over-tightened**: compare the conditional reach marginals/credible intervals
       against (i) a refit-only variant (posterior update, no outcome-fixing beyond
       what arithmetic forces) and (ii) the pre-update conditional; an implausible
       collapse of the intervals flags double-counting and must be reconciled before
       any EV/`f*` is read off the tensor.
     - **No look-ahead.** All of the above respects the **no-look-ahead rule** (only
       information available at the conditioning timestamp; documented snapshot) per
       [../../rules/quant-project.md](../../rules/quant-project.md) and the de-vig
       snapshot discipline
       ([../methodology/methodology_market-implied-and-devig_2026-06-15.md](../methodology/methodology_market-implied-and-devig_2026-06-15.md)
       §5). Updating the posterior on played results is *conditioning*, not leakage,
       provided the cut-off is the present and is logged.
- **Reproducibility.** The conditioning set (which matches are fixed, at what
  snapshot) is part of the run state and must be recorded in the ReproLog
  alongside seed/strength-hash/bracket-map (CLAUDE.md), so a conditional reach
  tensor is reconstructable.

This conditioning is mechanically simple; the only care points are (2) — recompute
structural feasibility — and (4) — update the strength **posterior** on played
results without crossing the information cut-off and **without double-using** those
results (no separate fix-and-refit on the same games), with the over-tightening
check confirming the conditional law is not spuriously sharpened.

---

## 8. Selection bias over the (X, Y) wager grid

Generalising from one 4-team combination to a **grid over (X teams reach R16,
Y reach QF)** and over team-sets multiplies the number of evaluated wagers, which
**inflates the winner's curse / data-snooping risk** the project already treats.
Two regimes, kept distinct exactly as in
[../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md](../methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md):

- **(a) Within-model selection across the grid (no realised outcome).** Scanning
  many `(X, Y, team-set)` wagers and taking the best **EV** is a max-of-many over
  *estimated, strongly-dependent* statistics (all share the reach tensor and the
  fitted strengths). This is governed by the project's existing controls — **not**
  by White/Hansen, because there is no out-of-sample loss inside the simulation
  (ibid. §5):
  - the **dependence-aware max-statistic** (bootstrap distribution of the maximum
    EV over the candidate grid) as the primary multiplicity adjustment, with
    Šidák/Bonferroni only as conservative bounds (ibid. §2(ii));
  - the **mandatory train/solve split** to expose the parameter-driven inflation
    that dominates (ibid. §4.2), now applied to the **EV/`f*` of the selected
    wager**, not just a reach probability. This split is **required, not
    optional**: (i) **solve** `f*` (and select the wager/`(X,Y,team-set)`) on **one
    replicate block under one strength draw**; (ii) **freeze** that `f*`; (iii)
    **evaluate** its realised log-growth / EV on a **disjoint replicate block** *and*
    under **independently resampled strengths** (a fresh posterior draw), never on
    the block or draw it was fit to; (iv) **report the in-sample-minus-held-out
    log-growth gap** as the explicit measure of **staking selection-inflation**. A
    large gap means the apparent edge and the stake size are artefacts of fitting to
    one realisation and must be discounted accordingly;
  - report the within-grid runner-up set within Monte-Carlo + parameter error,
    never a spuriously precise single optimal wager.
  The novelty for wagering: the maximand is **EV and the staking solution `f*`**,
  so the held-out re-evaluation must recompute **both** the EV **and** the whole
  `f*` on the disjoint block / resampled strengths — both the edge and the optimal
  stake are selection-inflated, and the log-growth gap quantifies that inflation
  directly.
- **(b) Realised-outcome backtest of the selected wager rule (the only place
  White/Hansen/Ledoit–Wolf apply).** When the *output* — the chosen-wager rule
  (including §4's "bet the correlated joint" thesis) — is run across **historical
  tournaments** and scored on **realised P&L / log-growth**, a genuine
  forecast-vs-realised loss series exists, and the project's registered
  data-snooping gate applies to the **strategy family** scanned over the grid:
  - **White (2000) Reality Check** for family-wise control over many candidate
    rules vs a benchmark (e.g. flat-stake favourites, or not betting). White, H.
    (2000), *Econometrica*, 68(5), 1097–1126,
    [doi:10.1111/1468-0262.00152](https://doi.org/10.1111/1468-0262.00152) —
    *Tier 1*.
  - **Hansen (2005) SPA** — the studentised, more powerful refinement and the
    **project's registered correction over the strategy family** — applied to the
    realised-P&L backtest of the grid of wager rules. Hansen, P. R. (2005),
    *Journal of Business & Economic Statistics*, 23(4), 365–380,
    [doi:10.1198/073500105000000063](https://doi.org/10.1198/073500105000000063)
    — *Tier 1*.
  - **Ledoit & Wolf (2008)** studentised time-series bootstrap for **pairwise**
    comparison of two realised strategy P&L/Sharpe series. Ledoit, O. & Wolf, M.
    (2008), *Journal of Empirical Finance*, 15(5), 850–859,
    [doi:10.1016/j.jempfin.2008.03.002](https://doi.org/10.1016/j.jempfin.2008.03.002)
    — *Tier 1*.
  - Report a **bootstrap CI on the strategy's Sharpe** (single-strategy:
    Opdyke 2007 / Lo 2002; pairwise: Ledoit–Wolf 2008) per
    [../../rules/quant-project.md](../../rules/quant-project.md); the
    multiple-testing family is registered via the project's `multipletest-gate`
    machinery so the (X, Y, team-set) scan is logged and corrected, not silently
    mined.
  - **Critical caveat specific to §4:** the "edge lives in correlation" claim is
    exactly the kind of attractive, heavily-searched hypothesis that the
    winner's-curse punishes; it must clear the **SPA gate on realised
    tournament P&L net of margin and transaction/closing-line cost** (the cost bar
    Moskowitz 2021 shows is decisive) before adoption.

**The §8(b) gate is the SOLE validation of the §4 correlation-edge thesis — and it
is currently NOT RUNNABLE.** The White (2000) / Hansen (2005) SPA realised-P&L gate
requires a **historical archive of advancement-prop (and parlay/SGP) odds across
many tournaments** to form the forecast-vs-realised loss series. **No such archive
is in hand.** What exists is a **single-tournament, partial, Tier-4 media odds
board** for the current World Cup only — one cross-section, not a multi-tournament
panel, and not a vetted data-vendor feed. With one tournament and partial coverage
there is **no out-of-sample family to test**: the SPA/Reality-Check statistic is
undefined, and any "edge" reported against in-tournament prices is in-sample by
construction.

- **Hard precondition (binding).** **No "actionable" verdict and no capital may be
  placed on any correlation / parlay / SGP wager until that multi-tournament
  advancement-odds archive is sourced and the §8(b) SPA gate actually runs and is
  passed.** This is a precondition, not a preference: absent the archive, the §4
  thesis stays a **hypothesis** (§4, Open items) and the honest output for every
  parlay/correlation candidate is the **NO-ACTIONABLE-BET verdict**, reported as
  such, regardless of how large the *in-tournament* model-vs-price gap looks.
- **CLV as a weaker proxy (optional, explicitly NOT a substitute).** On the
  *current* tournament one may track **closing-line value** — whether the price
  taken beats the market's closing price on the same prop — as a **weak, single-
  tournament directional diagnostic** of whether the model is on the right side of
  market moves. CLV is **not** the SPA gate and does **not** discharge the
  precondition: it is one tournament, it speaks to line-beating rather than realised
  P&L across a strategy family, and it cannot control family-wise data-snooping over
  the `(X,Y,team-set)` grid. Report it, if at all, **labelled as a proxy that does
  not substitute for the realised-outcome SPA gate.**

The grid scan thus reuses the project's existing two-question split (internal MC +
parameter noise vs external realised-outcome ability), with EV/`f*` substituted
for the bare reach probability as the selected statistic — **but the external
question (§8b) cannot be answered with the data on hand, so its verdict defaults to
NO-ACTIONABLE-BET for all correlation/parlay wagers until the archive exists.**

---

## 9. End-to-end pipeline (how the pieces compose)

1. **Condition** the bracket on played matches; refit strengths to the cut-off
   (no look-ahead); recompute structural feasibility (§7).
2. **Simulate** `N` tournaments → conditional reach tensor `R[s,t,r]` (existing
   engine).
3. **De-vig** the FanDuel reach props per team (power/Shin, holdout-selected);
   **enforce nested monotonicity** by isotonic projection (§5).
4. **Pool** model and market marginals where both are credible (LinOP/LogOP,
   calibration- or precision-weighted) → target marginals (§6.1).
5. **Rake** the reach tensor onto the target marginals (market-bearing `(t,r)`
   pairs only; R32/group rounds stay model-only, §5) by IPF / max-entropy tilt,
   **disturbing dependence as little as KL permits**; check feasibility, ESS, **and
   the before/after dependence diagnostic on the wagered legs** (§6.2).
6. **Price edge:** for every candidate claim compute model `p_i` from the
   reweighted tensor; a claim is actionable only if **both** EV>0 **at the raw
   price paid** (`p_i·o_i>1`, i.e. Kelly `f*>0`) **and** the edge is credible
   against the de-vigged `q_i` (§1, §8). For **parlays**, price the edge **only
   against a real SGP/parlay quote**; with no quoted joint price, report `p_w` as
   **information only** — never against a synthetic independent-leg product (§4, §7).
7. **Stake:** solve the simultaneous risk-constrained Kelly program (pre-registered
   drawdown tolerance) over the candidate menu using the reweighted reach tensor as
   the joint law → `f*`; the single-vs-spread-vs-hedge answer is read off `f*`,
   subject to per-replicate solvency and a total-exposure cap (§2–§3).
8. **Honest evaluation:** within-grid multiplicity via the max-statistic and the
   **mandatory** train/solve split reporting the in-sample-vs-held-out log-growth
   gap (§8a); and, before any live capital, the realised-tournament backtest under
   the Hansen SPA gate net of cost (§8b) — **which is not runnable without a
   multi-tournament advancement-odds archive (none in hand), so the verdict for
   every correlation/parlay wager defaults to NO-ACTIONABLE-BET until that archive
   is sourced and the gate passes (§4, §8b).**

---

## 10. Citation verification log (new citations introduced here)

All verified 2026-06-15 against publisher / primary sources; tier per the
project's hierarchy. Citations already in
[../literature/literature_references_2026-06-15.md](../literature/literature_references_2026-06-15.md)
(Shin 1993 #6, Clarke et al. 2017 #7, Štrumbelj 2014 #8, Wunderlich & Memmert
2018 #9, White 2000 #11, Hansen 2005 #12, Ledoit & Wolf 2008 #13) inherit their
verified status and tiers from that file and are not re-verified here.

| New ref | Authors / year / venue | DOI / ID | Tier | Verified against |
|---|---|---|---|---|
| Kelly 1956 | Kelly, *Bell Syst. Tech. J.* 35(4):917–926 | 10.1002/j.1538-7305.1956.tb03809.x | 1 | Wiley listing + Internet Archive (BSTJ 35:4) + Princeton-hosted PDF; **full text paywalled (HTTP 402)** — metadata cross-confirmed, abstract not fetched |
| MacLean, Thorp & Ziemba 2010 | *Quantitative Finance* 10(7):681–687 | 10.1080/14697688.2010.506108 | 1 | T&F listing + Semantic Scholar + Berkeley-hosted PDF |
| MacLean, Ziemba & Blazenko 1992 | *Management Science* 38(11):1562–1585 | 10.1287/mnsc.38.11.1562 | 1 | INFORMS publisher page (title/authors/pages/DOI confirmed) |
| Thorp 2006 | Ch. 9, *Handbook of Asset & Liability Management* vol.1:385–428, North Holland | ISBN 978-0-444-50875-1 (no DOI) | 1 (venue caveat: edited volume) | ScienceDirect chapter listing + SciRP reference; the previously asserted chapter DOI `10.1016/B978-044450875-1.50051-3` **did not resolve and is removed** — cited by ISBN + chapter/pages, which are unambiguous (see Open items) |
| Whitrow 2007 | *JRSS-C (Appl. Stat.)* 56(5):607–623 | 10.1111/j.1467-9876.2007.00594.x | 1 | Oxford Academic + Wiley listing + RePEc |
| Busseti, Ryu & Boyd 2016 | *The Journal of Investing* 25(3):118–134 | 10.3905/joi.2016.25.3.118 | 1 (preprint arXiv:1603.06183) | JOI/PMR listing + Stanford-hosted PDF + arXiv; **journal-article DOI from PM-Research page metadata, arXiv id directly confirmed** |
| Smoczynski & Tomkins 2010 | *The Mathematical Scientist* 35(1):10–17 | none located | 1 (method; venue caveat) | Semantic Scholar + ResearchGate + author-hosted PDF; **NO DOI found — flagged; DOI-bearing anchor for the same result added (Whelan 2025)** |
| Whelan 2025 | *Bulletin of Economic Research* (early view) | 10.1111/boer.12474 | 1 | Wiley page; DOI-bearing anchor re-deriving the multiple-mutually-exclusive-outcome Kelly allocation (horse-race form) cited alongside Smoczynski & Tomkins 2010 |
| Stone 1961 | *Ann. Math. Stat.* 32(4):1339–1342 | 10.1214/aoms/1177704873 | 1 | Project Euclid page |
| Genest & Zidek 1986 | *Statistical Science* 1(1):114–135 | 10.1214/ss/1177013825 | 1 | Project Euclid page (title/DOI/pages confirmed; LinOP/LogOP content is canonical, full text paywalled) |
| Deming & Stephan 1940 | *Ann. Math. Stat.* 11(4):427–444 | 10.1214/aoms/1177731829 | 1 | Project Euclid page |
| Csiszár 1975 | *Ann. Probab.* 3(1):146–158 | 10.1214/aop/1176996454 | 1 | Project Euclid page |
| Moskowitz 2021 | *The Journal of Finance* 76(6):3153–3209 | 10.1111/jofi.13082 | 1 | Wiley page + RePEc/EconPapers (vol/issue/pages) |
| Snowberg & Wolfers 2010 | *J. Political Economy* 118(4):723–746 | 10.1086/655844 | 1 | UChicago Journals listing + EconPapers/RePEc; **UChicago full page HTTP 403 — vol/issue/pages/DOI cross-confirmed via publisher abstract + RePEc** |
| Hubáček, Šourek & Železný 2019 | *Int. J. Forecasting* 35(2):783–796 | 10.1016/j.ijforecast.2019.01.001 | 1 | ScienceDirect/RePEc listing (used only as context for closing-line efficiency; not load-bearing) |

---

## Open items / unverified

- **Smoczynski & Tomkins (2010), *The Mathematical Scientist* 35(1):10–17 — NO
  DOI located.** Used in §2.3 for the explicit multi-outcome (mutually-exclusive)
  Kelly KKT solution. Verified by author-hosted PDF, Semantic Scholar, and
  ResearchGate, but the journal assigns no DOI I could find. Treated as **Tier 1
  for the *method*** (standard KKT, independently reproducible) **with a
  low-circulation-venue caveat**, mirroring the project's handling of Clarke et
  al. 2017 (ref 7). **Resolved:** a DOI-bearing anchor for the same
  multiple-mutually-exclusive-outcome (horse-race) Kelly allocation is now cited
  alongside it — Whelan, K. (2025), "On optimal betting strategies with multiple
  mutually exclusive outcomes," *Bulletin of Economic Research*,
  [doi:10.1111/boer.12474](https://doi.org/10.1111/boer.12474). Smoczynski &
  Tomkins (2010) is kept for priority; Whelan (2025) supplies the resolving DOI.
- **Thorp (2006) chapter DOI `10.1016/B978-044450875-1.50051-3` does NOT resolve
  and has been removed.** The DOI was an inference from the Elsevier handbook
  chapter-DOI pattern and fails to dereference at doi.org. The chapter is therefore
  cited by **ISBN 978-0-444-50875-1**, "The Kelly Criterion in Blackjack, Sports
  Betting, and the Stock Market," Ch. 9, pp. 385–428 (North Holland/Elsevier) — an
  unambiguous identifier requiring no DOI. The chapter/pages are confirmed via
  ScienceDirect's listing and SciRP. No further DOI action is required.
- **Kelly (1956) full text paywalled (HTTP 402 at Wiley).** DOI, title, journal,
  volume/issue, and pages cross-confirmed via the Wiley listing, the Internet
  Archive scan of BSTJ 35:4, and the Princeton-hosted reproduction; the *content*
  (growth-optimal log-wealth result) is canonical. Not treated as unverified, but
  the abstract page itself was not machine-read.
- **Busseti–Ryu–Boyd (2016) journal DOI `10.3905/joi.2016.25.3.118`** taken from
  the PM-Research/JOI page metadata returned by search; the **arXiv preprint
  (1603.06183) is directly confirmed** and is content-equivalent. Action: confirm
  the JOI DOI on the publisher page if a journal (not preprint) citation is
  required.
- **Genest & Zidek (1986) and Snowberg & Wolfers (2010) full texts not
  machine-read** (paywall / HTTP 403). Bibliographic metadata and DOIs are
  confirmed on publisher/Project-Euclid pages; the *substantive* claims used
  (LinOP/LogOP taxonomy; misperception-driven favourite–longshot bias) are
  canonical and widely reproduced. Flagged for completeness, not as doubt.
- **§4 "edge lives in correlation / parlay-SGP mispricing" is REASONED, NOT
  EMPIRICALLY CITED.** No peer-reviewed study establishing *bettor-favourable*
  parlay/SGP correlation mispricing was found; the only Tier-1 anchor
  (Moskowitz 2021) supports small, cost-bound inefficiencies generally, and
  practitioner sources argue the book — not the bettor — holds the correlation
  edge. The thesis is retained as a **hypothesis to validate** via the §8b
  realised-outcome SPA-gated backtest, never as an established profit source.
- **§8(b) validation gate is INFEASIBLE with the data in hand — HARD
  PRECONDITION.** The realised-outcome White/Hansen SPA P&L gate is the **sole**
  validation of the §4 correlation-edge thesis, and it **cannot run** without a
  **historical multi-tournament archive of advancement-prop (and parlay/SGP)
  odds**. None exists: the only data is a **single-tournament, partial, Tier-4
  media odds board** for the current event. Therefore **no "actionable" verdict and
  no capital on any correlation/parlay wager** until that archive is sourced and the
  gate passes; the standing output for parlays is **NO-ACTIONABLE-BET**. CLV on the
  current tournament may be reported as a **weaker proxy only**, explicitly **not** a
  substitute for the SPA gate (§8b).
- **Parlay pricing requires a real quote (§4, §9 step 6).** An actionable
  correlation/parlay edge is defined **only** against a genuine SGP/parlay price the
  book quotes. The model joint probability is **never** converted to an edge against
  a **synthetic independent-leg product**, which assumes independence the correlated
  legs violate and manufactures a spurious, unsigned "edge." Absent a quoted joint
  price, the model joint is **information only**.
- **Inverse-variance pooling weight (§6.1) and the fractional-Kelly fraction `λ`
  / drawdown tolerance (§2.2, §2.4)** are *procedures*, not yet *fitted values*;
  they must be set by holdout calibration (weight) and a pre-registered
  decision-loss/loss-distribution statement (stake), and logged, before any run is
  of record. The **primary staking rule is risk-constrained Kelly** (§2.3–§2.4);
  `λ` is **derived** from the pre-registered tolerance, with `λ = 0.5` / full Kelly
  / single-pick reported only as bracketing cases. No numeric defaults are asserted
  here, consistent with the no-magic-number mandate.
- **Single-settlement risk metric (§2.4).** These wagers settle on **one
  tournament**; report the **settlement bankroll-loss distribution (VaR / expected
  shortfall / `P(loss>threshold)`)**, not multi-period "ruin/drawdown," which is
  reserved for an explicit repeated-play assumption and must be labelled as such.
- **IPF feasibility, ESS, dependence diagnostic, and market-gap raking (§5–§6.2)**
  are run-time conditions, not guarantees: (i) if market targets fall outside the
  simulated support, or the tilt collapses ESS, that is a model–market conflict to
  investigate, not to override; (ii) raking is the **support-preserving, KL-minimal**
  marginal adjustment but does **not** hold the copula fixed, so the **before/after
  pairwise co-occurrence / odds-ratio diagnostic on the wagered legs is mandatory**
  alongside the ESS check; (iii) only `(t,r)` pairs with a **credible market target**
  are raked — **R32 / group-stage rounds have no clean market** (win-group is not
  advancement) and stay **model-only**, dropped from the isotonic chain and never
  used as an R32 proxy.

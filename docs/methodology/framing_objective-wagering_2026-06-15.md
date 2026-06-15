# Objective Framing — From Confidence to Expected Value (Wagering)

**Date:** 2026-06-15. This freezes the objective for the wagering phase. It resolves
the two forks the orchestrator flagged (the user delegated both to this framing):
**(a)** the objective shifts to **expected value / growth**, with the original
max-probability view retained as a secondary output; **(b)** the staking rule is
**risk-constrained Kelly with a pre-registered loss/drawdown tolerance**
(Busseti–Ryu–Boyd 2016), from which the fractional-Kelly multiplier `λ` is
**derived** — there is **no fiat numeric default** (no-magic-number mandate).
**Analysis only — the project never places bets.** The detailed methods, citations,
and verification live in the companion research note
[../research_notes/research_wagering-and-integration_2026-06-15.md](../research_notes/research_wagering-and-integration_2026-06-15.md);
this framing is consistent with it on staking and on the no-actionable-bet
precondition (§4, §6, §8 below).

## 1. The shift, and why

Once prices exist, **"maximize the joint probability of a combination" is the wrong
objective**: the highest-probability combination is essentially the market favourite,
which after the bookmaker margin (vig) has **negative edge**. Bet selection must
maximize **edge / expected value**, not probability.

- **Primary objective (wagering):** maximize risk-adjusted growth (expected log
  wealth) over a portfolio of wagers whose **edge vs the de-vigged market is positive**,
  using the simulation's *joint* payoff distribution (the reach tensor gives exact
  correlation and mutual-exclusivity across legs).
- **Secondary objective (retained):** the max-joint-probability "confidence" ranking
  (the original question) — reported alongside, useful when not wagering.

## 2. Where the edge *might* be — bet the joint, not the marginals (HYPOTHESIS, not established)

A sharp book (FanDuel) prices **single-team props efficiently**; the simulation's
entire value-add is the dependence structure, so **if** the model can beat the book
anywhere it is most plausibly on the **joint** — **parlays / combinations** — where
the book must impute a correlation. This is the strategic *motivation*, **not an
established profit source**: it is a **hypothesis to validate**, stated and flagged
as such in the research note (see
[../research_notes/research_wagering-and-integration_2026-06-15.md](../research_notes/research_wagering-and-integration_2026-06-15.md)
§4 "edge lives in correlation" — *reasoned, not cited* — and its Open items). The
only Tier-1 anchor (Moskowitz 2021, "Asset pricing and sports betting") supports
**general, small, cost-bound** market inefficiency; it does **not** establish a
bettor-favourable parlay/SGP correlation edge, and practitioner sources argue the
**book**, not the bettor, holds the correlation edge. The thesis is therefore
carried only as a hypothesis routed through the realised-outcome SPA gate (§6, §8),
**never asserted as fact** — and that gate is currently **not runnable** (§6).

## 3. Decision variables and objective function

- A **wager** w is a conjunction of leg conditions (e.g. "A reaches R16 ∧ B reaches QF
  ∧ …"). From the reach tensor, its per-replicate payoff indicator is exact, so its
  model probability `p_w` and the joint covariance across wagers are read directly.
- **Two distinct quantities — do not conflate (research note §1, §8):**
  - **Profitability gate (the bet gate):** a wager is actionable on price grounds
    only if **EV > 0 at the RAW price actually paid** — `p_w · o_w > 1`, equivalently
    the Kelly fraction `f*_w > 0`. This uses the price the book quotes, not a
    de-vigged number.
  - **Credibility / signal measure:** `p_w − q_w`, where `q_w` is the **de-vigged**
    market price for w (single-leg de-vig + the nested constraint reach-QF ⟹
    reach-R16, *restricted to rounds that have a real market* — there is **no clean
    R32/group market**, so R32 stays model-only and win-group is **not** an R32 proxy;
    research note §5). `p_w − q_w` measures **how much of the apparent edge is genuine
    signal versus bookmaker margin**; it is **not** the profitability gate.
  - **A wager is actionable only if BOTH hold:** positive EV at the raw price **and**
    a credible `p_w − q_w` over the de-vigged benchmark.
- **Parlay pricing — real quote only (research note §4, §7):** for a parlay, both the
  EV gate and the edge are evaluated **only against a genuine SGP/parlay price `o_w`
  the book quotes**. Where **no joint price is quoted**, the model joint `p_w` is
  reported as **information only**; it is **not** turned into an "edge" against a
  **synthetic independent-leg product** `∏_i (1/o_i)` — that benchmark assumes leg
  independence the correlated legs violate and manufactures a **spurious, unsigned**
  edge. (The earlier "independent-leg product as a conservative proxy" is **removed**:
  on positively-correlated legs the true joint exceeds the independence product, so
  the proxy's sign is not even guaranteed conservative.)
- **Portfolio / staking:** choose stake fractions **f** over the actionable wagers
  to maximize `E[ log(1 + Σ_i f_i · payoff_i(ω)) ]`, the expectation taken over the
  simulation's joint outcome samples ω — i.e. the **simultaneous (vector) Kelly
  problem** with correlated, possibly mutually-exclusive bets. The feasibility
  condition is **per-replicate solvency** `1 + Σ_i f_i·payoff_i(ω) > 0` for every ω
  (enforced by the `log`) plus a **separate, explicit total-exposure cap**; the naive
  `Σ_i f_i ≤ 1` is **not** used (and is wrong for mutually-exclusive sub-menus, where
  fractions may sum above 1 safely — research note §2.3). This *is* the
  single-vs-spread decision: it returns concentration when one edge dominates and
  diversification when several weakly-correlated positive-edge wagers exist; shared-team
  parlays are correlated and sized jointly, never as independent bets.

## 4. Risk preference — risk-constrained Kelly with a pre-registered loss tolerance

- **Primary rule: risk-constrained Kelly (Busseti–Ryu–Boyd 2016).** Impose a convex
  **loss-/drawdown-probability constraint** whose tolerance is set by a
  **pre-registered** decision-loss / acceptable-loss statement (equivalently, choose
  the stake to maximize expected log-growth **integrated over the strength-draw
  posterior**). The fractional-Kelly multiplier `λ` is then a **derived** output of
  that constraint, **not a set number**. There is **no `λ = 0.5` default** — asserting
  one would violate the no-magic-number mandate; the earlier "default half-Kelly" is
  **removed**. Fractional Kelly is justified at all because it is robust to
  *over*-estimated edge — essential here, where the edge vs a sharp book is thin and
  the model carries parameter uncertainty and the deferred-gate caveats
  (MacLean–Thorp–Ziemba; Thorp; research note §2.2–§2.4).
- **Bracketing cases reported only (not defaults):** `λ = 0.5`, full Kelly, and a
  no-leverage single-best pick are reported **only as bracketing points** of the
  loss-vs-growth frontier, each with a total-exposure cap, to show the user the
  trade-off — none is the operating point unless the pre-registered tolerance selects it.
- **Risk metric is single-settlement, not multi-period (research note §2.4/§14).**
  These wagers settle on **one tournament** — a single settlement event. Report the
  **settlement bankroll-loss distribution**: **VaR / expected shortfall and
  `P(loss > threshold)`** across the simulation's outcomes. Do **not** report a
  multi-period "probability of ruin" or "max-drawdown" unless an explicit repeated-play
  assumption is stated and labelled; those presuppose a sequence of settlements the
  project does not have.

## 5. Generalization — the (X, Y) grid

Generalize from (2 reach R16, 2 reach QF) to arbitrary **(X teams reach R16, Y teams
reach QF)** — and to deeper rounds (reach SF / Final). The reach tensor answers any
such query directly; the pair-vector co-occurrence extends to any X+Y.

- **Objective on the grid is edge/EV vs the market parlay price** (a *real* quoted
  joint price; §3), NOT joint probability (which collapses with X+Y while payouts
  grow). Each (X, Y, team-set) is a candidate parlay; rank by edge, size by §3. Where
  no joint price is quoted, the cell is **information only** (§3).
- **Selection bias — mandatory train/solve split.** Scanning many (X, Y, team-set)
  wagers is a large multiple-comparison search. Apply the existing machinery
  (dependence-aware max-statistic; and, for the *realised-outcome* backtest only,
  White 2000 / Hansen 2005 SPA — §6). The in-sample-optimism control is a **mandatory
  (not optional) train/solve split**: **solve** `f*` and select the cell on **one
  replicate block under one strength draw**, **freeze** it, then **evaluate** realised
  log-growth/EV of that fixed `f*` on a **disjoint replicate block AND under
  independently resampled strengths**, and **report the in-sample-vs-held-out
  log-growth gap** as the staking selection-inflation (research note §8a). A wager is
  **actionable only if its parameter-honest, held-out edge CI excludes zero, it
  survives the multiplicity correction, AND** the §6 realised-outcome gate has
  actually run and passed (see §6 — it currently cannot).

## 6. How market + live data enter (objectives for those phases)

- **Completed matches → condition the simulation** (fix realized outcomes, simulate
  the remainder; update point-in-time ratings through played WC matches). **No
  double-use (research note §7/§13):** a played result enters in **one** channel — the
  **Bayesian/filtering posterior update** of the strengths — and the played fixtures
  are then **held fixed, not independently re-fixed and re-randomised** on the same
  data. The variance reduction comes from the **sharpened posterior**, not from
  separately fixing-and-refitting the same games (that would count the evidence
  twice). Require an **over-tightening check** that the conditional marginals are not
  spuriously sharpened. Conditioning sharpens the marginals, but only via this single
  channel.
- **De-vigged FanDuel props → market layer.** The market gives **marginals**; the
  simulation gives the **joint**. Calibrate the simulation's marginals to the de-vigged
  market (raking / importance-weighting the reach tensor) **disturbing the model
  dependence as little as KL permits** — raking preserves the joint **support** and is
  the KL-minimal adjustment, but it does **not** hold the copula fixed, so a
  **before/after dependence diagnostic on the wagered legs is mandatory** (research
  note §6.2). Rake **only** `(team, round)` pairs with a **credible market target**;
  **R32 / group-stage rounds have no clean market** (win-group is **not** advancement)
  and stay **model-only**. Then read joint probabilities off the reweighted tensor.
- **Validation gate is NOT runnable on the data in hand (research note §8b — HARD
  PRECONDITION).** The earlier claim that conditioning on the current tournament makes
  "the deferred market gate runnable" is **withdrawn — it is false.** The realised-
  outcome White/Hansen SPA P&L gate — the **sole** validation of the §2 correlation-edge
  hypothesis — needs a **historical archive of advancement-prop / parlay odds across
  many tournaments**. **None exists**: the only data is a **single-tournament, partial,
  Tier-4 media odds board** for the current event, which gives **no out-of-sample
  family** to test (any "edge" against in-tournament prices is in-sample by
  construction). **Therefore no "actionable" verdict and no capital may be placed on
  any correlation/parlay wager until that archive is sourced and the gate runs and
  passes.** The honest output for parlays is the **NO-ACTIONABLE-BET verdict.**
  **Closing-line value (CLV)** on the current tournament may be tracked as a **weaker
  proxy only**, explicitly **not a substitute** for the SPA gate.

## 7. What does NOT change (honesty)

All prior caveats carry: the model still has the deferred gates (true Glicko-2,
stationarity/reliability gates, `design_H002` freeze) and the **irreducible
tournament-boundary drift**. FanDuel is sharp, so **expect thin or zero edge** on most
markets — a negative result (no actionable wager) is a valid, likely outcome and must
be reported as such. **Binding precondition (carried from §2, §5, §6):** because the
realised-outcome SPA validation gate cannot run without a multi-tournament
advancement-odds archive that the project does **not** have, the standing verdict for
every correlation/parlay wager is **NO-ACTIONABLE-BET**, and **no capital may be
committed** to such a wager until the archive is sourced and the gate passes.
Everything stays **provisional / analysis-only**; no bet is placed.

## 8. Success criteria (gates for the execution phase)

1. Live-conditioned, market-calibrated marginals reproduce the de-vigged market within
   tolerance on the **market-bearing rounds** (else the integration is mis-specified);
   the **before/after dependence diagnostic** on the wagered legs and the **ESS check**
   pass (raking has not distorted the joint the bets rely on). Note this is an
   *integration-consistency* check, **not** the validation gate — the realised-outcome
   SPA gate remains **not runnable** (criterion 4).
2. The EV/(X,Y) optimizer reports, per candidate, the **raw-price EV gate** (`p·o>1`,
   `f*>0`), the **credibility** measure `p−q` vs the de-vigged price, a parameter-honest
   **held-out** edge CI with the in-sample-vs-held-out log-growth gap, and the
   multiplicity-adjusted status — with parlays priced **only against a real quoted
   joint price** (else information-only).
3. The staking analysis reports the **risk-constrained-Kelly** portfolio `f` under the
   pre-registered loss tolerance, the **loss-vs-growth frontier** with `λ = 0.5` / full
   Kelly / single-pick as **bracketing cases** (no fiat default), the **single-
   settlement loss distribution** (VaR / shortfall / `P(loss>threshold)`), and an
   explicit **NO-ACTIONABLE-BET** verdict where no wager survives the gates.
4. **Validation precondition met:** a multi-tournament advancement-odds archive has been
   sourced and the **realised-outcome White/Hansen SPA P&L gate has run and passed** for
   the wager family. **Until this holds, every correlation/parlay wager carries the
   NO-ACTIONABLE-BET verdict and no capital is committed** (§2, §6, §7).

# Phased Plan — Wagering Extension (EV / live data / (X,Y) grid)

**Date:** 2026-06-15 · **Revision:** 1.
**Objective** ([framing](framing_objective-wagering_2026-06-15.md)): maximize
risk-adjusted growth from wagers with **positive EV at the price actually paid**, using
the simulation's joint payoff law; retain the max-probability "confidence" view as a
secondary output. **Analysis only — no bets placed.**
**Sources:** [research_wagering-and-integration](../research_notes/research_wagering-and-integration_2026-06-15.md),
[research_livedata-provenance](../research_notes/research_livedata-provenance_2026-06-15.md),
recalibration audit trails. Items marked **[AUDIT]** are hard gates from the
research+framing audit.

## Standing preconditions (from the audit — these bound the outcome)

- **[AUDIT] No actionable parlay verdict without a historical odds archive.** The
  realized-outcome SPA/P&L gate (White 2000 / Hansen 2005) is the *only* validation for
  the "edge lives in correlation" thesis, and it is **not runnable** — we have a single
  partial tier-4 board, no multi-tournament prop-odds history. Therefore **no
  correlation/parlay wager may be reported as "actionable," and no capital is implied,
  until that archive is sourced and the gate runs.** The honest parlay output is the
  **no-actionable-bet verdict**; closing-line-value (CLV) on this tournament may be
  reported as a *weaker* proxy, explicitly labelled.
- **[AUDIT] Price only against real quotes.** Never compute an "actionable" edge against
  a synthetic independent-leg product (it assumes market independence and manufactures
  spurious edge on correlated legs). Model joint probabilities for unpriced parlays are
  **information only**.
- The model still carries the recalibration deferred gates and the **irreducible
  tournament-boundary drift**; everything stays provisional/analysis-only.

## W0 — Pre-register design_W

Freeze before any EV/sizing run: the objective (EV at raw price; `p·o>1` gate, with
`p−q` as the credibility/signal measure — **both** required for actionable
**[AUDIT]**); the **risk-constrained Kelly** staking with a **pre-registered drawdown /
settlement-loss tolerance** (Busseti–Ryu–Boyd 2016) — λ is *derived*, not a fiat 0.5
**[AUDIT]**; the train/solve split; the (X,Y) grid + multiplicity control; the
no-archive precondition; seed_root; `FROZEN_DESIGN_W_SHA` gate.

## W1 — Ingest live data + de-vig

- Results-to-date (12 played matches, Jun 11–14) + FanDuel multi-round board
  (reach-R16/QF/SF/Final partial; win; **win_group is NOT advancement**); checksum +
  snapshot into `data/_manifest.json`.
- **De-vig** each per-team YES/NO reach market (Shin 1993 / power), then enforce
  **nested-round monotonicity by isotonic projection over the rounds that HAVE markets
  only: R16 ≥ QF ≥ SF ≥ Final** — **[AUDIT] R32 has no clean market; drop it from the
  chain; `win_group` forbidden as an R32 proxy.**
- Validate overround; record which book each market came from.

## W2 — Live-conditioned simulation (no double-use)

- **[AUDIT]** A single coherent update: filter/Bayesian-update team strengths on the
  played results, then condition the bracket on those played fixtures via the **same
  posterior** — do **not** also independently re-fix + re-randomise the same fixtures
  (that double-counts the realized signal). Variance reduction comes from the
  posterior. Simulate only the **remainder** from the current bracket state; recompute
  structural feasibility (group standings partially determined). Ratings frozen at the
  present cutoff (no future leakage). Check the conditional marginals are not
  over-tightened. → conditional reach tensor (SHA-bound).

## W3 — Market integration (rake, with honest dependence claim)

- **Rake / IPF** the conditional reach tensor to match the de-vigged market marginals
  on **(team, round) pairs that have a market** (R16/QF/SF/Final); **R32 stays
  model-only [AUDIT]**. This is the KL-minimal I-projection (Csiszár 1975).
- **[AUDIT] Honest claim:** raking preserves the joint **support** exactly and is the
  minimal marginal adjustment, but it does **not** hold the copula fixed. **Report a
  before/after dependence diagnostic** (pairwise co-occurrence / odds-ratio shift for
  the wagered legs) and the **effective sample size** after reweighting; if ESS
  collapses or dependence shifts materially, fall back to a log-opinion-pool blend with
  a calibration-set weight.
- Output: market-calibrated joint distribution (marginals match the sharp book; model
  supplies dependence, with the distortion measured not assumed).

## W4 — EV / edge optimizer + (X,Y) grid

- For every candidate wager (singles and, where a **real** SGP/parlay price exists,
  parlays) and every grid cell **(X reach R16, Y reach QF)** (and deeper rounds):
  compute `p` from the market-calibrated tensor, `EV = p·o − 1` at the **raw** quoted
  price, and the credibility `p − q` vs the de-vigged price. **Actionable requires
  EV>0 AND credible p−q [AUDIT].**
- **Parameter-honest** bootstrap CI on each edge (resample strengths + replicates);
  **multiplicity** over the grid via the max-statistic / SPA-where-feasible; a wager is
  reported actionable only if its edge CI excludes 0 **and** survives multiplicity
  **and** clears the W0 precondition (real price; parlays gated by the archive rule).
- Unpriced parlays / grid cells → **information only** (joint probability + CI),
  explicitly not actionable.

## W5 — Staking (risk-constrained Kelly portfolio)

- Over the **actionable** set, solve the **simultaneous Kelly** portfolio:
  maximize `E_ω[ log(1 + Σ_i f_i g_i(ω)) ]` over the joint outcome samples ω, subject to
  **per-replicate solvency `1 + Σ_i f_i g_i(ω) > 0 ∀ω`** and an explicit **total-exposure
  cap** — **[AUDIT] not a flat Σf≤1**; mutually-exclusive sub-menus use the
  Smoczynski–Tomkins / Whelan 2025 horse-race solution (Σf may exceed 1 safely there).
- **[AUDIT] Train/solve split (mandatory):** solve f\* on one replicate block + one
  strength draw; evaluate realized log-growth / EV of that **fixed** f\* on a disjoint
  block **and** under independently resampled strengths; report the
  in-sample-vs-held-out log-growth gap (staking selection-inflation).
- Risk: report the **single-settlement loss distribution / VaR / shortfall and
  P(loss>threshold)** **[AUDIT]** (not multi-period ruin), and the growth-vs-drawdown
  frontier across λ (risk-constrained primary; half- and full-Kelly and single-pick as
  bracketing cases).

## W6 — Validation + honest verdict

- Market calibration check (raked marginals reproduce the de-vigged board); dependence
  diagnostic (W3); structural sanity.
- **SPA gate: INFEASIBLE (no archive)** → the correlation/parlay edge is **not
  validated and not actionable**; report the **no-actionable-bet verdict** for parlays;
  CLV proxy on this tournament as weaker info only.
- Most-likely honest outcome stated up front: against a sharp book with thin, partial,
  single-tournament data, **expect no actionable edge** — a negative result is a valid
  deliverable.

## W7 — Deliver

EV/edge table (actionable vs information-only), market-calibrated marginals, the (X,Y)
grid, the staking frontier (if any actionable set), and the explicit verdict — all
provisional/analysis-only. New ReproLogs (design_W SHA, dataset SHAs incl. the pinned
results commit + odds snapshot, model_hash); updated report card; wagering audit trail.

## Risk register

| Risk | Severity | Mitigation | Phase |
|---|---|---|---|
| Manufactured edge vs a sharp book | Critical | Real-price-only EV; SPA-infeasible → no actionable parlay; parameter-honest CI + multiplicity | W4/W6 |
| In-sample staking optimism | High | Mandatory train/solve split; held-out log-growth gap | W5 |
| Raking distorts dependence | High | Support-preserving claim only; before/after dependence + ESS diagnostic; pool fallback | W3 |
| Live-conditioning double-use | High | Single posterior update; no separate re-fix | W2 |
| reach-R32 has no market | Medium | Drop R32 from chain/rake; model-only; win_group forbidden | W1/W3 |
| λ as a magic number | Medium | Risk-constrained Kelly + pre-registered drawdown tolerance; λ derived | W0/W5 |
| **Tournament-boundary drift** | **Irreducible** | bounded by sensitivity; stated | all |

## Deferred-decision register (frozen in design_W at W0)

de-vig method · opinion-pool vs rake + weight (calibration) · drawdown tolerance / λ
derivation · exposure cap · multiplicity correction · grid extent (X,Y, rounds) ·
train/solve fold boundaries. **None hand-set.**

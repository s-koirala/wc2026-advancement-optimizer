# Phased Plan — Match-Stream Recalibration (replaces the provisional model)

**Date:** 2026-06-15 · **Revision:** 1.
**Why:** calibrating/validating on past World Cups is not externally valid (rosters
non-stationary across editions, tiny cross-tournament sample, imputation infeasible).
**Resolution (estimand shift):** fit the *generative match model* — the
rating→scoreline mapping θ (bivariate-Poisson / Dixon–Coles) — on the **international
match stream**, with team strength supplied by **continuously-updated ratings** that
encode the current roster. Stationarity is then assumed at the *mapping* level (a
property of football), which is testable, not at the roster level (untestable).
**Sources:** [research_matchstream-calibration](../research_notes/research_matchstream-calibration_2026-06-15.md),
[research_data-sources-and-params](../research_notes/research_data-sources-and-params_2026-06-15.md),
audit trail [audit_trail_2026-06-15_recalibration-research](../audits/) (this round).

All requirements below marked **[AUDIT]** are hard gates from the research audit.

## Phase gates

```
R0 pre-register(H002) ─▶ R1 match-stream ingest ─▶ R2 point-in-time ratings
       │                                                   │
       └── R0 design-SHA gate (all for-record runs) ◀──────┤
R2 ─▶ R3 fit θ (nested WF-CV) ─▶ R4 validate (OOS proper scores + stationarity)
                                       │
                                       ▼  (gate: calibration acceptable?)
R5 plug into engine ─▶ R6 re-run P4–P8 ─▶ R7 deliver + provenance
```

## R0 — Pre-registration (new HID **H002**)

The estimator changes, so per the pre-registration discipline this is a **new
hypothesis**, not an edit of the frozen H001. Freeze `design_H002` before any fit:
- estimand = the rating→scoreline mapping θ; population = men's full internationals;
- model class + grid (Dixon–Coles τ vs diagonal-inflated bivariate Poisson; strength
  covariate = pre-match rating);
- **nested walk-forward CV** protocol (R3) and the proper scores (log-loss, Brier,
  RPS) used for selection vs reporting;
- the time-decay half-life **grid** (H selected by CV, NOT imported — candidate
  anchors 500 d / ~1096 d are unconfirmed) **[AUDIT]**;
- the stationarity test (GLM/ML fluctuation) and the action if rejected;
- σ = Glicko-2 rating-deviation (RD), not a scalar **[AUDIT]**;
- **[AUDIT-R2]** the **calibration pass test + numeric tolerance** (R4); the **R4
  market-comparison decision rule** (Ledoit–Wolf lower-CI ≥ 0); the **embargo rule**
  (embargo = k·H, k chosen so residual decay weight < ε; both frozen); the
  **family-wise α** for the stationarity tests; the **intra-day total sort key**
  (date, home_team, away_team) used by the rating recompute; and the **derived-seed
  table** (every R3/R4 stochastic sub-run derives its seed from seed_root by
  counter/hash);
- seed_root; **`FROZEN_DESIGN_H002_SHA`**. Every R-phase entrypoint (incl. R1 ingest
  and R2 recompute) embeds it and **aborts on live ≠ frozen** before producing any
  artifact, and logs it as `config_resolved_sha256`.

## R1 — Match-stream ingestion

- Fetch the **martj42/international_results** `results.csv` (CC0-1.0; ~49,398 men's
  full internationals 1872→present; fields `date,home_team,away_team,home_score,
  away_score,tournament,city,country,neutral`), **pinned by commit SHA** for
  determinism; checksum into `data/_manifest.json`.
- Validate schema + ranges; record vendor + snapshot date.
- **[AUDIT] Snapshot isolation:** `data/external/team_ratings_2026.json` (the
  2026-06-11 ambient Elo) is a **forecast-time-only** artifact — usable solely for the
  live WC2026 forecast, **never** in any historical fold. The historical rating series
  is recomputed in-pipeline (R2); the snapshot is reconciled against the recompute as
  a consistency check only (log the discrepancy).

## R2 — Point-in-time ratings (leakage-controlled)

- **[AUDIT] Point-in-time rule:** predict match *t* using rating `R(t⁻)` built from
  matches dated strictly **before** *t*; update with match *t*'s result **only after**
  *t* is scored. Unit test: `R(t⁻)` is invariant to match *t*'s own score.
- Recompute the full **Elo** series in-pipeline (World Football Elo formula + K-table +
  goal-difference index + home term — Wikipedia-tier, flagged); and a **Glicko-2** fit
  to obtain per-team **RD** (rating deviation) as the principled strength uncertainty.
- **[AUDIT] Purge/embargo** at the rating→θ handoff: no match contributes to both
  `R(t⁻)` and the θ-fit/scoring window for *t*.

## R3 — Fit the match model θ (nested walk-forward CV)

- Model: weighted-MLE bivariate-Poisson with Dixon–Coles low-score correction (and the
  diagonal-inflated variant as the competing dependence structure); per-match goal
  means driven by `R(t⁻)` (+ home term at non-neutral venues); exponential time-decay
  weight with half-life H.
- **[AUDIT] Nested walk-forward CV:** an **inner** expanding window selects H (from the
  grid), the dependence structure, host inclusion, and any market-shrinkage weight by
  proper score; a **disjoint later outer** window reports final skill with all
  hyperparameters **frozen** from the inner fold. Report the inner CV curve AND the
  untouched outer-fold scores (no tuning-on-test).
- ρ, home effect, mean-goals are **refit** on the stream (priors are grid-centers, not
  hard-coded).

## R4 — Validation (out-of-sample, realized outcomes)

- **Proper scores** on the outer fold against **realized match outcomes**: log-loss,
  Brier, RPS; **reliability diagrams** (calibration + sharpness).
- **[AUDIT] Market-anchor isolation:** report the proper scores **separately** for
  (a) the unshrunk structural model and (b) the market-anchored model, so incremental
  skill over the de-vigged market is visible and not double-counted; anchor-selection
  fold disjoint from the reporting fold.
- **[AUDIT] Stationarity test (GLM/ML-appropriate):** generalised empirical-fluctuation
  / ML-score CUSUM (Zeileis–Hornik `strucchange`) or supLM / Nyblom–Hansen
  parameter-constancy on the θ MLE — **not** OLS recursive-residual CUSUM; family-wise
  control (Bonferroni or a joint test on the full θ vector). If rejected → regime-
  localised refit (shorter window / shorter H).
- **[AUDIT] Rating sufficiency:** regress outer-fold scoreline residuals on a
  squad-continuity / lineup-change proxy; a significant coefficient signals rating
  insufficiency (else bounded-by-sensitivity).
- **[AUDIT-R2] Gate (inferential, pre-registered):** proceed to R5 only if
  (a) **calibration passes** a pre-registered test — Gneiting–Balabdaoui–Raftery 2007
  reliability consistency bands (or a PIT/Brier reliability-component threshold) with
  its bin-count justification frozen in design_H002 — AND (b) the model **beats or
  matches the de-vigged market** under a **Ledoit–Wolf 2008 studentized circular-block
  bootstrap** paired test on the outer-fold proper-score difference (model − market),
  with the decision rule (lower CI bound ≥ 0) pre-registered at R0. A point comparison
  is not sufficient — the gate is the CI, not the point.

## R5 — Plug into the tournament engine

- Replace `match_model.calibrate` (the provisional Elo-supremacy solve) with the
  **fitted θ**; the WC2026 forecast uses **forecast-time** ratings (snapshot/cutoff),
  flagged forecast-time-only.
- **[AUDIT] σ → Glicko-2 RD:** the P6 parameter ensemble perturbs each team by its own
  RD (per-team), replacing the scalar σ sweep; optionally still sweep an RD multiplier
  for sensitivity.

## R6 — Re-run P4–P8

- Re-simulate the bracket (P4) with the fitted model → new reach tensor (SHA-bound).
- Re-run P5 (optimize), P6 (uncertainty with RD ensemble + multiplicity), P7
  (validation), P8 (deliverables). Update the report card.
- **Lift "provisional"** on the *magnitudes* only to the extent the OOS validation
  (R4) supports it; **retain** the tournament-boundary caveat (R-residual).

## R7 — Delivery + provenance

- New ReproLogs (design_H002 SHA as `config_resolved_sha256`; dataset SHAs incl. the
  pinned results.csv commit; model_hash of fitted θ); updated
  [model_card](model_card_2026-06-15.md); recalibration audit trail.

## Risk register

| Risk | Severity | Mitigation | Phase |
|---|---|---|---|
| Look-ahead via ratings | High | Point-in-time `R(t⁻)` + purge/embargo + invariance test | R2 |
| Snapshot contamination | High | 2026 Elo snapshot forecast-time-only; recompute history | R1/R2 |
| Tuning-on-test | High | Nested walk-forward CV (inner select / outer report) | R3 |
| Wrong stationarity test | Medium | GLM/ML fluctuation tests + family-wise control | R4 |
| Imported decay constant | Medium | H selected by CV over a grid; anchors flagged unconfirmed | R3 |
| Market double-counting | Medium | Report unshrunk vs anchored separately | R4 |
| **Tournament-boundary drift** | **Irreducible** | cohesion/fatigue/psychology/injuries kept OUT of θ, routed to sensitivity; no match-stream test detects them | R4/R6 |

## Deferred-decision register (frozen in design_H002 at R0)

time-decay half-life H (CV) · dependence structure (CV) · host effect (CV) ·
market-shrinkage weight (CV) · ρ / home / mean-goals (refit) · σ = Glicko-2 RD ·
nested-CV fold boundaries · stationarity test + family-wise α · calibration pass
test + tolerance · R4 market decision rule · embargo k·H · intra-day sort key ·
derived-seed table · RD-multiplier sensitivity grid. **None hand-set.**

---

## R-audit Round-1 remediations (incorporated — operationalizations)

These close the plan-audit findings; execution follows them exactly.

- **[crit] R4 inferential gate** (above): calibration test = GBR-2007 consistency
  bands (bin count justified, frozen); market gate = Ledoit–Wolf studentized
  block-bootstrap paired test on the outer-fold proper-score difference, lower CI ≥ 0.
- **[maj] Recompute determinism (R2):** ratings are recomputed under a **total
  deterministic sort key** (date → home_team → away_team) because `results.csv` is
  day-granular; a **determinism unit test** asserts two runs yield an identical
  rating-series SHA; Glicko-2's volatility solver is run to a **pinned tolerance +
  iteration cap** (else closed-form); the historical rating series is **serialized as
  a content-SHA artifact** that folds bind to.
- **[maj] Frozen forecast cutoff (R5):** all WC2026 forecast simulations use ratings
  (and RD) **frozen at a single pre-tournament cutoff** — no updates from simulated or
  realized in-tournament matches; an **invariance test** asserts the reach tensor is
  invariant to injecting any post-cutoff match.
- **[maj] Glicko-2 point-in-time (R2/R5):** RD is computed as **RD(t⁻)** under the same
  purge/embargo as the Elo handoff; the live-forecast RD is taken at the frozen cutoff.
- **[maj] ET/penalty sensitivity (R6):** the extra-time intensity and penalty
  probability are **NOT fitted into θ**; they are a dedicated **P6/P7 sensitivity
  axis** (vary penalty p around 0.5, vary ET intensity) per research §6.1.
- **[maj] R3/R4 seeds:** every stochastic sub-run (proper-score bootstrap CIs,
  Ledoit–Wolf bootstrap, any permutation/MC p-value in the strucchange/Nyblom–Hansen
  test) **derives its seed from seed_root** and logs it; fold boundaries are a
  deterministic function of the sorted match dates and are logged.
- **[min] Dataset pin (R1):** `data/_manifest.json` carries non-null
  `source_uri = raw.githubusercontent.com/martj42/international_results/<COMMIT_SHA>/results.csv`
  (immutable blob form, **reject /master/**), `license = CC0-1.0`, `snapshot_date`,
  and the bare `COMMIT_SHA`; a CI assertion enforces non-null + SHA-in-URL. Pin
  `results.csv eol=lf` in `.gitattributes` (it is otherwise gitignored/regenerated).
- **[min] Provenance binding (R5/R6):** fitted θ serialized to `artifacts/models/`
  with weight SHA-256 = `model_hash`; the re-run P6/P8 ReproLogs **enumerate the new
  triple** (new tensor SHA + new θ model_hash + design_H002 SHA) and a
  **state-equality gate** prevents any P6 result binding to the retired provisional
  model_hash.
- **[min] Host transport (R3) + RD multiplier (R5):** the host term is flagged
  **transport-limited** (few co-hosted-48-team analogues in the stream) and routed to
  the sensitivity axis (on/off, +100-Elo vs goals-scale); the optional RD-multiplier
  sweep has a **declared grid** (sensitivity axis, not a tuned parameter).
- **[min] Phase diagram:** the design-SHA gate is a side-constraint on all R-phase
  runs, not a sequencing back-edge (the DAG R0→R7 is acyclic).

**Residual (irreducible):** tournament-boundary DGP shifts (cohesion, fatigue,
knockout psychology, late injuries) remain undetectable by any match-stream
diagnostic; bounded by sensitivity only — the live WC2026 magnitudes retain
unquantifiable bias, which the deliverables must continue to state.

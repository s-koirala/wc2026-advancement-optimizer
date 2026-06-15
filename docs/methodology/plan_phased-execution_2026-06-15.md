# Phased Execution Plan — WC2026 Advancement-Combination Optimizer

**Date:** 2026-06-15 · **Revision:** 2 (post audit-remediate round 1)
**Objective.** Select the 4-team combination — 2 teams labelled *reach Round of 16*,
2 teams labelled *reach Quarter-final* (4 distinct teams) — that **maximizes the
joint advancement probability** P(A∈R16 ∩ B∈R16 ∩ C∈QF ∩ D∈QF), with calibrated
uncertainty and selection-bias control.
**Method basis.** [research_fifa2026-format-bracket_2026-06-15.md](../research_notes/research_fifa2026-format-bracket_2026-06-15.md)
(format + bracket); [methodology_match-outcome-models_2026-06-15.md](methodology_match-outcome-models_2026-06-15.md);
[methodology_market-implied-and-devig_2026-06-15.md](methodology_market-implied-and-devig_2026-06-15.md);
[methodology_montecarlo-bracket-sim_2026-06-15.md](methodology_montecarlo-bracket-sim_2026-06-15.md);
[methodology_uncertainty-and-selection-bias_2026-06-15.md](methodology_uncertainty-and-selection-bias_2026-06-15.md);
audit trail [audit_trail_2026-06-15_research-docs.md](../audits/audit_trail_2026-06-15_research-docs.md).

**Why simulation (not product-of-marginals).** Advancement events are dependent:
within-group teams compete for the same slots (negative association), and two
QF-targeted teams in the same bracket quadrant are **mutually exclusive** for a QF
berth. Only a full Monte-Carlo of the bracket yields the true joint object; any
labelled combination's joint probability is its empirical co-occurrence frequency
across replicates.

**Reproducibility contract (applies to EVERY for-record phase below).** Each
artifact-producing run emits the full 13-field ReproLog (field spec per the
`emit-repro-log` skill) at [logs/reproducibility/](../../logs/reproducibility/),
carrying at minimum: git HEAD, project-venv pip-freeze SHA-256, dataset
checksum(s), **RNG seed**, **model_hash**, the **consumed reach-tensor SHA** (for
phases downstream of P4), and **`config_resolved_sha256` = the P0.3-frozen
design.md SHA-256**. The headline phases **P6 and P8 enumerate the full upstream
triple — tensor SHA + model_hash + config_resolved_sha256 — explicitly**, mirroring
P4, so the result is bound to the verified tensor and frozen design.

- **Seed source of record.** All RNG seeds derive from a single `seed_root` frozen
  in design.md (P0.3); each stochastic sub-run (P0.4 pilot, P4 sim, P5 selection
  draw, P6 bootstrap / parameter resample) uses a counter/hash derivation of
  `seed_root`, and every derived seed is enumerated in design.md and logged — no
  scattered seed literals.
- **State-equality gate.** The post-P4/P5 pilot's `model_hash` and
  `config_resolved_sha256` must equal the for-record P6 values, else re-pilot.
- **Provenance commits.** Each phase that lands a tracked artifact commits it via
  `/commit-with-provenance` with the phase-appropriate `--role`
  (idea/prose/code/audit); `--role=multi` is reserved for the final aggregate
  delivery commit. No for-record phase starts unless the live design.md SHA equals
  the P0.3-frozen value.

`design.md` (P0.3) and [data/_manifest.json](../../data/_manifest.json) (P1) are the
two provenance artifacts this contract depends on; both are produced by the early
phases and do not yet exist at plan time.

---

## Phase gates (dependency order)

```
P0 (verify + pre-register) ─▶ P1 (data+venue) ─▶ P2 (probability layer, joint WF)
        │                                                │
        │                                                ▼
        │                                        P3 (calibration + source select)
        │                                                │
   P0.1 BLOCKING (FIFA-primary diff) ───────────────────┐│
                                                         ▼▼
                          P4 (sim engine) ─▶ P5 (optimize) ─▶ P6 (uncertainty)
                                   │                              ▲
                                   └─ reach tensor ─▶ [PILOT run] ┘  (sizes N)
                                                                                   
                          P6 ─▶ P7 (validate) ─▶ P8 (deliver)
```

The **[PILOT run]** consumes the **P4 reach tensor** (and the same model_hash /
design.md SHA as the for-record run) to estimate the variances/covariances that
size N for P6.

Acyclic. P0.1 (bracket verification) and P0.3 (pre-registration) gate every
for-record run. The **pilot** is *specified* at P0.4 but *executed* only after
P4/P5 exist (it needs the reach tensor), feeding P6 N-sizing before the for-record
full run.

---

## P0 — Verification preconditions & pre-registration  *(BLOCKING)*

- **P0.1 FIFA-primary bracket verification (human-in-loop, BLOCKING).** Diff
  research-note §2.1–§2.4 (R32 wiring, R16/QF feeds, quadrant/half partitions)
  **cell-by-cell** against the FIFA Competition Regulations / official bracket PDF.
  The fetcher hit HTTP 403; secondary cross-checking alone already missed one
  SF-wiring error (audit finding C1). **Engine must not run for record until this
  passes.**
- **P0.2 Annex C ingestion.** Load the full 495-row (C(12,8)) third-place
  assignment table from the FIFA primary. Unit tests: every row assigns exactly the
  8 qualifying groups' third-placed teams; each respects the per-slot eligibility
  table; the 3 anchor rows (No.1/2/495) match. (493 interior rows currently
  unreproduced — audit finding M2.)
- **P0.3 Pre-registration (`pre-register-hypothesis` → design.md, SHA-256 frozen).**
  Freeze **before** any N-sizing/optimization run:
  - objective + label assignment;
  - the **decision-loss function** over choosing a sub-optimal combination
    (committed form + parameters — NOT a "confidence-or-loss" disjunction; the
    N-sizing target is derived from this loss, audit minor);
  - the N-sizing rule (multiplicity-adjusted max-statistic, P6);
  - model family, de-vig method, primary-source decision rule;
  - the **calibration corpus = prior tournaments/qualifiers** and the explicit
    **cross-tournament transfer (stationarity) assumption** with its sensitivity
    plan (no 2026 outcomes exist at decision time — audit critical);
  - the walk-forward scheme and the **purge/embargo window**, defined by a
    **two-pass rule** to avoid the embargo←ξ←folds circularity (audit R2): pass 1
    freezes a *conservative upper-bound* embargo from the **maximum** admissible
    time-decay half-life on the ξ grid and the longest rolling-form window, and the
    CV folds that select ξ are built with that bound; pass 2 verifies ex post that
    the selected ξ does not exceed the bound (else re-run with a larger embargo).
    The bound and the realized ξ are both logged.
  design.md SHA-256 recorded; gates all downstream `config_resolved_sha256`.
- **P0.4 Pilot protocol (specify, do not run).** Freeze in design.md the pilot
  (N₀ replicates, seed source) that will estimate variances/**covariances** for P6
  N-sizing. The pilot is **executed** as a gated sub-run after P4/P5 are built and
  P0.1 passes (it requires the reach tensor); it logs its own RNG seed and emits a
  ReproLog (audit major/minor).

**Exit:** P0.1 passes; Annex C tests green; design.md frozen + hashed; ReproLog.

## P1 — Data ingestion, venue map & provenance

- **Inputs.** Final group draw (12 groups A–L, drawn 5 Dec 2025) and fixture list;
  **per-match venue (city/country)** from the official schedule; historical
  international results (model fit + calibration backtest); market data (outright +
  stage-advancement props) for anchoring/validation; host nations (USA/MEX/CAN).
- **Venue is a fixture-level map, not a flag** (audit major): record, per match, the
  venue country so P4 can apply the host term **only** when a participating team's
  nation hosts that specific venue (neutral otherwise).
- **Provenance.** [data/_manifest.json](../../data/_manifest.json) per-file SHA-256;
  vendor + snapshot date; coverage/survivorship notes (quant-rules mandate). Emit
  the full ReproLog for the ingestion run.
- **Time-series integrity.** Every feature computable at time *t* from data
  available at *t*; record the odds/ratings **snapshot date**; no look-ahead.

**Exit:** manifest + venue map written + SHA-checked; snapshot date logged; ReproLog.

## P2 — Probability layer  *(single joint walk-forward block — breaks the P2/P3 cycle)*

Estimated on the **same** walk-forward folds (purge+embargo per P0.3) so there is no
circular dependency between de-vig output and model anchor weight (audit major):

- **P2.1 De-vig market probabilities.** Shin (1993) primary (most accurate per
  Štrumbelj 2014); power (Clarke et al. 2017) and proportional as alternatives.
- **P2.2 Match-outcome model fit.** Dixon–Coles bivariate Poisson with τ-correction
  **and** the diagonal-inflated variant (admits the negative low-score dependence
  DC captures — audit finding M3); Elo-logistic baseline. Both identification
  constraints (mean log-attack = mean log-defence = 0). Report the estimated
  sign/magnitude of ρ (DC) / λ₃ (bivariate Poisson).
- **P2.3 Market-anchor weight** selected on the same folds (consumes P2.1 output).
- **Tuning (no magic numbers).** Time-decay half-life, dependence structure, host
  effect, anchor weight — all by walk-forward CV / predictive log-likelihood / IC;
  never k-fold, never hand-set. Embargo value logged once ξ is fixed.

**Exit:** selected model serialized to [artifacts/models/](../../artifacts/models/)
with its **weight SHA-256 = model_hash**; tuning + CV evidence + dependence sign
logged; ReproLog emitted carrying model_hash.

## P3 — Calibration & primary-source selection

- **Corpus.** Prior tournaments/qualifiers ONLY — the 2026 tournament is unplayed,
  so there are **no 2026 advancement outcomes** to calibrate on (audit critical).
- **Diagnostics.** Reliability diagrams + out-of-sample log-loss / Brier on the
  historical walk-forward corpus, for the structural model and the de-vigged odds.
  A de-vigged advancement prop may serve as a **direct marginal only if** it passes
  its own reliability holdout on the historical corpus (thin-prop caveat).
- **Transfer.** The cross-tournament stationarity assumption (P0.3) is tested via
  sensitivity to corpus window / format-era weighting; flagged as the dominant
  unverifiable assumption.
- **Decision.** Choose model vs market vs blend by historical held-out log-loss, per
  the rule frozen in P0.3.

**Exit:** calibration report; primary source selected per pre-reg rule; ReproLog.

## P4 — Bracket simulation engine  *(gated on P0.1/P0.2)*

- **Encode.** Group stage (3/1/0 points; FIFA tie-break ladder), R32 wiring, Annex C
  third-place routing, R16/QF feeds, quadrant/half partitions — all from the
  **verified** P0 structures. Per-match venue → host-term rule from P1.
- **Knockout resolution.** Extra time as an explicitly-stated assumption — estimate
  the empirical ET/regulation scoring-rate ratio from historical knockouts **or**
  carry a sensitivity range (audit finding M4). Penalties — empirical basis or
  strength-conditioned model + sensitivity, not an unjustified coin (audit M5).
- **Output.** Boolean reach tensor R[sims, teams, {R16, QF}], **persisted to
  [artifacts/runs/](../../artifacts/runs/) with its SHA-256 recorded** and referenced
  by P5/P6 (audit major). Seeded RNG (seed logged); ReproLog carrying seed +
  model_hash + tensor SHA + `config_resolved_sha256`.
- **Tests.** Structural unit tests (each sim routes exactly 24+8=32 to R32; thirds
  routed per Annex C); **pit-canary** leakage test on the upstream feature/estimation
  pipeline (perturb a post-boundary label, assert no train-side leakage).

**Exit:** engine tests green; pit-canary passes; reach tensor materialized + hashed.

## P5 — Combination optimization

- **Compute.** From the reach tensor, the joint co-occurrence frequency p̂_C for
  every labelled (2×R16, 2×QF) distinct-team combination (vectorized over the
  boolean tensor; no per-combination re-simulation).
- **Feasibility screen (scenario-aware — audit major).** Mark **exact 0** ONLY pairs
  that are same-quadrant under **every** admissible Annex-C realization — i.e.
  fixed-slot teams (group winners/runners-up whose quadrant is invariant). For pairs
  involving **third-placed** teams, the R32 slot — hence quadrant — is **random
  across replicates** (Annex C depends on which 8 groups supply thirds), so their
  joint-QF probability is genuinely positive-but-small and must be **resolved by N**
  (P6), not screened to zero. The P4 "same-quadrant ≈ 0" unit test is conditioned on
  fixed-slot teams only.
- **Select.** Argmax. Rather than a fixed top-K (a deferred magic number, audit R2
  minor), retain the **within-error indistinguishability set** — every combination
  not separable from the leader under the MC-honest + parameter-honest,
  multiplicity-adjusted error band defined in P6; this membership rule is
  pre-registered in design.md (P0.3).

**Exit:** ranked combination table (provisional) + indistinguishability set; ReproLog.

## P6 — Uncertainty & selection-bias control

- **Pilot N-sizing.** From the executed pilot (P0.4 protocol, run post-P4/P5),
  estimate Var(J₁), Var(J₂), and **Cov(J₁,J₂)** whose **sign is not assumed** — for
  genuine top-2 competitors the structural negative association makes Cov<0 (larger
  required N) the likely case (audit finding R2-1). Size N against a
  **multiplicity-adjusted** separation to the k-th nearest competitor via the
  dependence-aware **max-statistic / bootstrap-of-the-maximum** (primary;
  Šidák/Bonferroni as conservative bounds), at the loss target frozen in P0.3 — a
  max-of-many, not a top-2, problem.
- **MC error.** Binomial / paired-difference SE with the empirical Cov sign.
- **Bootstrap CI.** Resample simulation rows for the selected p̂_C (Efron–Tibshirani).
- **Parameter-honest re-estimation (dominant uncertainty).** Select under one
  strength draw, **re-evaluate under independently resampled strength draws**
  (bootstrap/posterior) or a fresh disjoint walk-forward fit — row-splitting alone
  corrects only the MC winner's-curse, not parameter-driven selection bias
  (audit finding M6).
- **Reproducibility.** Each stochastic sub-run (pilot, bootstrap CI, parameter
  resample) logs its **own RNG seed** and emits a ReproLog (audit critical).

**Exit:** N justified + logged; in-search, MC-honest, and parameter-honest p̂ + CIs
for the selected combination; ReproLogs emitted, each enumerating the consumed
tensor SHA + model_hash + config_resolved_sha256.

## P7 — Validation

- **External calibration.** Compare simulated marginal advancement probabilities to
  an independent source (second bookmaker / public model); Brier/log-loss.
- **Structural sanity.** Confirm fixed-slot same-quadrant QF pairs return ≈0; confirm
  third-placed-team pairs return resolved small positives, not screened zeros.
- **Assumption-stability gate (audit minor).** Report the selected combination and
  top-K under the ET-ratio CI endpoints and under fair-coin vs strength-tilted
  penalties. If the argmax is **not stable** across this range, P8 ships a **SET**,
  not a single winner.
- **Realized-outcome backtest (only here do data-snooping tests apply).** If framing
  the rule as a strategy family across **historical tournaments**, apply White 2000
  Reality Check / Hansen 2005 SPA (registered gate) / Ledoit–Wolf 2008 pairwise — on
  **realized** outcomes, never on within-model simulation ranking (audit finding C2).

**Exit:** calibration within tolerance; structural + stability checks pass; ReproLog.

## P8 — Delivery

- **Artifacts (`deliver-results`).** Ranked top-K table with in-search, MC-honest,
  and parameter-honest p̂ + CIs; the selected 4-team combination (2 R16 + 2 QF) — or
  the stability set if the argmax is not robust — and its runner-up set; calibration
  + sensitivity figures.
- **Reproducibility.** Final aggregate ReproLog enumerating the tensor SHA +
  model_hash + config_resolved_sha256 of the result; commit via
  `/commit-with-provenance` (`--role=multi`); AI-assistance statement (ICMJE 2026).

**Exit:** report card + workbook rendered; provenance commit landed.

---

## Risk register

| Risk | Severity | Mitigation | Phase |
|------|----------|------------|-------|
| Bracket / Annex C wiring error (silent corruption) | Critical | P0.1 FIFA-primary diff + P4 structural unit tests | P0/P4 |
| No 2026 outcomes → cross-tournament transfer | Critical | Historical calibration corpus + pre-registered stationarity assumption + sensitivity | P0.3/P3 |
| Parameter/model uncertainty into 10^6-way argmax | High | Parameter-honest re-estimation; multiplicity-adjusted N | P6 |
| Third-placed-team quadrant randomness | High | Scenario-aware feasibility screen; resolve by N, not exact-0 | P5/P6 |
| Headline result not replayable | Critical | ReproLog+seed at every stochastic phase; model_hash + tensor SHA + design.md SHA threaded | all |
| Thin-prop mis-calibration | Medium | Reliability holdout on historical corpus before prop-as-marginal | P3 |
| ET / penalty functional-form assumptions | Medium | Empirical estimate or sensitivity + stability gate | P4/P7 |
| Look-ahead / leakage | High | Walk-forward + parameterized purge/embargo; pit-canary | P2/P4 |
| Selection / winner's-curse | High | Pre-registered decision-loss; honest held-out + parameter-honest p̂ | P0/P6 |

## Deferred-decision register (frozen in design.md at P0.3)

Time-decay half-life · dependence structure · host effect · market-anchor weight ·
de-vig method · primary probability source · decision-loss form + parameters ·
N-sizing target · multiplicity adjustment · purge/embargo window · calibration
corpus + transfer assumption · ET scoring-rate ratio · penalty model.
**None hand-set; each selected by CV/IC/walk-forward or frozen pre-registration.**

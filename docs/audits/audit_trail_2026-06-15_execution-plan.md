# Audit Trail — Phased Execution Plan

**Deliverable:** [plan_phased-execution_2026-06-15.md](../methodology/plan_phased-execution_2026-06-15.md)
**Date:** 2026-06-15 · **Loop:** audit-remediate-loop (cap 3 rounds)
**Auditors:** `quant-auditor` (method/sequence), `reproducibility-verifier`
(replay-by-construction), `format-auditor` (compliance).

---

## Round 1

| ID | Severity | Auditor | Location | Issue | Disposition |
|----|----------|---------|----------|-------|-------------|
| Q-C1 | critical | quant | P3/P0.3 | Calibration gated on a "reliability holdout"/held-out log-loss, but the 2026 tournament is unplayed — no resolved 2026 outcomes exist. | **FIXED R1.** Calibration corpus set to prior tournaments/qualifiers; cross-tournament transfer (stationarity) assumption pre-registered (P0.3) with sensitivity plan (P3). |
| R-C1 | critical | repro | P6 | Headline-result phase emits no ReproLog and logs no RNG seed for its stochastic sub-runs. | **FIXED R1.** P6 emits a ReproLog and logs a seed per sub-run (pilot, bootstrap CI, parameter resample). |
| R-C2 | critical | repro | P0.3/all | `config_resolved_sha256` (frozen design.md SHA) never threaded into phase ReproLogs; result not bindable to pre-registration. | **FIXED R1.** Threaded into every for-record ReproLog; engine start gated on live==frozen SHA. |
| Q-M1 | major | quant | P2→P3 | Circular dependency: P2 anchor weight needs the de-vig output produced in P3. | **FIXED R1.** P2 restructured as one joint walk-forward block (P2.1 de-vig / P2.2 fit / P2.3 anchor) on the same folds; graph acyclic. |
| Q-M2 | major | quant | P0.4/P6 | Pilot needs the engine (P4/P5) but sits in the P0 precondition phase. | **FIXED R1.** Pilot *specified* at P0.4, *executed* post-P4/P5 (needs reach tensor), feeding P6. |
| Q-M3 | major | quant | P1/P4 | Per-match venue never ingested; host term is per-venue-nation, not a 3-element flag. | **FIXED R1.** P1 ingests a fixture-level venue map; P4 applies host term only when a participating team's nation hosts that venue. |
| Q-M4 | major | quant | P5/P4 | Third-placed teams' quadrant is random across Annex-C realizations, so the exact-0 same-quadrant screen is invalid for them. | **FIXED R1 (plan) + R3 (source doc).** P5 screens exact-0 only for fixed-slot (quadrant-invariant) teams; third-placed pairs resolved by N. |
| Q-M5 | major | quant | P2/P4 | Purge/embargo window unparameterized (a tunable with no selection rule). | **FIXED R1, refined R3.** Parameterized as a function of feature horizons; two-pass conservative-bound rule added R3 (see R2-Q2). |
| R-M1 | major | repro | P2/P3/P5/P7 | Four artifact-producing phases emit no ReproLog. | **FIXED R1.** ReproLog added to each. |
| R-M2 | major | repro | P2 | model_hash not captured. | **FIXED R1.** P2 serializes model to artifacts/models/ + records weight SHA-256 = model_hash. |
| R-M3 | major | repro | P4 | Reach tensor not hashed; downstream binding impossible. | **FIXED R1.** Tensor persisted to artifacts/runs/ with recorded SHA referenced by P5/P6. |
| minors | minor | quant/repro/format | various | ET/penalty stability gate; decision-loss vs confidence disjunction; pilot seed/ReproLog; per-phase provenance roles; backtick paths; ellipsized filenames. | **FIXED R1** (stability gate P7; decision-loss committed P0.3; per-phase roles; markdown links; full filenames). |

**Round-1 residual (auditors):** dominant risk = cross-tournament transfer (no 2026 outcomes) + the external FIFA-primary verification blocker.

---

## Round 2 (focused re-audit of Revision 2)

| ID | Severity | Auditor | Location | Issue | Disposition |
|----|----------|---------|----------|-------|-------------|
| R1 criticals/majors | — | quant + repro | — | Confirmed closed at specification level. | Verified. |
| R2-Q1 | major | quant | plan P5/P7 vs MC-sim §4/§6 | Plan's fixed-slot-only screening fix NOT propagated to the cited MC-sim doc, which still screens any same-quadrant pair to exact-0 + excludes from argmax. | **FIXED R3.** MC-sim §4 and §6 amended to condition the exact-0 screen on quadrant-invariant teams; third-placed pairs never excluded. |
| R2-Q2 | major | quant | P0.3/P2 | embargo←ξ←folds ordering loop (ξ chosen by CV needing embargoed folds; embargo defined from ξ). | **FIXED R3.** Two-pass rule: conservative upper-bound embargo builds folds; verify ex post ξ ≤ bound, else re-run. |
| R2-R1 | major | repro | P6/P8 | Headline ReproLogs don't enumerate the carried upstream triple (tensor SHA + model_hash + config_resolved_sha256) the way P4 does. | **FIXED R3.** Contract + P6/P8 exits now enumerate the triple explicitly. |
| R2-Q3 | minor | quant | P5/P6 | top-K is an unbound magic number. | **FIXED R3.** K replaced by the pre-registered within-error indistinguishability set. |
| R2-Q4 | minor | quant | diagram | Pilot's P4 reach-tensor prerequisite not edge-rendered. | **FIXED R3.** Diagram annotated with the reach-tensor→pilot edge. |
| R2-R2 | minor | repro | P6/P0.4 | No single seed-source-of-record; P5 selection-draw seed unlogged. | **FIXED R3.** `seed_root` in design.md with counter/hash derivation; all derived seeds enumerated + logged. |
| R2-R3 | minor | repro | P0.4/P6 | No equality gate binding the post-P4/P5 pilot's engine/model state to the for-record run. | **FIXED R3.** State-equality gate (pilot model_hash + config SHA == for-record) added. |
| R2-R4 | minor | repro | contract | 13 ReproLog fields not enumerated; manifest/design.md absent on disk. | **FIXED R3.** Field spec referenced; design.md (P0.3) + data/_manifest.json (P1) noted as early-phase deliverables. |

---

## Round 3 (remediation — lead agent, cap reached)

All R2 findings remediated:
- MC-sim methodology §4/§6 amended (Q2-Q1 propagation): exact-0 screen restricted to
  quadrant-invariant teams; third-placed pairs resolved by N.
- Plan: two-pass embargo (R2-Q2); within-error set replaces top-K (R2-Q3); diagram
  pilot edge (R2-Q4); contract + P6/P8 carry the upstream triple (R2-R1);
  seed_root source-of-record + state-equality gate (R2-R2/R3); field-spec +
  deliverable note (R2-R4).

No further audit round permitted (3-round cap).

---

## Final residual risk (surfaced per cap policy)

1. **FIFA-primary verification (BLOCKING, external).** Carried from the research
   phase: bracket map + Annex C corroborated only on secondary sources (HTTP 403).
   Human cell-by-cell diff is a precondition before any for-record engine run.
2. **Cross-tournament transfer (stationarity).** The entire calibration/de-vig/anchor
   stack rests on historical tournaments — no 2026 outcomes exist at decision time.
   Mitigated by the pre-registered sensitivity plan (P0.3/P3) but fundamentally
   unverifiable until the tournament is played; this is the dominant epistemic limit.
3. **Round-3 edits not independently re-audited** (cap reached). The MC-sim §4/§6
   propagation and the six plan edits were verified by the lead agent only. Low risk
   (surgical, spec-level).
4. **Provenance artifacts not yet materialized.** design.md and data/_manifest.json
   are produced at P0/P1; full ReproLog field-completeness is verifiable only once
   they exist — expected for a pre-execution plan.

**Exit:** loop exited at the 3-round cap. No open critical or major findings on the
plan; residual 1 is an external precondition, residual 2 an irreducible epistemic
limit, residuals 3–4 are process/sequencing notes carried into execution.

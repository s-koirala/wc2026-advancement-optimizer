# Audit Trail — Research Documentation

**Deliverable:** research/methodology documentation for `wc2026-advancement-optimizer`
**Date:** 2026-06-15
**Loop:** audit-remediate-loop (cap 3 rounds; [arXiv 2511.00751](https://arxiv.org/abs/2511.00751))
**Artifacts under audit:**

- `docs/research_notes/research_fifa2026-format-bracket_2026-06-15.md` (R)
- `docs/methodology/methodology_match-outcome-models_2026-06-15.md` (MM)
- `docs/methodology/methodology_market-implied-and-devig_2026-06-15.md` (MD)
- `docs/methodology/methodology_montecarlo-bracket-sim_2026-06-15.md` (MC)
- `docs/methodology/methodology_uncertainty-and-selection-bias_2026-06-15.md` (MU)
- `docs/literature/literature_references_2026-06-15.md` (L)

**Auditors (parallel specialist ensemble — Mixture-of-Agents, [Wang et al. 2024](https://arxiv.org/abs/2406.04692)):**
`literature-check`, `quant-auditor`, `format-auditor`.

---

## Round 1

| ID | Severity | Auditor | Location | Issue | Disposition |
|----|----------|---------|----------|-------|-------------|
| C1 | critical | literature-check | R §2.3/§2.4 | SF pairing documented as SF101=W97×W99 / SF102=W98×W100; cited source gives SF101=W97×W98 / SF102=W99×W100. §2.3 quadrants and §2.4 halves mutually inconsistent. Corrupts same-half/quadrant mutual-exclusivity logic. | **FIXED R1.** Corrected SF wiring; halves recomputed Half-1={QF97,QF98}={73,74,75,77,81,82,83,84}, Half-2={QF99,QF100}={76,78,79,80,85,86,87,88}; §2.3/§2.4 reconciled. Re-confirmed verbatim vs source in R1 remediation. |
| C2 | critical | quant-auditor | MU §5 | White 2000 / Hansen 2005 / Ledoit–Wolf 2008 misapplied as multiple-testing correction over the model's OWN simulation replicates — circular (no realized out-of-sample loss). | **FIXED R1.** §5 rewritten: separated (a) MC-distinguishability (binomial/paired SE + bootstrap, max-statistic framing) from (b) model calibration (log-loss/Brier vs realized); White/Hansen/Ledoit–Wolf re-scoped to realized-outcome backtest only. Citations retained. |
| M1 | major | literature-check | R §1–§4 | FIFA primary never machine-fetched (HTTP 403); every `[T2] FIFA primary of record` tag overstates evidence tier. | **FIXED R1.** Tags demoted to `[T-sec; FIFA-primary verification PENDING]`; cell-by-cell FIFA diff elevated to a BLOCKING PRECONDITION. |
| M2 | major | literature-check | R §3 | Annex C anchor rows (No.1/2/495) sourced from Wikipedia mirror only; 493 interior rows unreproduced. | **FIXED R1.** Anchor rows marked verification-gap; interior-row ingestion + validation rule stated. Residual external blocker (see below). |
| M3 | major | quant-auditor | MM §4 | Bivariate-Poisson λ₃ (Cov≥0) presented as substitutable with Dixon–Coles ρ (admits Cov<0). | **FIXED R1.** Sign restriction stated; diagonal-inflated bivariate Poisson added as like-for-like DC competitor; selection table must report sign of ρ/λ₃. |
| M4 | major | quant-auditor | MC §5 | Extra-time 30/90 linear rescale is a hand-set functional form presented as "model-derived". | **FIXED R1.** Reframed as stated stationary-intensity assumption; empirical ET/regulation ratio or sensitivity analysis required; `# justify:` anchor added. |
| M5 | major | quant-auditor | MC §5 | Penalty shootout fair-coin is an unjustified parameter. | **FIXED R1.** Requires empirical basis (shootout literature / strength-conditioned model) + sensitivity; `# justify: 0.5` anchor added. |
| M6 | major | quant-auditor | MU §3/§4.2 | Bootstrap/data-split captures only MC error; claimed to address selection bias over ~10^6 combinations under parameter uncertainty. | **FIXED R1.** Stated row-split corrects only MC winner's-curse; honest re-estimation moved to parameter-uncertainty layer (select under one strength draw, re-evaluate under independent draws / disjoint walk-forward fit). |
| M7 | major | quant-auditor | MU §2 | Confidence level unspecified (deferred magic number); N sized on top-2 gap, ignoring max-of-many multiplicity. | **FIXED R1.** Confidence/decision-loss pre-registered in design.md; N sized against multiplicity-adjusted separation to k-th nearest competitor. |
| m1–m? | minor | all | various | β semantics + identification constraints; prop-calibration hedge; same-quadrant QF feasibility; notation/tier-label parity; group-stage/duration source-tier tags. | **Cheap minors FIXED R1** (β, prop hedge, QF feasibility, Clarke tier-label, notation). Pure-cosmetic source-tier nits accepted as-is. |

**Round-1 residual risk (auditors):** citation layer clean (all 13 references resolve, attributions correct); material residual confined to the FIFA-primary verification gap (external 403 blocker).

---

## Round 2 (focused re-audit — MU re-scope)

| ID | Severity | Auditor | Location | Issue | Disposition |
|----|----------|---------|----------|-------|-------------|
| C2/M6/M7 closure | — | quant-auditor | MU §2/§3/§4/§5 | Confirmed properly closed and statistically sound, not merely reworded. | Verified. |
| R2-1 | major | quant-auditor | MU §2 (l.47–49) | **NEW defect introduced by R1 edit:** claims top-2 indicators positively correlated ⇒ paired SE smaller. Sign of Cov(J₁,J₂) is not known a priori; structural §4 dependence (within-group competition, same-quadrant QF exclusivity) makes Cov<0 likely ⇒ paired SE *larger* ⇒ N *undersized*. | **FIXED R3.** Replaced with sign-agnostic identity Var(J₁−J₂)=VarJ₁+VarJ₂−2Cov; sign estimated from pilot; negative-Cov (larger N) flagged as the likely case for genuine competitors. |
| R2-2 | minor | quant-auditor | MU §2(ii) | Multiplicity adjustment left as open disjunction (Šidák/Bonferroni/max-statistic). | **FIXED R3.** Dependence-aware max-statistic (bootstrap-of-the-maximum) designated primary; Šidák/Bonferroni reported only as conservative bounds; choice pre-registered. |
| R2-3 | minor | quant-auditor | MU §5/References | De-vig calibration cross-ref present in-text but not in References block. | **FIXED R3.** Added "Internal cross-references" subsection; confirmed MD §3 exists. |

---

## Round 3 (remediation of R2 findings — lead agent, cap reached)

All Round-2 findings (R2-1 major, R2-2/R2-3 minor) remediated by direct edit to MU. No further audit round permitted (3-round cap).

---

## Final residual risk (surfaced per cap policy)

1. **FIFA-primary verification gap (BLOCKING, external).** fifa.com returns HTTP 403 to automated fetchers, so the entire bracket map (R §2.1–§2.4) and the Annex C third-place assignment table (R §3) are corroborated only across secondary sources (Wikipedia knockout-stage, ESPN). The SF defect (C1) shows secondary cross-checking alone missed a wiring error. **A human must diff R §2.1–§2.4 + the full 495-row Annex C cell-by-cell against the FIFA Competition Regulations / official bracket PDF before the simulation engine is locked for record.** This is encoded as a blocking precondition in R.
2. **Annex C interior rows.** 493 of 495 rows not yet reproduced; must be ingested wholesale and validated (each row assigns exactly the 8 qualifying groups' thirds; respects the per-slot eligibility table; anchor rows match).
3. **Round-3 edits not independently re-audited.** The R2-1 covariance-sign fix and the two R3 minors were applied after the final permitted audit round; logic verified by the lead agent but not by an independent auditor. Low risk (surgical, single-file).
4. **Dominant uncertainty is model/parameter risk** (strength estimation + de-vig choice + ET/penalty assumptions) propagating into a ~10^6-way argmax; within-model MC error bars do not reveal it. The parameter-honest re-estimation (MU §4.2) and pre-registered multiplicity-adjusted N (MU §2) are the mitigations, to be implemented in the execution phase.

**Exit:** loop exited at the 3-round cap. No open critical or major findings on the documentation itself; residuals 1–2 are external-verification preconditions, residual 3 is a process note, residual 4 is carried into the execution plan.

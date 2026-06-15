# Audit Trail — Match-Stream Recalibration (research + plan)

**Date:** 2026-06-15 · **Loop:** audit-remediate-loop (cap 3 rounds).
Two audited deliverables: the external-validity **research** notes, and the
**recalibration plan**.

## A. Research round

**Artifacts:** `research_matchstream-calibration`, `research_data-sources-and-params`,
`config/empirical_priors`. **Auditors:** `literature-check`, `quant-auditor`.

| ID | Sev | Auditor | Issue | Disposition |
|----|-----|---------|-------|-------------|
| L1 | major | lit | Štrumbelj 2014 DOI wrong | **Fixed** → 10.1016/j.ijforecast.2014.02.008 |
| L2 | major | lit | Time-decay half-life 1096 d attributed to Ley but unconfirmed (500 d also appears) | **Fixed**: both flagged candidate anchors; H **CV-selected** over a grid, default null |
| L3–L7 | minor | lit | Constantinou-Fenton article no.; Brown-Durbin-Evans pages; Groll arXiv≠JQAS preprint; Pollard DOI; SPI primary-unavailable | **Fixed** |
| (confirmed) | — | lit | martj42 dataset (CC0, header, ~49,398 rows, URL), most DOIs, σ-200-vs-estimation distinction | verified correct |
| Q1 | major | quant | Point-in-time leakage: rating must be `R(t⁻)`; purge/embargo; invariance test | **Fixed** (note §5b.1) |
| Q2 | major | quant | 2026 Elo snapshot is post-hoc → forecast-time-only; recompute history | **Fixed** (note §5b.2) |
| Q3 | major | quant | Tuning-on-test → nested walk-forward CV | **Fixed** (note §5b.3) |
| Q4 | major | quant | OLS CUSUM wrong for Poisson MLE → GLM/ML fluctuation tests + family-wise control | **Fixed** (note §4.3) |
| Q5–Q7 | minor | quant | rating-sufficiency diagnostic; σ→Glicko-2 RD (drop scalar); market-anchor isolation | **Fixed** (§4.4, §5b.5, §5b.4) |

## B. Plan round

**Artifact:** `plan_recalibration_2026-06-15.md`. **Auditors:** `quant-auditor`,
`reproducibility-verifier`.

| ID | Sev | Auditor | Issue | Disposition |
|----|-----|---------|-------|-------------|
| PC1 | **critical** | quant | R4 go/no-go gate had no inferential test ("beats market" undefined) | **Fixed**: Ledoit–Wolf studentized block-bootstrap paired test, lower-CI ≥ 0, pre-registered |
| PC2 | **critical** | quant | Calibration tolerance unquantified / not pre-registered | **Fixed**: GBR-2007 consistency-band test + numeric tolerance frozen at R0 |
| PQ1 | major | quant | Embargo qualitative on infinite-memory ratings | **Fixed**: embargo = k·H (residual weight < ε), frozen; disjointness test |
| PQ2 | major | quant | Live ratings not frozen at a single cutoff → in-tournament leakage | **Fixed**: ratings/RD frozen at pre-tournament cutoff; reach-tensor invariance test |
| PQ3 | major | quant | ET/penalty DGP dropped | **Fixed**: dedicated P6/P7 sensitivity axis, not fitted into θ |
| PQ4 | major | quant | Glicko-2 RD not point-in-time | **Fixed**: RD(t⁻) under same purge/embargo; frozen-cutoff RD for live |
| PR1 | major | repro | Recompute determinism: day-granular dates, undefined intra-day order | **Fixed**: total sort key (date,home,away) + determinism unit test + serialized series SHA |
| PR2 | major | repro | R3/R4 stochastic sub-runs lack seed_root derivation | **Fixed**: derived-seed table in design_H002; logged fold boundaries |
| (minors) | minor | both | RD multiplier grid; phase-diagram back-edge; host-term transport; dataset pin → non-null manifest fields + CI + eol=lf; θ serialization + ReproLog triple + state-equality gate | **Fixed** (addendum) |

## Exit

No open critical or major findings on either the research or the plan. Both loops
exit at Round 1 (criticals remediated; closure recorded above). The **irreducible
residual** — tournament-boundary DGP drift undetectable by any match-stream
diagnostic — is carried into execution as a sensitivity-bounded, explicitly-stated
limit on the live WC2026 magnitudes.

**Next:** execute R0–R7 (design_H002 → ingest → point-in-time ratings → nested-CV
θ fit → OOS validation gate → plug into engine → re-run P4–P8), itself
audit-remediated.

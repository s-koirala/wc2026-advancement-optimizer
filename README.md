# WC2026 Advancement Optimizer

A rigorously-audited Monte-Carlo forecaster for the 2026 FIFA World Cup. It estimates
each team's probability of reaching the Round of 16 and Quarter-final, finds the 4-team
combination that maximizes the **joint** advancement probability, recalibrates the match
model on ~49k real international matches, and runs an honest **expected-value** wagering
analysis against the market.

The distinguishing feature is not the forecast — it is the **discipline**: every phase
was put through a multi-agent **audit-remediate loop** (independent statistical, code,
and reproducibility auditors), and the project reports what the rigor forced, including
**negative results**, rather than a tidy answer.

> **Status: PROVISIONAL / analysis-only.** No bet is ever placed. Magnitudes are
> for-record only at the match-model level; live-tournament numbers carry an explicit,
> irreducible caveat (below). See the [model card](docs/methodology/model_card_2026-06-15.md).

## Headline results

- **Most robust statement (heavily caveated):** **Spain, Argentina, France** carry the
  highest reach-Quarter-final point estimates — but they do **not** statistically
  separate from the chasing pack. Under proper *transitive* CI-overlap clustering the QF
  probabilities form essentially **one continuum** (an earlier "3 clean tiers" reading was
  an artifact of a non-transitive rule plus CIs that are a *tightness lower bound*; the
  audit caught and corrected it). The honest output is the graded list with intervals,
  not discrete tiers.
- **Joint-combination optimum:** R16 {Mexico, France} + QF {Spain, Argentina},
  p̂ ≈ 0.13 (calibrated) — but the Mexico leg is host-bias-inflated.
- **Recalibration:** a time-decayed weighted Dixon–Coles model fitted on the match
  stream **beats an Elo baseline out-of-sample** (log-loss 0.860 vs 0.882, bootstrap CI
  excludes 0) with a **diagonal reliability diagram** — externally-valid calibration that
  is impossible at the tournament level.
- **Wagering verdict: no actionable bet.** Against a sharp book (FanDuel), the model's
  apparent edges cluster on host teams where its crude home-field term is least
  trustworthy — most likely model bias, not market mispricing. The honest output is a
  graded, CI-tiered probability list, not a bet.

Deliverables: [report card](docs/reports/report_card_2026-06-15.md), figures in
[reports/figures/](reports/figures/), an Excel workbook + CSVs in [reports/](reports/).

## Methodology

Built and audited in phases:

1. **P0–P4** — verify the FIFA/ESPN bracket; ingest the draw, venues, and the full
   495-row Annex C third-place table (parsed + validated); a rating-anchored
   match-outcome model; a vectorised group→R32→R16 Monte-Carlo engine producing a
   *reach tensor*.
2. **P5–P8** — joint-combination optimization over the tensor; uncertainty
   (multiplicity-adjusted argmax + parameter-honest ensemble); validation; delivery.
3. **Recalibration (external validity)** — the estimand shifts from *tournaments*
   (non-stationary rosters, tiny sample) to the **match stream**: fit the
   rating→scoreline mapping on ~49,400 internationals with point-in-time, leak-free
   ratings; nested walk-forward CV; out-of-sample proper-score validation.
4. **Wagering** — EV/edge vs the de-vigged market, the simultaneous-Kelly framing, and
   the (X,Y) grid — landing on the no-actionable-bet verdict with the reasons stated.

Every phase has a frozen plan, a model/research note, and an **audit trail** under
[docs/audits/](docs/audits/). Reproduction order:
[reproduce_pipeline](docs/methodology/reproduce_pipeline_2026-06-15.md).

## Reproducibility

```bash
uv sync --frozen          # recreate the pinned environment (uv.lock)
uv run pytest -q          # test suite
# pipeline (PYTHONPATH=src): fetch_match_stream -> run_fit -> run_recalibrated
#   -> run_analysis -> run_wagering -> run_tierlist -> make_*_figure
```

Determinism is seeded; every for-record run emits a 13-field ReproLog under
`logs/reproducibility/`; data inputs are pinned by SHA in `data/_manifest.json` (the raw
match CSV is pinned to an immutable GitHub commit).

## Limitations (stated, not hidden)

- **Irreducible:** tournament-boundary effects — squad cohesion, fatigue, knockout
  psychology, late injuries — are undetectable by any match-stream diagnostic.
- **Provisional model gates** not yet closed: a fitted (not fixed) home-field term — the
  root cause of the host bias — plus a true Glicko-2 rating-deviation, a GLM stationarity
  test, and reliability bands. The tier-list CIs use an under-perturbing RD proxy, so they
  are a tightness *lower bound*; under a true posterior the tiers likely collapse.
- **No actionable wagering edge** against a sharp book with thin single-tournament data;
  the parlay-edge thesis is unvalidatable without a historical odds archive.

## Layout

```
src/wc2026/        engine, match model, ratings, fit, optimize, uncertainty, odds, repro
scripts/           pipeline entrypoints (fetch / fit / simulate / analyze / wager / tier)
tests/             pytest suite
docs/              methodology, research notes, audit trails, report card, decisions
data/, artifacts/, reports/, logs/   data manifest, models, deliverables, repro logs
```

## AI-assistance statement (ICMJE 2026)

Developed with AI assistance (Claude / Anthropic) on idea, code, prose, and adversarial
audit, under human direction. AI is not an author. Reproducibility logs are under
`logs/reproducibility/`; audit trails under `docs/audits/`.

## License

[MIT](LICENSE).

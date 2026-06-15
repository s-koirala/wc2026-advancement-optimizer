"""Tier list with a parameter-honest-FLOOR CI ensemble — graded ranking, no magic cut.

Per team, P(reach R16) and P(reach QF) with a CI from a per-team RD-proxy ensemble
(re-simulate under per-team rating-deviation perturbations). Teams are tiered by
TRANSITIVE CI-overlap clustering: build a graph linking any two teams whose 95% CIs
overlap, and assign tiers = connected components ordered by mean. The de-vigged market
q is annotated where a quote exists, exposing the model's host-bias.

================================ CI-WIDTH CAVEAT ================================
The CIs here are a TIGHTNESS LOWER BOUND, not a true posterior interval. The per-team
RD-proxy perturbation injects sigma ~15 Elo (the std of recent Elo increments), whereas
the dispersion that actually governs which teams are distinguishable is the CROSS-TEAM
Elo SD ~152 across the 48 finalists — a ~10x larger scale. We perturb each rating by a
within-team noise proxy, NOT by the full rating uncertainty a proper Glicko-2 RD or a
Bayesian posterior would carry. CONSEQUENCE: the reported intervals are far too tight,
so the tiers are NOT robust. Under a true (wider) posterior RD the CIs would overlap
pervasively and BOTH markets most likely collapse to a SINGLE continuum (one tier). The
``tier_sensitivity`` field demonstrates this directly: widening every CI by a multiplier
lambda drives the tier count toward 1. Full Glicko-2 RD is deferred (documented gap).
================================================================================

PROVISIONAL / analysis-only.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

from wc2026 import engine, io_util, match_model, ratings, repro, tournament
from wc2026.names import HOSTS, SURVIVORS, WC_TO_FIFA_ALIAS
from wc2026.odds import devig_advancement

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
# justify: N_DRAWS/N_EACH are NOT tuned to a target CI width — the absolute width is
# already disclaimed as a lower bound (see CI-WIDTH CAVEAT), so calibrating these to a
# width would be meaningless. N_DRAWS=40 RD draws is an ensemble-stability choice (the
# tier ORDERING by posterior mean is stable across reseeds at this count); N_EACH=20k
# inner sims controls the per-draw marginal's binomial MC error (se ~ sqrt(p(1-p)/2e4)
# ~ 0.0035 at p=0.5). Endpoint MC error is NON-trivial: a 2.5%/97.5% percentile over
# only 40 draws has a wide sampling error, which COMPOUNDS the lower-bound caveat (the
# endpoints are themselves noisy, in addition to being too narrow in expectation).
N_DRAWS, N_EACH = 40, 20_000

# Short market keys used internally by this script, derived from the canonical SURVIVORS.
K_R16, K_QF = SURVIVORS["reach_r16"], SURVIVORS["reach_qf"]

CI_CAVEAT = (
    "CIs are a TIGHTNESS LOWER BOUND, not a true posterior. The per-team RD proxy injects "
    "sigma ~15 Elo vs the ~152 Elo cross-team SD across the 48 finalists (~10x under-"
    "perturbation), so the intervals are far too narrow and the tiers are NOT robust. Under "
    "a true posterior RD both markets most likely collapse to a single continuum (one tier); "
    "see tier_sensitivity. Full Glicko-2 RD is deferred."
)
HYBRID_CAVEAT = (
    "market q is a MODEL-MARKET HYBRID de-vig: the uncovered longshot tail is model-filled "
    "and each covered q is clamped to its vig-inclusive implied, so the model-vs-market gap "
    "is partly model-vs-itself (circularity)."
)
# CI half-width multipliers for the tier-collapse sensitivity (demonstrates non-robustness).
LAMBDA_GRID = (1.0, 1.5, 2.0, 5.0, 10.0)


def _tier(rows: list[dict], key: str, lam: float = 1.0) -> list[dict]:
    """Assign TRANSITIVE tiers by CI-overlap connected components.

    Build a graph whose nodes are teams and whose edges link any two teams whose 95% CIs
    overlap (after widening each CI half-width by ``lam`` about its mean). Tiers are the
    connected components, numbered 1.. in DESCENDING component-mean order, written to
    ``f"{key}_tier"`` on each row. This is TRANSITIVE (overlap is propagated through chains
    A~B~C), unlike an adjacent-gap rule, so the partition is well defined and order-free.

    Mutates and returns ``rows``. An empty ``rows`` returns ``[]`` (guarded).
    """
    if not rows:
        return rows
    mean = np.array([r[f"{key}_mean"] for r in rows], dtype=float)
    half = 0.5 * (np.array([r[f"{key}_hi"] for r in rows], dtype=float)
                  - np.array([r[f"{key}_lo"] for r in rows], dtype=float))
    lo = mean - lam * half
    hi = mean + lam * half
    # CIs i, j overlap iff lo_i <= hi_j and lo_j <= hi_i. Build the symmetric adjacency.
    overlap = (lo[:, None] <= hi[None, :]) & (lo[None, :] <= hi[:, None])
    n_comp, labels = connected_components(csr_matrix(overlap), directed=False)
    # Order components by descending mean so tier 1 is the strongest cluster.
    comp_mean = {c: mean[labels == c].mean() for c in range(n_comp)}
    rank = {c: t + 1 for t, c in enumerate(sorted(comp_mean, key=lambda c: -comp_mean[c]))}
    for i, r in enumerate(rows):
        r[f"{key}_tier"] = rank[labels[i]]
    return rows


def _n_tiers(rows: list[dict], key: str, lam: float) -> int:
    """Number of CI-overlap tiers at half-width multiplier ``lam`` (non-mutating)."""
    if not rows:
        return 0
    mean = np.array([r[f"{key}_mean"] for r in rows], dtype=float)
    half = 0.5 * (np.array([r[f"{key}_hi"] for r in rows], dtype=float)
                  - np.array([r[f"{key}_lo"] for r in rows], dtype=float))
    lo, hi = mean - lam * half, mean + lam * half
    overlap = (lo[:, None] <= hi[None, :]) & (lo[None, :] <= hi[:, None])
    n_comp, _ = connected_components(csr_matrix(overlap), directed=False)
    return int(n_comp)


def main() -> int:
    fitted = io_util.load_json(
        PROJECT / "artifacts" / "models" / "fitted_match_model.json",
        require=("b0", "b1", "rho"))
    recomp = io_util.load_json(
        PROJECT / "data" / "processed" / "team_elo_recomputed_2026.json",
        require=("elo",))["elo"]
    prov = io_util.load_json(
        PROJECT / "data" / "raw" / "international_results.provenance.json",
        require=("sha256",))
    series, _ = ratings.compute_elo_series(
        ratings.load_matches(PROJECT / "data" / "raw" / "international_results.csv"))
    rd_by_team = {}
    for r in series.itertuples(index=False):
        if not np.isnan(r.rd_home):
            rd_by_team[r.home_team] = r.rd_home
        if not np.isnan(r.rd_away):
            rd_by_team[r.away_team] = r.rd_away
    rd_default = float(np.nanmedian(list(rd_by_team.values())))

    base = tournament.load_tournament(PROJECT / "data")
    nm = base.teams
    elo = np.array([recomp[t] for t in nm], dtype=float)
    rd = np.array([rd_by_team.get(WC_TO_FIFA_ALIAS.get(t, t), rd_default) for t in nm])
    T = dataclasses.replace(base, elo=elo)
    model = match_model.MatchModel(b0=fitted["b0"], b1=fitted["b1"], rho=fitted["rho"])

    # RD ensemble: per-draw per-team marginals (TIGHTNESS LOWER BOUND — see CI-WIDTH CAVEAT).
    r16 = np.zeros((N_DRAWS, T.n_teams))
    qf = np.zeros((N_DRAWS, T.n_teams))
    for d in range(N_DRAWS):
        rg = np.random.default_rng(SEED_ROOT + 1000 + d)
        elo_d = np.maximum(elo + rg.normal(0.0, np.maximum(rd, 1.0)), 1.0)
        reach = engine.simulate(rg, model, dataclasses.replace(T, elo=elo_d), n_sims=N_EACH)
        r16[d] = reach[:, :, 0].mean(0)
        qf[d] = reach[:, :, 1].mean(0)

    # MODEL-MARKET HYBRID de-vig for annotation (see HYBRID_CAVEAT).
    board = io_util.load_json(
        PROJECT / "data" / "external" / "fanduel_advancement_odds_2026-06-15.json",
        require=("markets",))["markets"]
    mean_r16 = {nm[i]: float(r16[:, i].mean()) for i in range(T.n_teams)}
    mean_qf = {nm[i]: float(qf[:, i].mean()) for i in range(T.n_teams)}
    q_r16 = devig_advancement(board.get("reach_r16", {}), mean_r16, K_R16)
    q_qf = devig_advancement(board.get("reach_qf", {}), mean_qf, K_QF)

    rows = []
    for i, t in enumerate(nm):
        rows.append({
            "team": t, "host": t in HOSTS, "elo": round(float(elo[i]), 1),
            "r16_mean": float(r16[:, i].mean()),
            "r16_lo": float(np.percentile(r16[:, i], 2.5)),
            "r16_hi": float(np.percentile(r16[:, i], 97.5)),
            "r16_market_q_hybrid": round(q_r16[t], 4) if t in q_r16 else None,
            "qf_mean": float(qf[:, i].mean()),
            "qf_lo": float(np.percentile(qf[:, i], 2.5)),
            "qf_hi": float(np.percentile(qf[:, i], 97.5)),
            "qf_market_q_hybrid": round(q_qf[t], 4) if t in q_qf else None,
        })
    _tier(rows, "r16")
    _tier(rows, "qf")
    rows.sort(key=lambda r: -r["qf_mean"])

    # SENSITIVITY: tier count vs CI half-width multiplier lambda (tiers collapse toward 1).
    tier_sensitivity = {
        "lambda_grid": list(LAMBDA_GRID),
        "note": "n_tiers as each 95% CI half-width is widened by lambda before clustering; "
                "collapse toward 1 demonstrates the tiers are an artifact of too-tight CIs.",
        "r16_n_tiers": [_n_tiers(rows, "r16", lam) for lam in LAMBDA_GRID],
        "qf_n_tiers": [_n_tiers(rows, "qf", lam) for lam in LAMBDA_GRID],
    }

    model_sha = repro.file_sha256(PROJECT / "artifacts" / "models" / "fitted_match_model.json")
    fanduel_sha = repro.file_sha256(
        PROJECT / "data" / "external" / "fanduel_advancement_odds_2026-06-15.json")
    dataset_checksums = {
        "artifacts/models/fitted_match_model.json": model_sha,
        "data/external/fanduel_advancement_odds_2026-06-15.json": fanduel_sha,
        "data/raw/international_results.csv": prov["sha256"],
    }
    log = repro.capture(phase="inference", hypothesis_id="H002", rng_seed=SEED_ROOT,
                        model_hash=model_sha, config_resolved_sha256=None,
                        dataset_checksums=dataset_checksums)

    out = {
        "snapshot": "2026-06-15", "provisional": True, "model": "match-stream-fitted (H002)",
        "run_id": log.run_id, "model_hash": model_sha,
        "dataset_checksums": dataset_checksums,
        "ci_method": f"per-team RD-proxy ensemble ({N_DRAWS} draws x {N_EACH} sims), 95% "
                     "percentile -- TIGHTNESS LOWER BOUND, not a true posterior (see ci_caveat)",
        "ci_caveat": CI_CAVEAT,
        "hybrid_devig_caveat": HYBRID_CAVEAT,
        "tiering": "transitive CI-overlap clustering (connected components ordered by mean) "
                   "-- no magic cut",
        "tier_sensitivity": tier_sensitivity,
        "n_qf_tiers": max(r["qf_tier"] for r in rows),
        "n_r16_tiers": max(r["r16_tier"] for r in rows),
        "teams": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                  for r in rows],
    }
    rep = PROJECT / "reports" / "tier_list_2026-06-15.json"
    rep.write_text(json.dumps(out, indent=2), encoding="utf-8")
    pd.DataFrame(rows).to_csv(PROJECT / "reports" / "tier_list_2026-06-15.csv", index=False)
    log.write(PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json")

    print(f"Tier list (provisional) -> {rep.relative_to(PROJECT)}")
    print(f"  QF tiers={out['n_qf_tiers']}  R16 tiers={out['n_r16_tiers']}  (lambda=1)")
    print(f"  tier collapse vs lambda {list(LAMBDA_GRID)}: "
          f"qf={tier_sensitivity['qf_n_tiers']}  r16={tier_sensitivity['r16_n_tiers']}")
    print(f"  CAVEAT: {CI_CAVEAT.split('.', 1)[0]}.")
    cur = 0
    for r in rows[:14]:
        if r["qf_tier"] != cur:
            cur = r["qf_tier"]
            print(f"  --- QF Tier {cur} ---")
        host = " [HOST]" if r["host"] else ""
        mq = (f" mkt~{r['qf_market_q_hybrid']:.2f}"
              if r["qf_market_q_hybrid"] is not None else "")
        print(f"    {r['team']:14s} P(QF)={r['qf_mean']:.3f} "
              f"CI[{r['qf_lo']:.3f},{r['qf_hi']:.3f}]{mq}{host}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Tier list with parameter-honest CIs — graded ranking, no arbitrary threshold.

Per team, P(reach R16) and P(reach QF) with a CI from the per-team RD ensemble
(re-simulate under per-team rating-deviation perturbations — the dominant, honest
uncertainty, not the trivially-tight binomial MC error). Teams are tiered by
CI-DISTINGUISHABILITY: a new tier begins only when a team's CI no longer overlaps
the current tier's range, so the tiering is data-driven (no magic cut). The
de-vigged market q is annotated where a quote exists, exposing the model's
host-bias (the calibration target that would make this actionable).

PROVISIONAL / analysis-only.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import numpy as np
import pandas as pd

from wc2026 import engine, match_model, odds, ratings, tournament

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
N_DRAWS, N_EACH = 40, 20_000
HOSTS = {"Canada", "Mexico", "United States"}
ALIAS = {"South Korea": "Korea Republic", "United States": "USA", "Iran": "IR Iran",
         "Ivory Coast": "Côte d'Ivoire", "Cape Verde": "Cabo Verde",
         "Czechia": "Czech Republic", "Curacao": "Curaçao"}
SURVIVORS = {"r16": 16, "qf": 8}


def _tier(rows: list[dict], key: str) -> list[dict]:
    """Tier by CI gaps between NEIGHBORS: a new tier starts when the previous team's
    95% CI is fully above the current team's (disjoint) — data-driven, no magic cut."""
    rows = sorted(rows, key=lambda r: -r[f"{key}_mean"])
    tier = 1
    rows[0][f"{key}_tier"] = 1
    for prev, cur in zip(rows, rows[1:], strict=False):
        if prev[f"{key}_lo"] > cur[f"{key}_hi"]:   # neighbor CIs disjoint -> gap
            tier += 1
        cur[f"{key}_tier"] = tier
    return rows


def main() -> int:
    fitted = json.loads((PROJECT / "artifacts" / "models" / "fitted_match_model.json").read_text())
    recomp = json.loads(
        (PROJECT / "data" / "processed" / "team_elo_recomputed_2026.json").read_text())["elo"]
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
    rd = np.array([rd_by_team.get(ALIAS.get(t, t), rd_default) for t in nm])
    T = dataclasses.replace(base, elo=elo)
    model = match_model.MatchModel(b0=fitted["b0"], b1=fitted["b1"], rho=fitted["rho"])

    # RD ensemble: per-draw per-team marginals
    r16 = np.zeros((N_DRAWS, T.n_teams))
    qf = np.zeros((N_DRAWS, T.n_teams))
    for d in range(N_DRAWS):
        rg = np.random.default_rng(SEED_ROOT + 1000 + d)
        elo_d = np.maximum(elo + rg.normal(0.0, np.maximum(rd, 1.0)), 1.0)
        reach = engine.simulate(rg, model, dataclasses.replace(T, elo=elo_d), n_sims=N_EACH)
        r16[d] = reach[:, :, 0].mean(0)
        qf[d] = reach[:, :, 1].mean(0)

    # de-vigged market for annotation
    board = json.loads(
        (PROJECT / "data" / "external" / "fanduel_advancement_odds_2026-06-15.json").read_text()
    )["markets"]
    mean_r16 = {nm[i]: float(r16[:, i].mean()) for i in range(T.n_teams)}
    mean_qf = {nm[i]: float(qf[:, i].mean()) for i in range(T.n_teams)}
    q_r16 = odds.devig_advancement(board.get("reach_r16", {}), mean_r16, SURVIVORS["r16"])
    q_qf = odds.devig_advancement(board.get("reach_qf", {}), mean_qf, SURVIVORS["qf"])

    rows = []
    for i, t in enumerate(nm):
        rows.append({
            "team": t, "host": t in HOSTS, "elo": round(float(elo[i]), 1),
            "r16_mean": float(r16[:, i].mean()),
            "r16_lo": float(np.percentile(r16[:, i], 2.5)),
            "r16_hi": float(np.percentile(r16[:, i], 97.5)),
            "r16_market_q": round(q_r16[t], 4) if t in q_r16 else None,
            "qf_mean": float(qf[:, i].mean()),
            "qf_lo": float(np.percentile(qf[:, i], 2.5)),
            "qf_hi": float(np.percentile(qf[:, i], 97.5)),
            "qf_market_q": round(q_qf[t], 4) if t in q_qf else None,
        })
    _tier(rows, "r16")
    _tier(rows, "qf")
    rows.sort(key=lambda r: -r["qf_mean"])

    out = {
        "snapshot": "2026-06-15", "provisional": True, "model": "match-stream-fitted (H002)",
        "ci_method": f"per-team RD ensemble ({N_DRAWS} draws x {N_EACH} sims), 95% percentile",
        "tiering": "CI-distinguishability (new tier when CI stops overlapping) — no magic cut",
        "n_qf_tiers": max(r["qf_tier"] for r in rows),
        "n_r16_tiers": max(r["r16_tier"] for r in rows),
        "teams": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}
                  for r in rows],
    }
    rep = PROJECT / "reports" / "tier_list_2026-06-15.json"
    rep.write_text(json.dumps(out, indent=2), encoding="utf-8")
    pd.DataFrame(rows).to_csv(PROJECT / "reports" / "tier_list_2026-06-15.csv", index=False)

    print(f"Tier list (provisional) -> {rep.relative_to(PROJECT)}")
    print(f"  QF tiers={out['n_qf_tiers']}  R16 tiers={out['n_r16_tiers']}")
    cur = 0
    for r in rows[:14]:
        if r["qf_tier"] != cur:
            cur = r["qf_tier"]
            print(f"  --- QF Tier {cur} ---")
        host = " [HOST]" if r["host"] else ""
        mq = f" mkt~{r['qf_market_q']:.2f}" if r["qf_market_q"] is not None else ""
        print(f"    {r['team']:14s} P(QF)={r['qf_mean']:.3f} "
              f"CI[{r['qf_lo']:.3f},{r['qf_hi']:.3f}]{mq}{host}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""R5/R6 — simulate + optimize with the match-stream-FITTED model.

Uses the R3/R4 fitted (b0,b1,rho) and the recomputed cutoff Elo (scale-consistent
with the fit), with the P6 strength ensemble perturbing each team by its own
data-driven rating-deviation proxy (RD) instead of a scalar sigma. Emits a
reports/analysis_recal_<id>.json in the schema make_deliverables expects.

PROVISIONAL still applies to tournament-boundary effects (model card), but the
match-model magnitudes are now OOS-validated (calibrated; beats the Elo baseline).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from wc2026 import engine, match_model, optimize, ratings, repro, tournament, uncertainty

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
N_SIMS = 100_000
TOP_K = 50
N_DRAWS, N_EACH = 30, 15_000
ALIAS = {"South Korea": "Korea Republic", "United States": "USA", "Iran": "IR Iran",
         "Ivory Coast": "Côte d'Ivoire", "Cape Verde": "Cabo Verde",
         "Czechia": "Czech Republic", "Curacao": "Curaçao"}


def _per_team_rd(series: pd.DataFrame) -> dict[str, float]:
    """Latest rating-deviation proxy per team (std of recent Elo increments)."""
    rd: dict[str, float] = {}
    for r in series.itertuples(index=False):
        if not np.isnan(r.rd_home):
            rd[r.home_team] = r.rd_home
        if not np.isnan(r.rd_away):
            rd[r.away_team] = r.rd_away
    return rd


def main() -> int:
    fitted = json.loads((PROJECT / "artifacts" / "models" / "fitted_match_model.json").read_text())
    recomp = json.loads(
        (PROJECT / "data" / "processed" / "team_elo_recomputed_2026.json").read_text())["elo"]
    series, _ = ratings.compute_elo_series(
        ratings.load_matches(PROJECT / "data" / "raw" / "international_results.csv"))
    rd_by_team = _per_team_rd(series)

    base = tournament.load_tournament(PROJECT / "data")
    # override Elo with the scale-consistent recomputed cutoff ratings
    elo = np.array([recomp[t] for t in base.teams], dtype=float)
    rd_default = float(np.nanmedian([v for v in rd_by_team.values()]))
    rd = np.array([rd_by_team.get(ALIAS.get(t, t), rd_default) for t in base.teams])
    T = dataclasses.replace(base, elo=elo)
    model = match_model.MatchModel(b0=fitted["b0"], b1=fitted["b1"], rho=fitted["rho"])
    nm = T.teams

    # --- simulate (frozen cutoff ratings; no in-tournament updates) ---
    rng = np.random.default_rng(SEED_ROOT)
    reach = engine.simulate(rng, model, T, n_sims=N_SIMS)
    p_r16, p_qf = reach[:, :, 0].mean(0), reach[:, :, 1].mean(0)

    # --- P5 optimize + P6 MC distinguishability ---
    top = optimize.optimize(reach, top_k=TOP_K)
    dist = uncertainty.maxstat_distinguishability(reach, top, np.random.default_rng(SEED_ROOT + 1))
    ranked = []
    for i, c in enumerate(top):
        lo, hi = uncertainty.normal_ci(c.p, N_SIMS)
        ranked.append({"rank": i + 1, "r16": [nm[c.r16[0]], nm[c.r16[1]]],
                       "qf": [nm[c.qf[0]], nm[c.qf[1]]], "p": c.p,
                       "ci95": [lo, hi], "p_is_argmax": float(dist.p_argmax[i])})
    best = top[0]
    base_set = frozenset(best.teams())

    # --- P6 RD ensemble (per-team RD, fitted model fixed) ---
    stays, ens_p = 0, []
    for d in range(N_DRAWS):
        rg = np.random.default_rng(SEED_ROOT + 1000 + d)
        elo_d = np.maximum(elo + rg.normal(0.0, np.maximum(rd, 1.0)), 1.0)
        reach_d = engine.simulate(rg, model, dataclasses.replace(T, elo=elo_d), n_sims=N_EACH)
        ens_p.append(optimize.joint_prob(reach_d, best.r16, best.qf))
        dt = optimize.optimize(reach_d, top_k=1)
        if dt and frozenset(dt[0].teams()) == base_set:
            stays += 1
    ens = np.array(ens_p)
    rid = repro._make_run_id()
    out = {
        "run_id": rid, "provisional": True, "model": "match-stream-fitted (H002)",
        "fitted": {k: fitted[k] for k in ("b0", "b1", "rho", "half_life_days", "dixon_coles")},
        "oos": fitted["outer_oos"],
        "skill_vs_baseline_log_loss": fitted["skill_vs_baseline_log_loss"],
        "n_sims": N_SIMS,
        "best_combination": ranked[0],
        "indistinguishability_set": [ranked[i] for i in dist.indistinguishable],
        "top_k": ranked,
        "marginals": [{"team": nm[i], "elo": float(elo[i]), "p_reach_r16": float(p_r16[i]),
                       "p_reach_qf": float(p_qf[i])} for i in np.argsort(-p_qf)],
        "elo_perturbation_sensitivity": {"headline": {
            "method": "per-team RD (Glicko-2 proxy), fitted model fixed",
            "n_draws": N_DRAWS, "n_each": N_EACH,
            "fraction_argmax_set_stays_best": stays / N_DRAWS,
            "base_combo_p_mean": float(ens.mean()), "base_combo_p_sd": float(ens.std())}},
    }
    rep = PROJECT / "reports" / f"analysis_recal_{rid}.json"
    rep.write_text(json.dumps(out, indent=2), encoding="utf-8")
    mh = hashlib.sha256(json.dumps(out["fitted"], sort_keys=True).encode()).hexdigest()
    log = repro.capture(phase="inference", hypothesis_id="H002", rng_seed=SEED_ROOT,
                        model_hash=mh, config_resolved_sha256=None,
                        dataset_checksums={"international_results.csv": fitted.get("cutoff", "")})
    log.write(PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json")

    b = ranked[0]
    stays_frac = out["elo_perturbation_sensitivity"]["headline"]["fraction_argmax_set_stays_best"]
    marg = ", ".join(f"{r['team']} {r['p_reach_qf']:.2f}" for r in out["marginals"][:4])
    ci = [round(x, 3) for x in b["ci95"]]
    print(f"R6 recalibrated (provisional-bounded): -> {rep.relative_to(PROJECT)}")
    print(f"  BEST R16{b['r16']} + QF{b['qf']}  p={b['p']:.4f} CI{ci}")
    print(f"  indistinguishability set={len(out['indistinguishability_set'])}  "
          f"RD-ensemble stays-best={stays_frac:.0%}")
    print(f"  top marginals: {marg}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

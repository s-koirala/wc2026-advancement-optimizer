"""R3/R4 — nested walk-forward CV fit + out-of-sample validation.

Inner window selects (half-life H, Dixon-Coles on/off) by proper score; a disjoint
LATER outer window reports OOS skill with the choice frozen (no tuning-on-test).
Skill is compared to a provisional baseline (the Elo-win-expectancy mapping used by
the retired model) to show incremental skill from fitting on real goals. A true
market gate (Ledoit-Wolf vs de-vigged odds) needs a historical match-odds feed that
is not available; that gate is deferred and flagged.

Outputs: artifacts/models/fitted_match_model.json (β0,β1,ρ,H*,dc*,OOS scores,
reliability), data/processed/team_elo_recomputed_2026.json (cutoff Elo for the 48
WC teams), + a ReproLog.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from wc2026 import fit, ratings, repro

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
CUTOFF = pd.Timestamp("2026-06-15")
H_GRID = [370.0, 500.0, 730.0, 1096.0, 1460.0, 1825.0]  # design_H002 grid (days)
INNER = (pd.Timestamp("2014-01-01"), pd.Timestamp("2021-01-01"))
OUTER = (pd.Timestamp("2021-01-01"), CUTOFF)
# Name aliases: WC-team name -> match-stream name.
ALIAS = {"South Korea": "Korea Republic", "United States": "USA", "Iran": "IR Iran",
         "Ivory Coast": "Côte d'Ivoire", "Cape Verde": "Cabo Verde",
         "Czechia": "Czech Republic", "Curacao": "Curaçao"}


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def _walk_forward_score(df, fit_pool, window, half_life, dc, baseline=False):
    """Yearly walk-forward over `window`: fit on data < block start, score the block."""
    scores = []
    years = range(window[0].year, window[1].year)
    for y in years:
        b0_, b1_ = pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")
        train = fit_pool[fit_pool["date"] < b0_]
        block = df[(df["date"] >= b0_) & (df["date"] < b1_)]
        if len(train) < 1000 or len(block) < 50:
            continue
        if baseline:
            p = _baseline_probs(block, train)
            _, gh, ga = fit.design(block)
            y_ = np.where(gh > ga, 0, np.where(gh == ga, 1, 2))
            scores.append(float(-np.mean(np.log(p[np.arange(len(y_)), y_]))))
        else:
            b0, b1, _ = fit.fit(train, b0_, half_life, dc)
            scores.append(fit.proper_scores(block, b0, b1)["log_loss"])
    return float(np.mean(scores)) if scores else np.inf


def _baseline_probs(block: pd.DataFrame, train: pd.DataFrame) -> np.ndarray:
    """Honest Elo baseline: win-expectancy split, draw share = TRAIN empirical rate.

    The draw share is estimated from the training window only (no look-ahead), not a
    hardcoded constant; this is the calibrated competitor the fitted model must beat.
    """
    _, tgh, tga = fit.design(train)
    p_draw = float(np.mean(tgh == tga))
    dr, _, _ = fit.design(block)
    we = 1.0 / (10.0 ** (-dr / 400.0) + 1.0)
    p_home = we * (1.0 - p_draw)
    return np.clip(np.column_stack([p_home, np.full_like(we, p_draw), 1.0 - p_home - p_draw]),
                   1e-12, 1.0)


def _match_logloss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(p[np.arange(len(y)), y])


def _block_bootstrap_skill_ci(per_block: list, rng: np.random.Generator, n_boot: int = 5000):
    """95% CI on mean per-match skill (baseline_ll - model_ll), resampling whole years."""
    block_means = np.array([b.mean() for b in per_block])
    block_n = np.array([len(b) for b in per_block])
    idx = np.arange(len(per_block))
    boots = []
    for _ in range(n_boot):
        s = rng.choice(idx, size=len(idx), replace=True)
        boots.append(np.average(block_means[s], weights=block_n[s]))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(np.average(block_means, weights=block_n)), float(lo), float(hi)


def main() -> int:
    df = ratings.load_matches(PROJECT / "data" / "raw" / "international_results.csv")
    series, final_elo = ratings.compute_elo_series(df)
    fit_pool = series  # decay weighting handles recency

    # --- inner selection (H, dc) ---
    inner_df = series[(series["date"] >= INNER[0]) & (series["date"] < INNER[1])]
    grid = []
    for dc in (False, True):
        for h in H_GRID:
            ll = _walk_forward_score(inner_df, fit_pool, INNER, h, dc)
            grid.append({"half_life": h, "dc": dc, "inner_log_loss": ll})
    best = min(grid, key=lambda g: g["inner_log_loss"])
    h_star, dc_star = best["half_life"], best["dc"]
    # identifiability: spread of inner log-loss across the grid (selection signal)
    inner_lls = [g["inner_log_loss"] for g in grid if np.isfinite(g["inner_log_loss"])]
    inner_spread = float(max(inner_lls) - min(inner_lls))

    # --- outer report (frozen choice): per-match model vs honest baseline ---
    outer_df = series[(series["date"] >= OUTER[0]) & (series["date"] < OUTER[1])]
    outer_scores, skill_blocks = [], []
    for y in range(OUTER[0].year, OUTER[1].year):
        a, b = pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y + 1}-01-01")
        train = fit_pool[fit_pool["date"] < a]
        block = outer_df[(outer_df["date"] >= a) & (outer_df["date"] < b)]
        if len(block) < 50:
            continue
        b0, b1, _ = fit.fit(train, a, h_star, dc_star)
        outer_scores.append(fit.proper_scores(block, b0, b1))
        dr, gh, ga = fit.design(block)
        y_ = np.where(gh > ga, 0, np.where(gh == ga, 1, 2))
        model_ll = _match_logloss(np.clip(fit.outcome_probs(b0, b1, dr), 1e-12, 1), y_)
        base_ll = _match_logloss(_baseline_probs(block, train), y_)
        skill_blocks.append(base_ll - model_ll)          # per-match skill for year y
    outer = {k: float(np.mean([s[k] for s in outer_scores])) for k in ("log_loss", "brier", "rps")}
    skill_mean, skill_lo, skill_hi = _block_bootstrap_skill_ci(
        skill_blocks, np.random.default_rng(SEED_ROOT + 7))
    baseline_ll = outer["log_loss"] + skill_mean

    # reliability on the outer window (deciles of predicted home-win prob)
    b0f, b1f, rho = fit.fit(fit_pool[fit_pool["date"] < OUTER[0]], OUTER[0], h_star, dc_star)
    dr, gh, ga = fit.design(outer_df)
    p_home = fit.outcome_probs(b0f, b1f, dr)[:, 0]
    y_home = (gh > ga).astype(float)
    bins = np.linspace(0, 1, 11)
    idx = np.clip(np.digitize(p_home, bins) - 1, 0, 9)
    reliability = [
        {"bin": i, "pred": float(p_home[idx == i].mean()), "emp": float(y_home[idx == i].mean()),
         "n": int((idx == i).sum())}
        for i in range(10) if (idx == i).sum() > 0
    ]

    # --- final model at the forecast cutoff ---
    b0c, b1c, rhoc = fit.fit(series, CUTOFF, h_star, dc_star)

    # recomputed cutoff Elo for the 48 WC teams (scale-consistent with the fit)
    groups = json.loads((PROJECT / "data" / "external" / "groups_2026.json").read_text())["groups"]
    wc_teams = [t for g in groups.values() for t in g]
    elo_out, unmatched = {}, []
    for t in wc_teams:
        key = t if t in final_elo else ALIAS.get(t)
        if key in final_elo:
            elo_out[t] = round(final_elo[key], 2)
        else:
            unmatched.append(t)

    prov = json.loads(
        (PROJECT / "data" / "raw" / "international_results.provenance.json").read_text())
    model = {
        "b0": b0c, "b1": b1c, "rho": rhoc, "half_life_days": h_star, "dixon_coles": dc_star,
        "inner_grid": grid, "inner_log_loss_spread": inner_spread,
        "selection_identified": bool(inner_spread > (skill_hi - skill_lo)),
        "outer_oos": outer, "baseline_log_loss": baseline_ll,
        "skill_vs_baseline_log_loss": skill_mean,
        "skill_block_bootstrap_ci95": [skill_lo, skill_hi],
        "skill_significant": bool(skill_lo > 0.0),
        "reliability_deciles": reliability,
        "n_matches_total": int(len(series)), "dataset_sha256": prov["sha256"],
        "dataset_commit_sha": prov["commit_sha"], "cutoff": "2026-06-15", "provisional": True,
        "note": "b0,b1 fitted on real goals; honest baseline = Elo + TRAIN-empirical draw "
                "share; skill carries a year-block bootstrap CI. H/dc are within-noise if "
                "selection_identified is false. Market gate (Ledoit-Wolf vs de-vigged odds) "
                "deferred — no historical match-odds feed. design_H002 SHA gate not yet wired.",
        "unmatched_wc_teams": unmatched,
    }
    mdir = PROJECT / "artifacts" / "models"
    mdir.mkdir(parents=True, exist_ok=True)
    (mdir / "fitted_match_model.json").write_text(json.dumps(model, indent=2), encoding="utf-8")
    pdir = PROJECT / "data" / "processed"
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "team_elo_recomputed_2026.json").write_text(
        json.dumps({"cutoff": "2026-06-15", "elo": elo_out}, indent=2), encoding="utf-8"
    )
    model_hash = _sha({"b0": b0c, "b1": b1c, "rho": rhoc, "H": h_star, "dc": dc_star})
    log = repro.capture(phase="inference", hypothesis_id="H002", rng_seed=SEED_ROOT,
                        model_hash=model_hash, config_resolved_sha256=None,
                        dataset_checksums={"data/raw/international_results.csv": prov["sha256"]})
    log.write(PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json")

    print(f"R3/R4 fit (provisional): H*={h_star:.0f}d dc={dc_star}  "
          f"b0={b0c:.3f} b1={b1c:.5f} rho={rhoc:.3f}")
    print(f"  inner-grid log-loss spread={inner_spread:.2e}  "
          f"selection_identified={model['selection_identified']}")
    print(f"  outer OOS: log_loss={outer['log_loss']:.4f} brier={outer['brier']:.4f} "
          f"rps={outer['rps']:.4f}")
    print(f"  skill vs honest baseline={skill_mean:+.4f} "
          f"CI95=[{skill_lo:+.4f},{skill_hi:+.4f}]  significant={model['skill_significant']}")
    print(f"  unmatched WC teams: {unmatched or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

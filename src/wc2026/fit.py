"""R3/R4 — weighted Dixon-Coles fit on the match stream + out-of-sample scoring.

Model (engine-compatible): with rating difference
    dr = home_elo_pre - away_elo_pre + ELO_HOME * (not neutral)
the goal means are log λ_home = β0 + 0.5·β1·dr, log λ_away = β0 − 0.5·β1·dr, so
the fitted (β0, β1) drop straight into engine.match_model.MatchModel. β0, β1 are
fitted by exponentially time-decayed weighted Poisson MLE on REAL match goals
(not solved to Elo win-expectancy as in the provisional model). The Dixon-Coles
low-score dependence ρ is an optional fitted term selected by nested CV.

Home advantage is held at the eloratings ELO_HOME=+100 constant (not separately
fitted) and routed to the sensitivity axis, per the recalibration plan.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import optimize, stats

from .match_model import ELO_HOME_ADVANTAGE

LN2 = np.log(2.0)
_MAXG = 10  # Poisson support truncation for outcome probabilities


def design(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return (dr, home_goals, away_goals) with the home bonus baked into dr."""
    dr = (df["home_elo_pre"].to_numpy() - df["away_elo_pre"].to_numpy()
          + ELO_HOME_ADVANTAGE * (~df["neutral"].to_numpy()))
    return dr, df["home_score"].to_numpy(int), df["away_score"].to_numpy(int)


def decay_weights(dates: pd.Series, ref_date: pd.Timestamp, half_life_days: float) -> np.ndarray:
    age = (ref_date - dates).dt.days.to_numpy().astype(float)
    age = np.maximum(age, 0.0)
    return np.exp(-LN2 * age / half_life_days)


def _dc_tau(gh, ga, lh, la, rho):
    """Dixon-Coles low-score correction factor (vectorised)."""
    tau = np.ones_like(lh, dtype=float)
    m00 = (gh == 0) & (ga == 0)
    m01 = (gh == 0) & (ga == 1)
    m10 = (gh == 1) & (ga == 0)
    m11 = (gh == 1) & (ga == 1)
    tau[m00] = 1.0 - lh[m00] * la[m00] * rho
    tau[m01] = 1.0 + lh[m01] * rho
    tau[m10] = 1.0 + la[m10] * rho
    tau[m11] = 1.0 - rho
    return np.maximum(tau, 1e-12)


def _nll(params, dr, gh, ga, w, dc):
    b0, b1 = params[0], params[1]
    rho = params[2] if dc else 0.0
    lh = np.exp(b0 + 0.5 * b1 * dr)
    la = np.exp(b0 - 0.5 * b1 * dr)
    ll = stats.poisson.logpmf(gh, lh) + stats.poisson.logpmf(ga, la)
    if dc:
        ll = ll + np.log(_dc_tau(gh, ga, lh, la, rho))
    return -np.sum(w * ll)


def fit(df: pd.DataFrame, ref_date: pd.Timestamp, half_life_days: float, dc: bool = False):
    """Weighted Dixon-Coles MLE; returns (b0, b1, rho)."""
    dr, gh, ga = design(df)
    w = decay_weights(df["date"], ref_date, half_life_days)
    x0 = [0.3, 0.004] + ([-0.1] if dc else [])
    bounds = [(-1.0, 2.0), (1e-4, 0.02)] + ([(-0.3, 0.3)] if dc else [])
    res = optimize.minimize(_nll, x0, args=(dr, gh, ga, w, dc), method="L-BFGS-B", bounds=bounds)
    if not res.success:
        raise RuntimeError(f"fit failed: {res.message}")
    b0, b1 = float(res.x[0]), float(res.x[1])
    rho = float(res.x[2]) if dc else 0.0
    return b0, b1, rho


def outcome_probs(b0: float, b1: float, dr: np.ndarray) -> np.ndarray:
    """(n,3) array of P(home win), P(draw), P(away win) under independent Poisson."""
    lh = np.exp(b0 + 0.5 * b1 * dr)
    la = np.exp(b0 - 0.5 * b1 * dr)
    g = np.arange(_MAXG + 1)
    ph = stats.poisson.pmf(g[None, :], lh[:, None])
    pa = stats.poisson.pmf(g[None, :], la[:, None])
    joint = ph[:, :, None] * pa[:, None, :]                 # (n, gh, ga)
    home = np.tril(np.ones((_MAXG + 1, _MAXG + 1)), -1)     # gh > ga (row > col)
    draw = np.eye(_MAXG + 1)
    p_home = (joint * home[None]).sum((1, 2))
    p_draw = (joint * draw[None]).sum((1, 2))
    return np.column_stack([p_home, p_draw, 1.0 - p_home - p_draw])


def proper_scores(df: pd.DataFrame, b0: float, b1: float) -> dict:
    """Out-of-sample log-loss, multiclass Brier, and RPS on realized outcomes."""
    dr, gh, ga = design(df)
    p = np.clip(outcome_probs(b0, b1, dr), 1e-12, 1.0)
    y = np.where(gh > ga, 0, np.where(gh == ga, 1, 2))       # 0 home,1 draw,2 away
    onehot = np.eye(3)[y]
    log_loss = float(-np.mean(np.log(p[np.arange(len(y)), y])))
    brier = float(np.mean(np.sum((p - onehot) ** 2, axis=1)))
    # RPS for ordinal outcomes (home<draw<away)
    cp, cy = np.cumsum(p, axis=1), np.cumsum(onehot, axis=1)
    rps = float(np.mean(np.sum((cp - cy) ** 2, axis=1) / (p.shape[1] - 1)))
    return {"log_loss": log_loss, "brier": brier, "rps": rps, "n": int(len(y))}

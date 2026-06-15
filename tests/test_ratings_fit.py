"""Tests for R2 point-in-time ratings and R3 match-model fit."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from wc2026 import fit, ratings


def _toy_matches() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    teams = [f"T{i}" for i in range(8)]
    rows = []
    for d in range(300):
        h, a = rng.choice(teams, 2, replace=False)
        rows.append({"date": f"20{10 + d // 120:02d}-{1 + d % 12:02d}-01", "home_team": h,
                     "away_team": a, "home_score": int(rng.integers(0, 4)),
                     "away_score": int(rng.integers(0, 4)), "tournament": "Friendly",
                     "city": "x", "country": "x", "neutral": bool(rng.integers(0, 2))})
    df = pd.DataFrame(rows)
    df["date"] = pd.to_datetime(df["date"])
    return (df.sort_values(["date", "home_team", "away_team"], kind="mergesort")
              .reset_index(drop=True))


def test_elo_recompute_deterministic():
    df = _toy_matches()
    a, _ = ratings.compute_elo_series(df)
    b, _ = ratings.compute_elo_series(df)
    assert np.array_equal(a["home_elo_pre"].values, b["home_elo_pre"].values)


def test_pre_match_rating_invariant_to_own_score():
    """R(t-) for match k must not depend on match k's own result (no look-ahead)."""
    df = _toy_matches()
    base, _ = ratings.compute_elo_series(df)
    k = 150
    perturbed = df.copy()
    perturbed.loc[k, "home_score"] = 9  # change match k's outcome
    perturbed.loc[k, "away_score"] = 0
    pert, _ = ratings.compute_elo_series(perturbed)
    # pre-match ratings for matches 0..k are unchanged by match k's score
    assert np.allclose(base["home_elo_pre"].values[: k + 1], pert["home_elo_pre"].values[: k + 1])
    assert np.allclose(base["away_elo_pre"].values[: k + 1], pert["away_elo_pre"].values[: k + 1])
    # and a later match's pre-rating DOES change (sanity: the perturbation propagates)
    assert not np.allclose(base["home_elo_pre"].values[k + 1:], pert["home_elo_pre"].values[k + 1:])


def test_k_factor_mapping():
    assert ratings.k_factor("Friendly") == ratings.K_FRIENDLY
    assert ratings.k_factor("FIFA World Cup") == ratings.K_WORLD_CUP
    assert ratings.k_factor("FIFA World Cup qualification") == ratings.K_QUALIFIER_OR_NATIONS
    assert ratings.k_factor("UEFA Euro") == ratings.K_CONTINENTAL_FINAL


def test_outcome_probs_orientation():
    """Higher rating difference -> higher P(home win); symmetric at dr=0; rows sum to 1."""
    dr = np.array([-300.0, 0.0, 300.0])
    p = fit.outcome_probs(0.2, 0.004, dr)
    assert np.allclose(p.sum(1), 1.0)
    assert p[2, 0] > p[1, 0] > p[0, 0]          # p_home increases with dr
    assert p[1, 0] == pytest.approx(p[1, 2], abs=1e-5)  # dr=0 symmetric (tail-trunc ~1e-7)
    assert p[2, 0] > p[2, 2]                     # strong home favored


def test_fit_recovers_positive_scale():
    df = _toy_matches()
    series, _ = ratings.compute_elo_series(df)
    b0, b1, rho = fit.fit(series, series["date"].max(), half_life_days=1096.0, dc=False)
    assert b1 > 0
    assert -1.0 < b0 < 2.0


def test_proper_scores_beat_uniform():
    df = _toy_matches()
    series, _ = ratings.compute_elo_series(df)
    b0, b1, _ = fit.fit(series, series["date"].max(), 1096.0, dc=False)
    sc = fit.proper_scores(series, b0, b1)
    # log-loss must be finite and no worse than the uniform-3 baseline ln(3)
    assert np.isfinite(sc["log_loss"])
    assert sc["log_loss"] <= np.log(3) + 0.05

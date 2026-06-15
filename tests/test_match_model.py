"""Tests for the rating->scoreline match model (data-independent)."""

from __future__ import annotations

import numpy as np
import pytest

from wc2026 import match_model as mm


@pytest.fixture
def field() -> np.ndarray:
    rng = np.random.default_rng(0)
    return np.sort(rng.normal(1850, 110, 48))


def test_b0_reproduces_mean_total(field):
    model = mm.calibrate(field, mu_total=mm.MU_TOTAL_PROVISIONAL)
    # 2 * exp(b0) == mu_total
    assert np.exp(model.b0) * 2 == pytest.approx(mm.MU_TOTAL_PROVISIONAL, rel=1e-9)


def test_win_supremacy_tracks_elo(field):
    model = mm.calibrate(field, mu_total=mm.MU_TOTAL_PROVISIONAL)
    # Across representative gaps, Poisson supremacy should track Elo 2*We-1.
    gaps = np.array([50.0, 100.0, 200.0, 300.0])
    pois = mm._poisson_win_supremacy(model.b1, gaps, model.b0, model.max_goals)
    elo = 2.0 * np.asarray(mm.elo_win_expectancy(gaps)) - 1.0
    # Single-scale fit cannot match every gap exactly; require the same ordering
    # and a bounded mean absolute error over the field-typical range.
    assert np.all(np.diff(pois) > 0)
    assert float(np.mean(np.abs(pois - elo))) < 0.1


def test_monotone_goal_means(field):
    model = mm.calibrate(field, mu_total=mm.MU_TOTAL_PROVISIONAL)
    li, lj = model.goal_means(np.array([0.0, 100.0, 300.0]))
    # stronger team's mean rises with dr, weaker team's falls
    assert li[0] < li[1] < li[2]
    assert lj[0] > lj[1] > lj[2]
    # at dr=0 the two means are equal
    assert li[0] == pytest.approx(lj[0])


def test_sampled_means_match_lambda(field):
    model = mm.calibrate(field, mu_total=mm.MU_TOTAL_PROVISIONAL)
    rng = np.random.default_rng(1)
    dr = np.full(200_000, 150.0)
    gi, gj = model.sample_scores(rng, dr)
    li, lj = model.goal_means(np.array([150.0]))
    assert gi.mean() == pytest.approx(li[0], rel=0.02)
    assert gj.mean() == pytest.approx(lj[0], rel=0.02)


def test_extra_time_scales_by_fraction(field):
    model = mm.calibrate(field, mu_total=mm.MU_TOTAL_PROVISIONAL)
    rng = np.random.default_rng(2)
    dr = np.full(200_000, 0.0)
    gi, gj = model.sample_extra_time(rng, dr)
    li, _ = model.goal_means(np.array([0.0]))
    assert gi.mean() == pytest.approx(li[0] * mm.EXTRA_TIME_FRACTION, rel=0.03)


def test_penalty_default_is_coin(field):
    model = mm.calibrate(field, mu_total=mm.MU_TOTAL_PROVISIONAL)
    p = model.penalty_winner_prob(np.array([0.0, 300.0, -300.0]))
    assert np.all(p == 0.5)


def test_calibrate_rejects_nonpositive_total(field):
    with pytest.raises(ValueError):
        mm.calibrate(field, mu_total=0.0)

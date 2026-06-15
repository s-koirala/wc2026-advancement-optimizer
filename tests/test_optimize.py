"""Tests for P5 optimization and P6 uncertainty."""

from __future__ import annotations

import numpy as np
import pytest

from wc2026 import optimize, uncertainty


def _toy_reach() -> np.ndarray:
    """6 teams, 10 sims, hand-built so the optimum is known.

    Teams 0,1 always reach R16; teams 2,3 always reach QF; everyone else never.
    The unique max-joint combo is R16{0,1} + QF{2,3} with p=1.
    """
    n_sims, n_teams = 10, 6
    reach = np.zeros((n_sims, n_teams, 2), dtype=bool)
    reach[:, 0, 0] = True
    reach[:, 1, 0] = True
    reach[:, 2, 1] = True
    reach[:, 3, 1] = True
    # QF implies R16
    reach[:, 2, 0] = True
    reach[:, 3, 0] = True
    return reach


def test_joint_prob_matches_manual():
    reach = _toy_reach()
    assert optimize.joint_prob(reach, (0, 1), (2, 3)) == 1.0
    assert optimize.joint_prob(reach, (0, 4), (2, 3)) == 0.0  # team 4 never reaches


def test_optimize_finds_known_optimum():
    reach = _toy_reach()
    top = optimize.optimize(reach, top_k=5)
    assert top, "no combinations returned"
    best = top[0]
    assert set(best.r16) == {0, 1}
    assert set(best.qf) == {2, 3}
    assert best.p == pytest.approx(1.0)


def test_optimize_descending_and_distinct():
    rng = np.random.default_rng(0)
    reach = rng.random((2000, 12, 2)) < 0.4
    reach[:, :, 1] &= reach[:, :, 0]  # QF implies R16
    top = optimize.optimize(reach, top_k=30)
    ps = [c.p for c in top]
    assert ps == sorted(ps, reverse=True)
    for c in top:
        assert len({*c.r16, *c.qf}) == 4  # four distinct teams


def test_mc_se_and_ci():
    assert uncertainty.mc_se(0.5, 10_000) == pytest.approx(0.005)
    lo, hi = uncertainty.normal_ci(0.0, 1000)
    assert lo == 0.0 and hi >= 0.0
    lo, hi = uncertainty.normal_ci(1.0, 1000)
    assert hi == 1.0 and lo <= 1.0


def test_maxstat_argmax_probs_sum_to_one():
    rng = np.random.default_rng(1)
    reach = rng.random((3000, 12, 2)) < 0.4
    reach[:, :, 1] &= reach[:, :, 0]
    top = optimize.optimize(reach, top_k=10)
    dist = uncertainty.maxstat_distinguishability(reach, top, rng, n_draws=5000)
    assert dist.p_argmax.sum() == pytest.approx(1.0, abs=1e-9)
    assert 0 in dist.indistinguishable  # the empirical leader is always a member


def test_optimize_excludes_shared_team():
    """Force a case where {0,1}+{0,2} would otherwise dominate; assert 4 distinct.

    Team 0 reaches both rounds always; teams 1,2 reach QF always; no other team
    reaches anything. The naive (team-sharing) joint argmax would reuse team 0 in
    both legs, but optimize must return only 4-distinct-team combinations.
    """
    n_sims, n_teams = 20, 6
    reach = np.zeros((n_sims, n_teams, 2), dtype=bool)
    for t in (0, 1, 2):
        reach[:, t, 0] = True
        reach[:, t, 1] = True
    top = optimize.optimize(reach, top_k=10)
    # Only 3 teams ever reach -> cannot form 4 distinct -> empty.
    assert top == []
    # Add a 4th reaching team; now a 4-distinct combo exists and must not share teams.
    reach[:, 3, 0] = True
    reach[:, 3, 1] = True
    top = optimize.optimize(reach, top_k=10)
    assert top
    for c in top:
        assert len({*c.r16, *c.qf}) == 4
        assert not set(c.r16) & set(c.qf)


def test_optimize_empty_when_insufficient_teams():
    # All-zero reach -> no positive-marginal teams -> [].
    reach = np.zeros((10, 6, 2), dtype=bool)
    assert optimize.optimize(reach) == []
    # Only 3 teams with positive marginals -> cannot form 4 distinct -> [].
    reach[:, 0, 0] = True
    reach[:, 1, 0] = True
    reach[:, 2, 1] = True
    reach[:, 2, 0] = True
    assert optimize.optimize(reach) == []


def test_optimize_rejects_bad_shape():
    with pytest.raises(ValueError):
        optimize.optimize(np.zeros((10, 6), dtype=bool))  # wrong ndim


def test_distinguishability_contract():
    rng = np.random.default_rng(2)
    reach = rng.random((3000, 12, 2)) < 0.4
    reach[:, :, 1] &= reach[:, :, 0]
    top = optimize.optimize(reach, top_k=10)
    k = len(top)
    dist = uncertainty.maxstat_distinguishability(reach, top, rng, n_draws=5000)
    assert dist.se.shape == (k,)
    assert set(dist.indistinguishable) <= set(range(k))
    # Leader (index 0, the descending-sorted argmax) is always a member under CI-overlap.
    assert 0 in dist.indistinguishable

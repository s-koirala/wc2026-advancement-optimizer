"""Structural / invariant tests for the Monte-Carlo bracket engine."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from wc2026 import engine, match_model, tournament

PROJECT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def setup():
    T = tournament.load_tournament(PROJECT / "data")
    model = match_model.calibrate(T.elo, mu_total=2.75)
    return T, model


def _run(setup, seed, n):
    T, model = setup
    rng = np.random.default_rng(seed)
    return engine.simulate(rng, model, T, n_sims=n), T


def test_reach_tensor_shape(setup):
    reach, T = _run(setup, 1, 500)
    assert reach.shape == (500, T.n_teams, 2)
    assert reach.dtype == bool


def test_exactly_16_reach_r16_and_8_reach_qf(setup):
    reach, _ = _run(setup, 2, 2000)
    assert np.all(reach[:, :, 0].sum(axis=1) == 16)
    assert np.all(reach[:, :, 1].sum(axis=1) == 8)


def test_qf_implies_r16(setup):
    # reaching the QF (won R16) requires having reached the R16 (won R32)
    reach, _ = _run(setup, 3, 2000)
    assert np.all(reach[:, :, 1] <= reach[:, :, 0])


def test_determinism_same_seed(setup):
    a, _ = _run(setup, 7, 1000)
    b, _ = _run(setup, 7, 1000)
    assert np.array_equal(a, b)


def test_different_seed_differs(setup):
    a, _ = _run(setup, 7, 1000)
    b, _ = _run(setup, 8, 1000)
    assert not np.array_equal(a, b)


def test_all_annexc_masks_resolve(setup):
    # simulate enough sims that many distinct 8-group sets occur; a missing mask
    # raises inside simulate(), so reaching here means every realised set resolved.
    reach, _ = _run(setup, 11, 5000)
    assert reach[:, :, 1].sum(axis=1).mean() == 8.0


def test_stronger_team_advances_more(setup):
    reach, T = _run(setup, 13, 6000)
    p_qf = reach[:, :, 1].mean(axis=0)
    # the single highest-Elo team should out-advance the single lowest-Elo team
    hi, lo = int(np.argmax(T.elo)), int(np.argmin(T.elo))
    assert p_qf[hi] > p_qf[lo]

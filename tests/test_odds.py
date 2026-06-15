"""Tests for odds conversion + advancement MODEL-MARKET HYBRID de-vig."""

from __future__ import annotations

import pytest

from wc2026 import odds


def test_american_to_decimal():
    assert odds.american_to_decimal(-200) == pytest.approx(1.5)
    assert odds.american_to_decimal(150) == pytest.approx(2.5)


def test_american_to_implied():
    assert odds.american_to_implied(-200) == pytest.approx(2 / 3)
    assert odds.american_to_implied(100) == pytest.approx(0.5)


def test_devig_q_never_exceeds_vig_inclusive_implied():
    """HYBRID invariant: each covered de-vigged q <= its own vig-inclusive implied prob.

    A de-vig removes book margin; it must NEVER inflate a covered team above its raw
    quoted (vig-inclusive) implied probability. Here the uncovered model mass is large
    enough that the survivor scale factor exceeds 1, so the clamp binds and holds q at
    the raw implied for every covered team.
    """
    market = {"A": -300, "B": -150, "C": 120, "D": 200}
    model_p = {"A": 0.7, "B": 0.55, "C": 0.45, "D": 0.35,
               "E": 0.3, "F": 0.2, "G": 0.1, "H": 0.05}
    q = odds.devig_advancement(market, model_p, survivors=3)
    for t, o in market.items():
        assert q[t] <= odds.american_to_implied(o) + 1e-12
    # covered de-vigged mass + uncovered model mass <= K (clamping can only lose mass)
    uncovered = sum(p for t, p in model_p.items() if t not in market)
    assert sum(q.values()) + uncovered <= 3.0 + 1e-9
    # relative ordering of covered teams is preserved (monotone in the implied)
    assert q["A"] > q["B"] > q["C"] > q["D"]


def test_devig_unclamped_scales_to_residual_survivor_mass():
    """When the field is over-round (covered implied sum + uncovered model mass > K), the
    survivor scale factor is < 1, so NO clamp binds and the covered de-vigged mass exactly
    fills the residual survivor mass K - uncovered (the standard de-vig shrinks favourites)."""
    # 4 strong covered favourites (implied sum ~2.71) + uncovered model mass ~0.45, K=3
    # => target_covered = 2.55 < 2.71 => scale ~0.94 < 1 => clamp inactive.
    market = {"A": -250, "B": -220, "C": -200, "D": -180}
    model_p = {"A": 0.7, "B": 0.66, "C": 0.62, "D": 0.58, "E": 0.25, "F": 0.2}
    survivors = 3
    q = odds.devig_advancement(market, model_p, survivors=survivors)
    for t, o in market.items():
        # de-vig SHRANK each favourite below its vig-inclusive implied (strict, scale < 1)
        assert q[t] < odds.american_to_implied(o)
    uncovered = sum(p for t, p in model_p.items() if t not in market)
    assert sum(q.values()) == pytest.approx(survivors - uncovered, abs=1e-9)


def test_devig_degenerate_uncovered_ge_survivors_raises():
    """When uncovered model mass alone meets/exceeds K, refuse to floor silently."""
    # 1 covered team; 3 uncovered longshots summing to 1.2 >= survivors K=1.
    market = {"A": -200}
    model_p = {"A": 0.6, "B": 0.5, "C": 0.4, "D": 0.3}
    with pytest.raises(ValueError, match="uncovered model mass"):
        odds.devig_advancement(market, model_p, survivors=1)


def test_devig_empty_coverage():
    assert odds.devig_advancement({}, {"A": 0.5}, survivors=1) == {}

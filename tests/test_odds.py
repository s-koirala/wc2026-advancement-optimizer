"""Tests for odds conversion + advancement de-vig."""

from __future__ import annotations

import pytest

from wc2026 import odds


def test_american_to_decimal():
    assert odds.american_to_decimal(-200) == pytest.approx(1.5)
    assert odds.american_to_decimal(150) == pytest.approx(2.5)


def test_american_to_implied():
    assert odds.american_to_implied(-200) == pytest.approx(2 / 3)
    assert odds.american_to_implied(100) == pytest.approx(0.5)


def test_devig_field_sums_to_survivors():
    """Covered de-vigged mass + uncovered model mass should equal K."""
    # 4 covered favourites + 4 uncovered longshots; survivors K=3.
    market = {"A": -300, "B": -150, "C": 120, "D": 200}
    model_p = {"A": 0.7, "B": 0.55, "C": 0.45, "D": 0.35,
               "E": 0.3, "F": 0.2, "G": 0.1, "H": 0.05}
    q = odds.devig_advancement(market, model_p, survivors=3)
    uncovered = sum(p for t, p in model_p.items() if t not in market)
    # the meaningful invariant: covered de-vigged mass + uncovered model mass == K
    assert sum(q.values()) + uncovered == pytest.approx(3.0, abs=1e-9)
    # relative ordering of covered teams is preserved (monotone in the implied)
    assert q["A"] > q["B"] > q["C"] > q["D"]


def test_devig_empty_coverage():
    assert odds.devig_advancement({}, {"A": 0.5}, survivors=1) == {}

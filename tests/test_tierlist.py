"""Tests for the transitive CI-overlap tiering in scripts/run_tierlist.py.

`_tier` partitions teams into tiers = connected components of the graph that links any two
teams whose 95% CIs overlap, numbered 1.. in descending component-mean order. The key
property over the retired adjacent-gap rule is TRANSITIVITY: overlap propagates through a
chain A~B~C even when A and C do not directly overlap.
"""

from __future__ import annotations

import importlib

# scripts/ is importable via pytest pythonpath=["."] (PEP 420 namespace package).
run_tierlist = importlib.import_module("scripts.run_tierlist")
_tier = run_tierlist._tier


def _row(team: str, mean: float, lo: float, hi: float) -> dict:
    return {"team": team, "k_mean": mean, "k_lo": lo, "k_hi": hi}


def test_empty_returns_empty():
    assert _tier([], "k") == []


def test_single_team_is_tier_one():
    rows = [_row("A", 0.5, 0.4, 0.6)]
    out = _tier(rows, "k")
    assert out[0]["k_tier"] == 1


def test_two_disjoint_cis_get_different_tiers():
    # A's CI [0.60,0.80] is fully above B's [0.10,0.30] -> no overlap -> two tiers.
    rows = [_row("A", 0.70, 0.60, 0.80), _row("B", 0.20, 0.10, 0.30)]
    _tier(rows, "k")
    tiers = {r["team"]: r["k_tier"] for r in rows}
    assert tiers["A"] != tiers["B"]
    # tier 1 is the higher-mean cluster
    assert tiers["A"] == 1 and tiers["B"] == 2


def test_two_overlapping_cis_share_a_tier():
    # A's CI [0.45,0.65] overlaps B's [0.40,0.60] -> same tier.
    rows = [_row("A", 0.55, 0.45, 0.65), _row("B", 0.50, 0.40, 0.60)]
    _tier(rows, "k")
    tiers = {r["team"]: r["k_tier"] for r in rows}
    assert tiers["A"] == tiers["B"] == 1


def test_transitive_chain_collapses_to_one_tier():
    # A~B (overlap) and B~C (overlap) but A and C are DISJOINT. The adjacent-gap rule would
    # split A|C; transitive clustering keeps all three in one component via the chain.
    a = _row("A", 0.80, 0.70, 0.90)
    b = _row("B", 0.65, 0.55, 0.85)   # overlaps both A (0.70-0.85) and C (0.55-0.60 region)
    c = _row("C", 0.50, 0.40, 0.60)
    rows = [a, b, c]
    # sanity: A and C do NOT overlap directly (0.70 > 0.60).
    assert a["k_lo"] > c["k_hi"]
    # but B bridges them: B.lo <= A.hi and C.lo <= B.hi.
    assert b["k_lo"] <= a["k_hi"] and c["k_lo"] <= b["k_hi"]
    _tier(rows, "k")
    assert len({r["k_tier"] for r in rows}) == 1


def test_lambda_widening_merges_disjoint_tiers():
    # Two disjoint CIs at lambda=1 (gap between 0.55 and 0.60); widening half-widths by a
    # large lambda makes them overlap -> a single tier (the sensitivity-collapse mechanism).
    rows_narrow = [_row("A", 0.60, 0.58, 0.62), _row("B", 0.50, 0.48, 0.52)]
    _tier(rows_narrow, "k", lam=1.0)
    assert len({r["k_tier"] for r in rows_narrow}) == 2

    rows_wide = [_row("A", 0.60, 0.58, 0.62), _row("B", 0.50, 0.48, 0.52)]
    _tier(rows_wide, "k", lam=10.0)
    assert len({r["k_tier"] for r in rows_wide}) == 1

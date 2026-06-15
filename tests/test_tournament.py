"""Structural tests for the loaded tournament and the Annex C table."""

from __future__ import annotations

from pathlib import Path

import pytest

from wc2026 import tournament as tmod

PROJECT = Path(__file__).resolve().parents[1]

# Per-slot eligible groups (bracket placeholders), keyed by R32 match number.
SLOT_ELIGIBLE = {
    74: set("ABCDF"), 77: set("CDFGH"), 79: set("CEFHI"), 80: set("EHIJK"),
    81: set("BEFIJ"), 82: set("AEHIJ"), 85: set("EFGIJ"), 87: set("DEIJL"),
}


@pytest.fixture(scope="module")
def T() -> tmod.Tournament:
    return tmod.load_tournament(PROJECT / "data")


def test_counts(T):
    assert T.n_teams == 48
    assert len(T.groups) == 12
    assert sum(len(v) for v in T.groups.values()) == 48
    assert len(T.r32) == 16
    assert len(T.r16_feeders) == 8


def test_team_index_consistency(T):
    # every team name unique and indexable
    assert len(set(T.teams)) == 48
    for name, i in T.idx.items():
        assert T.teams[i] == name


def test_third_table_full_and_valid(T):
    assert len(T.third_table) == 495  # C(12,8)
    for groups8, by_match in T.third_table.items():
        assert len(groups8) == 8
        # group conservation: each advancing group assigned exactly once
        assert set(by_match.values()) == set(groups8)
        # eligibility respected
        for match, grp in by_match.items():
            assert grp in SLOT_ELIGIBLE[match]


def test_known_annexc_row(T):
    key = frozenset("EFGHIJKL")
    assert T.third_table[key] == {79: "E", 85: "J", 81: "I", 74: "F",
                                  82: "H", 77: "G", 87: "L", 80: "K"}


def test_hosts_identified(T):
    host_names = {T.teams[i] for i in T.host_team_idx}
    assert host_names == {"United States", "Mexico", "Canada"}


def test_venue_countries_present(T):
    # all 16 R32 + 8 R16 matches must have a venue country for host logic
    for mm in T.r32:
        assert mm["match"] in T.venue_country
    for fm in T.r16_feeders:
        assert fm["match"] in T.venue_country

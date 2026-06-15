"""Load the verified 2026 tournament structure into arrays for simulation.

Inputs (data/external + data/processed), all produced/validated in P0/P1:
  - groups_2026.json            : 12 groups x 4 teams
  - team_ratings_2026.json      : Elo + FIFA rank per team
  - r32_bracket_2026.json       : R32 slot map + R16/QF feeders
  - third_place_table_2026.json : validated 495-row Annex C lookup
  - venues_2026.json            : per-knockout-match venue country (host effect)

Team index order is group order (A1..A4, B1..B4, ... L4) — stable and logged.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np

GROUP_LETTERS = list("ABCDEFGHIJKL")
# Venue country code -> team name (host nations).
HOST_COUNTRY_TO_TEAM = {"USA": "United States", "Mexico": "Mexico", "Canada": "Canada"}


@dataclass(frozen=True)
class Tournament:
    teams: list[str]
    elo: np.ndarray                       # (48,) float
    idx: dict[str, int]
    groups: dict[str, list[int]]          # letter -> 4 team indices
    group_of: list[str]                   # team idx -> group letter
    host_team_idx: frozenset[int]
    # R32: 16 matches. Each is (kind, home_ref, away_ref) where a ref is
    # ('winner', g) / ('runner', g) / ('third_slot', match_no).
    r32: list[dict]
    r16_feeders: list[dict]               # match -> (home 'W##', away 'W##')
    third_table: dict[frozenset, dict[int, str]]  # 8-group set -> {match_no: group}
    venue_country: dict[int, str]         # match_no -> country code
    third_slot_matches: tuple[int, ...]   # R32 match numbers with a third-place away slot

    @property
    def n_teams(self) -> int:
        return len(self.teams)


def _ref(token: str) -> tuple[str, object]:
    """Parse an R32 slot token into a typed reference."""
    token = token.strip()
    if token.startswith("1"):
        return ("winner", token[1])
    if token.startswith("2"):
        return ("runner", token[1])
    if token.startswith("3"):
        return ("third", None)  # resolved per-sim via the Annex C table
    raise ValueError(f"unrecognised slot token: {token}")


def load_tournament(data_dir: Path) -> Tournament:
    ext = Path(data_dir) / "external"
    proc = Path(data_dir) / "processed"

    groups_raw = json.loads((ext / "groups_2026.json").read_text(encoding="utf-8"))["groups"]
    ratings_raw = json.loads((ext / "team_ratings_2026.json").read_text(encoding="utf-8"))
    ratings = ratings_raw.get("teams", ratings_raw)
    bracket = json.loads((ext / "r32_bracket_2026.json").read_text(encoding="utf-8"))
    table_raw = json.loads((proc / "third_place_table_2026.json").read_text(encoding="utf-8"))
    venues_raw = json.loads((ext / "venues_2026.json").read_text(encoding="utf-8"))

    # Stable team order = group order.
    teams: list[str] = []
    groups: dict[str, list[int]] = {}
    group_of: list[str] = []
    for g in GROUP_LETTERS:
        groups[g] = []
        for team in groups_raw[g]:
            groups[g].append(len(teams))
            teams.append(team)
            group_of.append(g)
    idx = {t: i for i, t in enumerate(teams)}
    elo = np.array([float(ratings[t]["elo"]) for t in teams], dtype=float)

    host_team_idx = frozenset(
        idx[name] for name in HOST_COUNTRY_TO_TEAM.values() if name in idx
    )

    r32 = []
    third_slot_matches = []
    for m in bracket["round_of_32"]:
        away_token = m["away"]
        if away_token.startswith("3"):
            third_slot_matches.append(m["match"])
            away = ("third_slot", m["match"])
        else:
            away = _ref(away_token)
        r32.append({"match": m["match"], "home": _ref(m["home"]), "away": away})

    third_table: dict[frozenset, dict[int, str]] = {}
    for row in table_raw["rows"]:
        key = frozenset(row["groups"])
        # JSON keys are strings; normalise match numbers to int.
        third_table[key] = {int(k): v for k, v in row["by_match"].items()}

    venue_country = {e["match"]: e["country"] for e in venues_raw["knockout_matches"]}

    return Tournament(
        teams=teams,
        elo=elo,
        idx=idx,
        groups=groups,
        group_of=group_of,
        host_team_idx=host_team_idx,
        r32=r32,
        r16_feeders=bracket["round_of_16"],
        third_table=third_table,
        venue_country=venue_country,
        third_slot_matches=tuple(third_slot_matches),
    )


def parse_match_ref(token: str) -> int:
    """'W74' -> 74 (R16 feeder reference to an R32 match winner)."""
    m = re.match(r"W(\d+)", token)
    if not m:
        raise ValueError(f"expected W<match>, got {token}")
    return int(m.group(1))

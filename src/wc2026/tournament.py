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

# Each group has exactly this many teams (FIFA 2026 4-team groups).
TEAMS_PER_GROUP = 4
# R32 ref kinds the engine's resolve() can dispatch.
ALLOWED_REF_KINDS = frozenset({"winner", "runner", "third_slot"})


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


def _ref(token: str) -> tuple[str, str]:
    """Parse an R32 winner/runner slot token into a typed reference.

    Third-place slots are NOT handled here: they are routed via the
    ('third_slot', match_no) path in `load_tournament`, because their group is
    resolved per-simulation from the Annex C table and is not encoded in the
    token. A bare '3...' token therefore raises rather than returning a
    ('third', None) ref that engine.resolve() cannot dispatch.
    """
    token = token.strip()
    if token.startswith("1"):
        return ("winner", token[1])
    if token.startswith("2"):
        return ("runner", token[1])
    if token.startswith("3"):
        raise ValueError(
            f"third-place slot token {token!r} must be routed via "
            "('third_slot', match_no), not _ref"
        )
    raise ValueError(f"unrecognised slot token: {token}")


def _load_json(path: Path, key: str | None = None):
    """Read+parse a JSON file, re-raising with the file path (and key) on failure."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise type(exc)(f"failed reading {path}: {exc}") from exc
    if key is not None:
        try:
            return data[key]
        except (KeyError, TypeError) as exc:
            raise KeyError(f"missing key {key!r} in {path}") from exc
    return data


def _build_teams(
    groups_raw: dict,
) -> tuple[list[str], dict[str, list[int]], list[str], dict[str, int]]:
    """Stable team order = group order; assert each group has exactly 4 teams."""
    teams: list[str] = []
    groups: dict[str, list[int]] = {}
    group_of: list[str] = []
    for g in GROUP_LETTERS:
        if g not in groups_raw:
            raise KeyError(f"group {g!r} missing from groups_2026.json")
        members = groups_raw[g]
        if len(members) != TEAMS_PER_GROUP:
            raise ValueError(
                f"group {g!r} has {len(members)} teams, expected {TEAMS_PER_GROUP}"
            )
        groups[g] = []
        for team in members:
            groups[g].append(len(teams))
            teams.append(team)
            group_of.append(g)
    idx = {t: i for i, t in enumerate(teams)}
    return teams, groups, group_of, idx


def _build_elo(teams: list[str], ratings: dict) -> np.ndarray:
    """Per-team Elo vector; assert every team rated, finite and positive."""
    elo_vals = []
    for t in teams:
        try:
            elo_vals.append(float(ratings[t]["elo"]))
        except (KeyError, TypeError) as exc:
            raise KeyError(
                f"missing rating/elo for team {t!r} in team_ratings_2026.json"
            ) from exc
    elo = np.array(elo_vals, dtype=float)
    if not np.isfinite(elo).all():
        raise ValueError("non-finite elo rating(s) loaded from team_ratings_2026.json")
    if not np.all(elo > 0.0):
        raise ValueError("non-positive elo rating(s) loaded from team_ratings_2026.json")
    return elo


def _build_r32(bracket: dict) -> tuple[list[dict], list[int]]:
    """Parse the 16 R32 fixtures; assert every ref kind is engine-dispatchable."""
    r32: list[dict] = []
    third_slot_matches: list[int] = []

    def side_ref(token: str, match_no: int) -> tuple[str, object]:
        if token.startswith("3"):
            if match_no not in third_slot_matches:
                third_slot_matches.append(match_no)
            return ("third_slot", match_no)
        return _ref(token)

    for m in bracket["round_of_32"]:
        home = side_ref(m["home"], m["match"])
        away = side_ref(m["away"], m["match"])
        if home[0] not in ALLOWED_REF_KINDS or away[0] not in ALLOWED_REF_KINDS:
            raise AssertionError(
                f"R32 match {m['match']} ref kind not in {sorted(ALLOWED_REF_KINDS)}"
            )
        r32.append({"match": m["match"], "home": home, "away": away})
    return r32, third_slot_matches


def load_tournament(data_dir: Path) -> Tournament:
    ext = Path(data_dir) / "external"
    proc = Path(data_dir) / "processed"

    groups_raw = _load_json(ext / "groups_2026.json", "groups")
    ratings_raw = _load_json(ext / "team_ratings_2026.json")
    ratings = ratings_raw.get("teams", ratings_raw)
    bracket = _load_json(ext / "r32_bracket_2026.json")
    table_raw = _load_json(proc / "third_place_table_2026.json")
    venues_raw = _load_json(ext / "venues_2026.json")

    teams, groups, group_of, idx = _build_teams(groups_raw)
    elo = _build_elo(teams, ratings)

    host_team_idx = frozenset(
        idx[name] for name in HOST_COUNTRY_TO_TEAM.values() if name in idx
    )

    r32, third_slot_matches = _build_r32(bracket)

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

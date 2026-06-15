"""R2 — point-in-time Elo recompute from the match stream (leak-free).

Each match t is rated with the PRE-match ratings R(t-) (built only from matches
strictly before t under a deterministic total order); ratings are updated with
match t's result only AFTER R(t-) is recorded. By construction R(t-) is invariant
to match t's own score (unit-tested).

World Football Elo update (eloratings.net, Wikipedia-tier — a definition of the
rating system, not tunables of this project):
    R' = R + K * G * (W - We),  We = 1/(10^(-dr/400)+1),  dr = R_home - R_away + H
K by match importance; G the goal-difference multiplier; H=+100 home (0 neutral).

Absolute levels are not reconciled to eloratings.net (different seeding); the
relative, point-in-time series is what the match-model fit consumes. The final
series is reconciled against the 2026 snapshot as a *rank* consistency check only.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# K-factor by match importance (eloratings.net definition).
K_WORLD_CUP = 60.0
K_CONTINENTAL_FINAL = 50.0
K_QUALIFIER_OR_NATIONS = 40.0
K_OTHER_TOURNAMENT = 30.0
K_FRIENDLY = 20.0
ELO_HOME = 100.0
INITIAL_ELO = 1500.0  # common seed for an unseen team (relative series; scale absorbed downstream)

_CONTINENTAL = (
    "UEFA Euro", "Copa América", "Copa America", "African Cup of Nations",
    "African Nations Cup", "AFC Asian Cup", "Gold Cup", "Oceania Nations Cup",
    "CONCACAF Championship",
)


def k_factor(tournament: str) -> float:
    """Map a tournament label to its Elo K-factor."""
    t = tournament or ""
    tl = t.lower()
    if "friendly" in tl:
        return K_FRIENDLY
    if "world cup" in tl and "qualification" not in tl:
        return K_WORLD_CUP
    if "qualification" in tl or "nations league" in tl:
        return K_QUALIFIER_OR_NATIONS
    if any(c.lower() in tl for c in _CONTINENTAL):
        return K_CONTINENTAL_FINAL
    return K_OTHER_TOURNAMENT


def _g_multiplier(diff: int) -> float:
    ad = abs(int(diff))
    if ad <= 1:
        return 1.0
    if ad == 2:  # noqa: PLR2004 (goal-difference of exactly 2)
        return 1.5
    return (11.0 + ad) / 8.0


def load_matches(csv_path) -> pd.DataFrame:
    """Load + clean the match stream under a deterministic total order."""
    df = pd.read_csv(csv_path)
    df = df.dropna(subset=["home_score", "away_score"]).copy()
    df["home_score"] = df["home_score"].astype(int)
    df["away_score"] = df["away_score"].astype(int)
    df["neutral"] = df["neutral"].astype(str).str.upper().eq("TRUE")
    df["date"] = pd.to_datetime(df["date"])
    # total deterministic order (results.csv is day-granular): date, home, away
    df = df.sort_values(["date", "home_team", "away_team"], kind="mergesort").reset_index(drop=True)
    return df


def compute_elo_series(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float]]:
    """Augment matches with pre-match ratings R(t-); return (df, final_ratings).

    Adds columns home_elo_pre, away_elo_pre (the leak-free covariates) and the
    per-team rolling uncertainty proxy (rd_home, rd_away) = running std of that
    team's recent Elo increments (a documented stand-in for Glicko-2 RD).
    """
    rating: dict[str, float] = {}
    recent: dict[str, list[float]] = {}
    hp, ap, rdh, rda = [], [], [], []
    for r in df.itertuples(index=False):
        rh = rating.get(r.home_team, INITIAL_ELO)
        ra = rating.get(r.away_team, INITIAL_ELO)
        hp.append(rh)
        ap.append(ra)
        rdh.append(float(np.std(recent[r.home_team])) if recent.get(r.home_team) else np.nan)
        rda.append(float(np.std(recent[r.away_team])) if recent.get(r.away_team) else np.nan)
        # update AFTER recording pre-match ratings
        h = ELO_HOME if not r.neutral else 0.0
        dr = rh - ra + h
        we = 1.0 / (10.0 ** (-dr / 400.0) + 1.0)
        w = 1.0 if r.home_score > r.away_score else (0.5 if r.home_score == r.away_score else 0.0)
        k = k_factor(r.tournament) * _g_multiplier(r.home_score - r.away_score)
        delta = k * (w - we)
        rating[r.home_team] = rh + delta
        rating[r.away_team] = ra - delta
        recent.setdefault(r.home_team, []).append(delta)
        recent.setdefault(r.away_team, []).append(-delta)
        # keep only the last 20 increments for the RD proxy
        recent[r.home_team] = recent[r.home_team][-20:]
        recent[r.away_team] = recent[r.away_team][-20:]
    out = df.copy()
    out["home_elo_pre"] = hp
    out["away_elo_pre"] = ap
    out["rd_home"] = rdh
    out["rd_away"] = rda
    return out, rating

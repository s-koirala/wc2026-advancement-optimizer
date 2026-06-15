"""Monte-Carlo bracket engine: simulate group stage -> R32 -> R16.

Targets are *reach R16* (win the R32 match) and *reach QF* (win the R16 match),
so the engine simulates through the R16 round and records a boolean reach tensor
R[n_sims, n_teams, 2] with channel 0 = reached R16, channel 1 = reached QF.

Vectorised across simulations: every match's rating difference is constant across
sims (ratings are fixed), so each fixture's scorelines are sampled for all sims at
once; knockout rounds gather team identities per sim.

Host advantage (methodology M-host, flagged assumptions):
  - Group stage: the three host nations (USA/Mexico/Canada) receive the Elo home
    bonus in all their group matches (they play at home); group-match venues were
    not collected, so this is a documented approximation.
  - Knockout: the home bonus is applied only when a participating team is the host
    of the specific match's venue country (venues are known per knockout match).
"""

from __future__ import annotations

import numpy as np

from .match_model import ELO_HOME_ADVANTAGE, MatchModel
from .tournament import GROUP_LETTERS, HOST_COUNTRY_TO_TEAM, Tournament, parse_match_ref

# Round-robin matchups among 4 group slots.
_RR = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]

# Lexicographic rank key multipliers: pts dominates gd dominates gs dominates lots.
# `# justify:` chosen large enough to keep strict lexicographic ordering given the
# bounded ranges of a 3-match group (pts<=9, |gd|<~18, gs<~25); not tunables.
_K_PTS, _K_GD, _K_GS = 1_000_000.0, 1_000.0, 10.0


def _rank_key(
    pts: np.ndarray, gd: np.ndarray, gs: np.ndarray, lots: np.ndarray
) -> np.ndarray:
    """Lexicographic group-rank score: pts > gd > gs > drawn-lots tiebreak."""
    return pts * _K_PTS + gd * _K_GD + gs * _K_GS + lots


def build_third_assignment(
    T: Tournament, slot_matches: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Precompute the Annex C mask -> per-slot group-row assignment lookup.

    Returns (mask_keys, assign_rows) sorted by mask_keys, where assign_rows[r, j]
    is the GROUP_LETTERS row index of the third-placed team that fills the j-th
    sorted third-slot match for the 8-group set encoded by mask_keys[r]. Mapping is
    by receiving-winner order (via the table's by_match), NOT positional.
    """
    letter_to_row = {g: i for i, g in enumerate(GROUP_LETTERS)}
    mask_keys, assign_rows = [], []
    for groups8, by_match in T.third_table.items():
        m = sum(1 << letter_to_row[g] for g in groups8)
        mask_keys.append(m)
        assign_rows.append([letter_to_row[by_match[mm]] for mm in slot_matches])
    mask_keys = np.array(mask_keys)
    assign_rows = np.array(assign_rows)
    sort_idx = np.argsort(mask_keys)
    return mask_keys[sort_idx], assign_rows[sort_idx]


def _play_knockout(
    rng: np.random.Generator,
    model: MatchModel,
    T: Tournament,
    home: np.ndarray,
    away: np.ndarray,
    match_no: int,
    host_team: dict[str, int],
) -> np.ndarray:
    """Vectorised knockout result; returns winner team-index array (n_sims,)."""
    elo = T.elo
    country = T.venue_country.get(match_no)
    host_idx = host_team.get(country, -1)
    hadj_home = np.where(home == host_idx, ELO_HOME_ADVANTAGE, 0.0)
    hadj_away = np.where(away == host_idx, ELO_HOME_ADVANTAGE, 0.0)
    dr = (elo[home] + hadj_home) - (elo[away] + hadj_away)

    gh, ga = model.sample_scores(rng, dr)
    tie = gh == ga
    if np.any(tie):
        eh, ea = model.sample_extra_time(rng, dr[tie])
        gh_t, ga_t = gh[tie] + eh, ga[tie] + ea
        still = gh_t == ga_t
        # penalties for those still level
        if np.any(still):
            p = model.penalty_winner_prob(dr[tie][still])
            p = np.clip(p, 0.0, 1.0)  # defensive: shootout prob must lie in [0, 1]
            assert np.all((p >= 0.0) & (p <= 1.0))
            home_wins_pens = rng.random(p.shape) < p
            # Past here gh/ga are win-encoding counters, not goals: a +1 nudge on
            # the shootout winner makes the gh>ga comparison below pick the winner.
            nudge_h = np.where(home_wins_pens, 1, 0)
            nudge_a = np.where(home_wins_pens, 0, 1)
            gh_t = gh_t.astype(int)
            ga_t = ga_t.astype(int)
            gh_t[still] += nudge_h
            ga_t[still] += nudge_a
        gh = gh.astype(int)
        ga = ga.astype(int)
        gh[tie] = gh_t
        ga[tie] = ga_t
    return np.where(gh > ga, home, away)


def simulate(
    rng: np.random.Generator, model: MatchModel, T: Tournament, n_sims: int
) -> np.ndarray:
    """Simulate group->R32->R16; return reach tensor R[n_sims, n_teams, 2] (0=R16, 1=QF)."""
    if n_sims < 1:
        raise ValueError("n_sims must be >= 1")
    n = T.n_teams
    elo = T.elo
    host_bonus = np.zeros(n)
    for i in T.host_team_idx:
        host_bonus[i] = ELO_HOME_ADVANTAGE
    host_team = {c: T.idx.get(name, -1) for c, name in HOST_COUNTRY_TO_TEAM.items()}

    # ---- Group stage -----------------------------------------------------
    rank1, rank2, rank3, third_key = {}, {}, {}, {}
    for g in GROUP_LETTERS:
        slots = np.array(T.groups[g])               # (4,) global team indices
        pts = np.zeros((4, n_sims))
        gd = np.zeros((4, n_sims))
        gs = np.zeros((4, n_sims))
        for a, b in _RR:
            ta, tb = slots[a], slots[b]
            dr = np.full(n_sims, (elo[ta] + host_bonus[ta]) - (elo[tb] + host_bonus[tb]))
            ga_, gb_ = model.sample_scores(rng, dr)
            gd[a] += ga_ - gb_
            gd[b] += gb_ - ga_
            gs[a] += ga_
            gs[b] += gb_
            pts[a] += np.where(ga_ > gb_, 3, np.where(ga_ == gb_, 1, 0))
            pts[b] += np.where(gb_ > ga_, 3, np.where(ga_ == gb_, 1, 0))
        lots = rng.random((4, n_sims))              # drawing of lots (proxy for h2h/fair-play)
        key = _rank_key(pts, gd, gs, lots)
        order = np.argsort(-key, axis=0)            # (4, n_sims), order[0]=1st place slot
        ar = np.arange(n_sims)
        rank1[g] = slots[order[0]]
        rank2[g] = slots[order[1]]
        rank3[g] = slots[order[2]]
        third_key[g] = key[order[2], ar]

    # ---- Best-8 third-placed teams + Annex C routing ---------------------
    keys12 = np.vstack([third_key[g] for g in GROUP_LETTERS])      # (12, n_sims)
    group_third_team = np.vstack([rank3[g] for g in GROUP_LETTERS])  # (12, n_sims)
    top8 = np.argsort(-keys12, axis=0)[:8]                          # (8, n_sims) group rows
    quals = np.zeros((12, n_sims), dtype=bool)
    quals[top8, np.arange(n_sims)] = True
    masks = (quals * (1 << np.arange(12))[:, None]).sum(axis=0)     # (n_sims,) 12-bit set id

    # Precompute mask -> assignment over the 8 third-slot matches (sorted).
    slot_matches = np.array(sorted(T.third_slot_matches))          # (8,)
    mask_keys, assign_rows = build_third_assignment(T, slot_matches)  # (495,), (495, 8)

    row_per_sim = np.searchsorted(mask_keys, masks)
    # Clip first so an out-of-range insertion point cannot IndexError before the
    # membership check; a clipped row whose key != mask still trips the RuntimeError.
    row_per_sim = np.clip(row_per_sim, 0, len(mask_keys) - 1)
    if not np.all(mask_keys[row_per_sim] == masks):
        raise RuntimeError("a simulated 8-group set is absent from the Annex C table")
    filling_group = assign_rows[row_per_sim]                       # (n_sims, 8) group rows
    ar = np.arange(n_sims)
    third_slot_team = {
        int(slot_matches[j]): group_third_team[filling_group[:, j], ar] for j in range(8)
    }

    # ---- Resolve R32 home/away team arrays -------------------------------
    def resolve(ref, match_no):
        kind, val = ref
        if kind == "winner":
            return rank1[val]
        if kind == "runner":
            return rank2[val]
        if kind == "third_slot":
            return third_slot_team[match_no]
        raise ValueError(kind)

    reach = np.zeros((n_sims, n, 2), dtype=bool)
    r32_winner = {}
    for mm in T.r32:
        home = resolve(mm["home"], mm["match"])
        away = resolve(mm["away"], mm["match"])
        w = _play_knockout(rng, model, T, home, away, mm["match"], host_team)
        r32_winner[mm["match"]] = w
        reach[ar, w, 0] = True                     # winning R32 == reaching R16

    # ---- R16 -> reach QF -------------------------------------------------
    for fm in T.r16_feeders:
        home = r32_winner[parse_match_ref(fm["home"])]
        away = r32_winner[parse_match_ref(fm["away"])]
        w = _play_knockout(rng, model, T, home, away, fm["match"], host_team)
        reach[ar, w, 1] = True                     # winning R16 == reaching QF

    return reach

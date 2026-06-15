"""Match-outcome model: strength ratings -> scoreline distribution.

Design anchor: research/01_hypothesis_register/design_H001_2026-06-15.md §5, and
docs/methodology/methodology_match-outcome-models_2026-06-15.md.

Approach (self-contained, no magic constants):
  - Each team has a strength rating R (World Football Elo, eloratings.net).
  - For a match, the rating difference dr = R_i - R_j + H, where H is the
    home/host advantage in Elo points, applied ONLY when a team plays at a venue
    in its own nation (host effect); 0 at neutral venues.
  - Goals are modelled as (near-)independent Poisson with means lambda_i, lambda_j:
        log lambda_i = b0 + 0.5 * b1 * dr
        log lambda_j = b0 - 0.5 * b1 * dr
    so that the expected total at dr=0 is 2*exp(b0) and the supremacy is governed
    by b1*dr.
  - b0 is fixed by the corpus mean match total mu_total: b0 = log(mu_total / 2).
  - b1 (the rating->goals scale) is SOLVED, not chosen: it is fit so the Poisson
    win-probability supremacy P(i win) - P(j win) tracks the Elo win-expectancy
    supremacy (2*We - 1) over the empirical distribution of rating gaps in the
    field. This ties the goal model to the cited Elo mapping with no free knob.

Quantities still requiring a historical fit (deferred to P3, flagged here):
  - the Dixon-Coles low-score dependence rho (default 0 == independent Poisson);
  - mu_total when no corpus/market estimate is supplied.

Extra-time and penalty resolution are STATED ASSUMPTIONS (methodology M4/M5);
their parameters carry `# justify:` anchors and are surfaced for sensitivity.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import optimize, stats

# Elo home-advantage constant, in Elo points.
# `# justify:` eloratings.net documented home-advantage value (a measured constant
# of the rating system, not a tunable of this model). Applied only at host venues.
ELO_HOME_ADVANTAGE = 100.0

# Provisional mean match total used to fix b0 until the P3 historical-corpus ML
# estimate is supplied; `# justify:` documented as provisional (no silent magic
# number). Single source of record — referenced by run_simulation + the tests so
# the provisional total is not duplicated across modules.
MU_TOTAL_PROVISIONAL = 2.75

# Extra-time exposure fraction relative to 90 minutes.
# `# justify:` STATED stationary-intensity assumption (methodology M4); 30 of 90
# regulation minutes. Surfaced for the P7 sensitivity gate, not a free fit.
EXTRA_TIME_FRACTION = 30.0 / 90.0


def elo_win_expectancy(dr: np.ndarray | float) -> np.ndarray | float:
    """Elo win expectancy We = 1 / (10^(-dr/400) + 1). Cited Elo formula."""
    return 1.0 / (np.power(10.0, -np.asarray(dr) / 400.0) + 1.0)


def _poisson_win_supremacy(b1: float, dr: np.ndarray, b0: float, max_goals: int) -> np.ndarray:
    """P(i win) - P(j win) under independent Poisson(lambda_i, lambda_j)."""
    lam_i = np.exp(b0 + 0.5 * b1 * dr)
    lam_j = np.exp(b0 - 0.5 * b1 * dr)
    g = np.arange(max_goals + 1)
    # P(G_i = a), P(G_j = b) for each match (rows) and goal count (cols).
    pi = stats.poisson.pmf(g[None, :], lam_i[:, None])
    pj = stats.poisson.pmf(g[None, :], lam_j[:, None])
    # P(i win) = sum_{a>b} pi[a] pj[b]; build via cumulative.
    cj_lt = np.cumsum(pj, axis=1) - pj  # P(G_j < a) at each a
    p_i_win = np.sum(pi * cj_lt, axis=1)
    ci_lt = np.cumsum(pi, axis=1) - pi
    p_j_win = np.sum(pj * ci_lt, axis=1)
    return p_i_win - p_j_win


@dataclass(frozen=True)
class MatchModel:
    """Calibrated rating->scoreline model.

    Parameters
    ----------
    b0, b1 : float
        Log-baseline and rating->goals scale (b1 solved by `calibrate`).
    rho : float
        Dixon-Coles low-score dependence (0 == independent Poisson; non-zero
        requires a historical fit, deferred to P3).
    max_goals : int
        Truncation of the Poisson support for exact PMF work (sampling is exact).
    """

    b0: float
    b1: float
    rho: float = 0.0
    max_goals: int = 15

    def goal_means(self, dr: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
        dr = np.asarray(dr, dtype=float)
        return np.exp(self.b0 + 0.5 * self.b1 * dr), np.exp(self.b0 - 0.5 * self.b1 * dr)

    def sample_scores(
        self, rng: np.random.Generator, dr: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Vectorised scoreline draw for an array of rating differences `dr`.

        Independent Poisson sampling (rho=0). When rho != 0 the marginal means are
        unchanged and only low-score joint probabilities shift; for argmax-level
        advancement work the independent sampler is used and rho enters only the
        exact-PMF diagnostics (documented limitation, see P3).
        """
        lam_i, lam_j = self.goal_means(dr)
        return rng.poisson(lam_i), rng.poisson(lam_j)

    def sample_extra_time(
        self, rng: np.random.Generator, dr: np.ndarray
    ) -> tuple[np.ndarray, np.ndarray]:
        """Extra-time goals: same per-minute intensity scaled to 30 minutes."""
        lam_i, lam_j = self.goal_means(dr)
        return (
            rng.poisson(lam_i * EXTRA_TIME_FRACTION),
            rng.poisson(lam_j * EXTRA_TIME_FRACTION),
        )

    def penalty_winner_prob(self, dr: np.ndarray) -> np.ndarray:
        """P(team i wins the shootout).

        STATED ASSUMPTION (methodology M5): a near-coin with a weak strength tilt,
        bounded so the shootout never reproduces open-play dominance. Default tilt
        slope is 0 (pure coin) until a historical shootout fit is supplied (P3);
        kept as a function of dr so the P7 sensitivity gate can vary it.
        """
        # `# justify: 0.5` null-predictability prior pending a historical shootout
        # model (methodology M5); strength tilt slope defaults to 0.
        return np.full(np.shape(dr), 0.5)


def calibrate(
    ratings: np.ndarray,
    mu_total: float,
    *,
    max_goals: int = 15,
) -> MatchModel:
    """Solve (b0, b1) from the field's rating spread and a corpus mean total.

    b0 = log(mu_total / 2) fixes the average match total. b1 is solved so the
    Poisson win-probability supremacy matches the Elo win-expectancy supremacy
    (2*We - 1) over the empirical distribution of pairwise rating gaps among the
    supplied `ratings` (the actual 48-team field) -- a data-driven solve, not a
    chosen constant.
    """
    if mu_total <= 0:
        raise ValueError("mu_total must be positive")
    b0 = np.log(mu_total / 2.0)

    r = np.asarray(ratings, dtype=float)
    # All ordered pairwise rating gaps in the field (neutral venue, H=0).
    dr = (r[:, None] - r[None, :]).ravel()
    dr = dr[dr != 0.0]
    target = 2.0 * np.asarray(elo_win_expectancy(dr)) - 1.0  # Elo supremacy

    def loss(b1: float) -> float:
        pred = _poisson_win_supremacy(b1, dr, b0, max_goals)
        return float(np.sum((pred - target) ** 2))

    # b1 > 0; bracketed scalar minimisation. Upper bound generous; solution interior.
    res = optimize.minimize_scalar(loss, bounds=(1e-4, 0.02), method="bounded")
    if not res.success:
        raise RuntimeError(f"b1 calibration failed: {res.message}")
    return MatchModel(b0=b0, b1=float(res.x), rho=0.0, max_goals=max_goals)

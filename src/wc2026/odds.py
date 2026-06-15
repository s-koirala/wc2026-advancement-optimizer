"""Odds conversion + advancement-market de-vig (survivor-count normalization).

For an advancement market with a KNOWN survivor count K (reach-R16: 16, reach-QF: 8),
the true per-team probabilities sum to K. With partial (favourite-only) coverage, the
uncovered longshots are filled with the model's own marginal and the covered teams'
vig-inclusive implied probabilities are normalized so the whole field sums to K. This
removes the book margin and accounts for the longshot tail. Documented approximation:
no per-team NO price is available for a direct two-way de-vig.
"""

from __future__ import annotations


def american_to_decimal(o: float) -> float:
    """American moneyline -> decimal odds."""
    return 1.0 + (100.0 / -o if o < 0 else o / 100.0)


def american_to_implied(o: float) -> float:
    """American moneyline -> vig-inclusive implied probability."""
    return (-o) / (-o + 100.0) if o < 0 else 100.0 / (o + 100.0)


def devig_advancement(market: dict, model_p: dict, survivors: float) -> dict:
    """{team: de-vigged q} for covered teams via survivor-count normalization.

    `market`: {team: american_odds} (partial coverage). `model_p`: {team: model prob}
    over the FULL field. `survivors`: K (e.g. 16 for reach-R16). Covered teams are scaled
    so covered-de-vigged + uncovered-model-mass = K.
    """
    covered = {t: american_to_implied(o) for t, o in market.items() if t in model_p}
    if not covered:
        return {}
    uncovered_mass = sum(p for t, p in model_p.items() if t not in covered)
    target_covered = max(survivors - uncovered_mass, 1e-9)
    s = sum(covered.values())
    return {t: min(1.0, v * target_covered / s) for t, v in covered.items()}

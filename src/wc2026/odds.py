"""Odds conversion + advancement-market MODEL-MARKET HYBRID de-vig.

For an advancement market with a KNOWN survivor count K (reach-R16: 16, reach-QF: 8),
the true per-team probabilities sum to K. Coverage is partial (favourite-only), so the
uncovered longshots are filled with the MODEL's own marginal and the covered teams'
vig-inclusive implied probabilities are scaled so the whole field sums to K. This removes
the book margin AND accounts for the longshot tail.

This is therefore a MODEL-MARKET HYBRID estimate, not a pure market de-vig:

- The uncovered tail is model-filled, so any subsequent "model-vs-market" gap is PARTLY
  model-vs-itself (circularity caveat — the comparison is not a clean market reference).
- Each covered q is CLAMPED to at most its own vig-inclusive implied probability. A de-vig
  removes margin, it must never inflate a covered team's probability ABOVE its raw quoted
  (vig-inclusive) implied. Without the clamp, a large uncovered model mass could push the
  covered scale factor > 1 and manufacture probability the book never quoted.

Documented approximation: no per-team NO price is available for a direct two-way de-vig
(Shin / power-method de-vig with nested-round isotonic monotonicity is deferred).
"""

from __future__ import annotations


def american_to_decimal(o: float) -> float:
    """American moneyline -> decimal odds."""
    return 1.0 + (100.0 / -o if o < 0 else o / 100.0)


def american_to_implied(o: float) -> float:
    """American moneyline -> vig-inclusive implied probability."""
    return (-o) / (-o + 100.0) if o < 0 else 100.0 / (o + 100.0)


def devig_advancement(market: dict, model_p: dict, survivors: float) -> dict:
    """{team: hybrid de-vigged q} for covered teams via survivor-count normalization.

    MODEL-MARKET HYBRID (see module docstring): the covered teams' vig-inclusive implied
    probabilities are scaled so covered-de-vigged + uncovered-model-mass = ``survivors``,
    then each covered q is clamped to ``<=`` its own vig-inclusive implied probability.

    `market`: {team: american_odds} (partial coverage). `model_p`: {team: model prob} over
    the FULL field. `survivors`: K (e.g. 16 for reach-R16).

    Raises:
        ValueError: if the uncovered model mass alone meets or exceeds ``survivors`` (no
            probability mass is left for the covered favourites — a degenerate board /
            survivor-count mismatch). We refuse to silently floor this to a tiny positive
            number, because that would manufacture a meaningless de-vig.
    """
    covered = {t: american_to_implied(o) for t, o in market.items() if t in model_p}
    if not covered:
        return {}
    uncovered_mass = sum(p for t, p in model_p.items() if t not in covered)
    if uncovered_mass >= survivors:
        raise ValueError(
            f"uncovered model mass ({uncovered_mass:.4f}) >= survivors ({survivors}): "
            "no probability mass remains for the covered favourites. The survivor count "
            "or the board coverage is inconsistent; refusing to floor silently."
        )
    target_covered = survivors - uncovered_mass
    s = sum(covered.values())
    # Scale covered implied probabilities to the residual survivor mass, then clamp each q
    # to its own vig-inclusive implied: a de-vig removes margin, never inflates above raw.
    return {t: min(v, v * target_covered / s) for t, v in covered.items()}

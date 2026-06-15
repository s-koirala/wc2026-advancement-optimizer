"""P6 — uncertainty and selection-bias control for the chosen combination(s).

Two distinct questions (per methodology_uncertainty-and-selection-bias):
  (a) Monte-Carlo distinguishability of the argmax from its runner-ups — handled
      here by the joint (correlated) sampling distribution of the top-K combinations'
      probabilities, i.e. a max-statistic over the family.
  (b) Model/parameter uncertainty — handled by a re-simulation ensemble under
      perturbed strengths (in the run script), the dominant uncertainty source.

The top-K combinations share simulation rows, so their estimates are correlated;
the multiplicity-adjusted distinguishability uses the empirical covariance of the
indicator matrix and the CLT (asymptotic bootstrap-of-the-maximum), not K
independent binomials.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .optimize import Combination, joint_indicator


def mc_se(p: float, n: int) -> float:
    """Monte-Carlo standard error of a probability estimate."""
    return float(np.sqrt(p * (1.0 - p) / n))


def normal_ci(p: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wald CI clipped to [0,1]. z=1.96 -> 95%."""
    se = mc_se(p, n)
    return (max(0.0, p - z * se), min(1.0, p + z * se))


def indicator_matrix(reach: np.ndarray, combos: list[Combination]) -> np.ndarray:
    """(n_sims, K) float32 joint indicators for the K combinations."""
    return np.column_stack(
        [joint_indicator(reach, c.r16, c.qf) for c in combos]
    ).astype(np.float32)


@dataclass(frozen=True)
class Distinguishability:
    p_hat: np.ndarray          # (K,) point estimates
    se: np.ndarray             # (K,) MC standard errors
    p_argmax: np.ndarray       # (K,) P(combo is the family argmax) under MC resampling
    indistinguishable: list[int]  # indices not separable from the leader


def maxstat_distinguishability(
    reach: np.ndarray,
    combos: list[Combination],
    rng: np.random.Generator,
    n_draws: int = 20_000,
    member_threshold: float = 0.05,
) -> Distinguishability:
    """Multiplicity-adjusted argmax distinguishability over the top-K family.

    Samples the joint (correlated) distribution of the K probability estimates from
    N(p_hat, Cov/ n) -- Cov the empirical covariance of the indicator matrix -- and
    reports, for each combination, the probability it is the family argmax. The
    indistinguishability set is every combination that is the argmax in at least
    `member_threshold` of draws (i.e. not separable from the leader under MC noise).
    """
    ind = indicator_matrix(reach, combos)
    n = ind.shape[0]
    p_hat = ind.mean(0)
    cov = np.cov(ind, rowvar=False) / n          # sampling covariance of the means
    draws = rng.multivariate_normal(p_hat, cov, size=n_draws)
    arg = draws.argmax(axis=1)
    counts = np.bincount(arg, minlength=len(combos))
    p_argmax = counts / n_draws
    se = np.array([mc_se(float(p), n) for p in p_hat])
    members = [i for i, pa in enumerate(p_argmax) if pa >= member_threshold]
    return Distinguishability(p_hat=p_hat, se=se, p_argmax=p_argmax, indistinguishable=members)

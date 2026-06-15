"""P5 — joint-advancement combination optimization.

Objective: choose 4 distinct teams — 2 labelled *reach R16*, 2 labelled *reach QF*
— maximizing the joint probability P(A,B in R16 and C,D in QF). The joint is read
off the reach tensor as an empirical co-occurrence frequency, so the full
dependence structure (within-group competition, same-quadrant QF mutual
exclusivity) is captured exactly: structurally-impossible pairs return ~0 with no
need for a separate screen (verified in P7).

Efficient computation: the joint count for an R16 pair (a,b) and a QF pair (c,d) is
the dot product over replicates of v_ab = X[:,a]&X[:,b] and w_cd = Y[:,c]&Y[:,d],
so the full candidate matrix is V @ W.T. Teams that never reach a round (p=0) cannot
be in any positive-joint optimum and are pruned exactly.
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations

import numpy as np


@dataclass(frozen=True)
class Combination:
    r16: tuple[int, int]   # team indices labelled "reach R16"
    qf: tuple[int, int]    # team indices labelled "reach QF"
    p: float               # joint probability estimate

    def teams(self) -> tuple[int, int, int, int]:
        """The four team indices of this combination: (r16_a, r16_b, qf_a, qf_b)."""
        return (*self.r16, *self.qf)


def joint_indicator(reach: np.ndarray, r16: tuple[int, int], qf: tuple[int, int]) -> np.ndarray:
    """Per-replicate boolean joint indicator for one labelled combination."""
    a, b = r16
    c, d = qf
    return reach[:, a, 0] & reach[:, b, 0] & reach[:, c, 1] & reach[:, d, 1]


def joint_prob(reach: np.ndarray, r16: tuple[int, int], qf: tuple[int, int]) -> float:
    """Empirical joint probability that the r16 pair reaches R16 and the qf pair QF.

    The mean over replicates of the per-replicate boolean joint indicator; captures
    the full dependence structure (group competition, same-quadrant mutual exclusion)
    exactly, with no independence assumption.
    """
    return float(joint_indicator(reach, r16, qf).mean())


def _pairs(idx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    pairs = list(combinations(idx.tolist(), 2))
    arr = np.array(pairs, dtype=int) if pairs else np.empty((0, 2), dtype=int)
    return arr[:, 0], arr[:, 1]


def optimize(reach: np.ndarray, top_k: int = 50) -> list[Combination]:
    """Rank labelled (2xR16, 2xQF) distinct-team combinations by joint probability.

    Returns the top_k combinations (descending p). Pairs sharing a team between the
    R16 and QF legs are excluded (4 distinct teams required).
    """
    if reach.ndim != 3 or reach.shape[2] != 2:  # noqa: PLR2004 (tensor shape)
        raise ValueError("reach must be (n_sims, n_teams, 2)")
    n_sims = reach.shape[0]
    x = reach[:, :, 0].astype(np.float32)
    y = reach[:, :, 1].astype(np.float32)
    p_r16 = x.mean(0)
    p_qf = y.mean(0)

    r16_idx = np.where(p_r16 > 0)[0]
    qf_idx = np.where(p_qf > 0)[0]
    a_arr, b_arr = _pairs(r16_idx)
    c_arr, d_arr = _pairs(qf_idx)
    if len(a_arr) == 0 or len(c_arr) == 0:
        return []

    # V[(ab), s] and W[(cd), s]; joint count matrix = V @ W.T.
    v = (x[:, a_arr] * x[:, b_arr]).T            # (n_r16pairs, n_sims)
    w = (y[:, c_arr] * y[:, d_arr]).T            # (n_qfpairs,  n_sims)
    joint = (v @ w.T) / n_sims                   # (n_r16pairs, n_qfpairs)

    # Exclude combinations sharing a team between the two legs.
    shared = (
        (a_arr[:, None] == c_arr[None, :]) | (a_arr[:, None] == d_arr[None, :])
        | (b_arr[:, None] == c_arr[None, :]) | (b_arr[:, None] == d_arr[None, :])
    )
    joint[shared] = -1.0

    k = min(top_k, joint.size)
    flat = joint.ravel()
    top = np.argpartition(-flat, k - 1)[:k]
    top = top[np.argsort(-flat[top])]
    n_qf = len(c_arr)
    out: list[Combination] = []
    for f in top:
        i, j = divmod(int(f), n_qf)
        if flat[f] < 0:
            continue
        out.append(
            Combination(
                r16=(int(a_arr[i]), int(b_arr[i])),
                qf=(int(c_arr[j]), int(d_arr[j])),
                p=float(flat[f]),
            )
        )
    return out

"""Shared I/O helpers used across the P3-P8 scripts.

Centralizes two utilities that were duplicated in the run scripts: latest-file
discovery by glob pattern and American (moneyline) odds -> implied probability.
"""

from __future__ import annotations

import glob
from pathlib import Path


def latest(project: Path, pattern: str) -> Path:
    """Return the last path (lexicographic sort) matching `project / pattern`.

    Raises SystemExit if no file matches, so callers fail fast with a clear
    message rather than indexing an empty list.
    """
    files = sorted(glob.glob(str(Path(project) / pattern)))
    if not files:
        raise SystemExit(f"no file matching {pattern}")
    return Path(files[-1])


def american_to_prob(odds: float) -> float:
    """American (moneyline) odds -> implied probability.

    Moneyline convention: negative odds -> (-o)/(-o+100); positive odds ->
    100/(o+100). The bookmaker margin (vig) is NOT removed, so the returned
    probability is biased high for one-sided quotes.
    """
    return (-odds) / (-odds + 100.0) if odds < 0 else 100.0 / (odds + 100.0)

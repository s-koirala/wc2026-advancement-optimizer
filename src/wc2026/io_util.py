"""Shared I/O helpers used across the P3-P8 scripts.

Centralizes utilities that were duplicated in the run scripts: latest-file discovery
by glob pattern, American (moneyline) odds -> implied probability, and a guarded JSON
loader that fails fast with a clear SystemExit on a missing/invalid/incomplete file.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path
from typing import Any


def load_json(path: Path, *, require: tuple[str, ...] = ()) -> Any:
    """Load JSON from `path`, raising SystemExit on any load/validation failure.

    Guards every external/artifact JSON read so a missing input, a truncated/corrupt
    file, or a schema drift surfaces as a single clear ``SystemExit(missing/invalid <path>)``
    instead of a raw FileNotFoundError / JSONDecodeError / KeyError deep in the script.

    `require`: top-level keys that MUST be present (e.g. fitted ``b0/b1/rho``; analysis
    ``run_id/marginals``). A missing required key is treated the same as a corrupt file.
    """
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise SystemExit(f"missing/invalid {path}: file not found") from e
    except (json.JSONDecodeError, UnicodeDecodeError, OSError) as e:
        raise SystemExit(f"missing/invalid {path}: {e}") from e
    for key in require:
        if not (isinstance(data, dict) and key in data):
            raise SystemExit(f"missing/invalid {path}: required key {key!r} absent")
    return data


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

"""Shared team-name aliasing, host set, and survivor counts (single source of truth).

These three constants were previously duplicated across run_fit.py, run_recalibrated.py,
run_tierlist.py (and figure scripts). Duplication risks silent drift — a fix to one alias
that misses another script produces a team that is dropped from one stage of the pipeline
but not another. Hoisting them here guarantees every stage resolves names identically.

- WC_TO_FIFA_ALIAS: maps a 2026-WC display name -> the FIFA/match-stream corpus name used
  by data/raw/international_results.csv (martj42/international_results). A team is matched to
  its Elo/RD history by checking its WC name first, then this alias.
- HOSTS: the three 2026 World Cup host nations. The reduced model applies a fixed host bonus
  (model card); host teams are flagged everywhere as the calibration-suspect rows.
- SURVIVORS: per-market survivor count K under the FIFA-2026 48-team bracket. ONE key scheme
  (``reach_r16`` / ``reach_qf``), keyed to match the FanDuel board market names. Stages that
  need a short key map it locally (e.g. ``reach_r16`` -> ``r16``).
"""

from __future__ import annotations

# WC-team display name -> match-stream (martj42) corpus name.
WC_TO_FIFA_ALIAS: dict[str, str] = {
    "South Korea": "Korea Republic",
    "United States": "USA",
    "Iran": "IR Iran",
    "Ivory Coast": "Côte d'Ivoire",
    "Cape Verde": "Cabo Verde",
    "Czechia": "Czech Republic",
    "Curacao": "Curaçao",
}

# 2026 World Cup host nations (fixed host bonus in the reduced model — calibration-suspect).
HOSTS: frozenset[str] = frozenset({"Canada", "Mexico", "United States"})

# Per-market survivor count K (FIFA-2026 bracket). Single key scheme, matching board markets.
SURVIVORS: dict[str, int] = {"reach_r16": 16, "reach_qf": 8}

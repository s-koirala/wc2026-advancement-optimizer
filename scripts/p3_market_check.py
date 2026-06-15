"""P3 (partial): compare model P(reach R16) against the market.

No historical results corpus was ingested, so a full reliability-diagram /
log-loss calibration is not possible here (documented in the model card). The
available substitute is a cross-check against the 18 de-vigged FanDuel
"to reach Round of 16" quotes (snapshot 2026-06-13), which define the SAME event
as the model's reach_R16 (survive group AND win the R32 match).

Caveat: these are one-sided American quotes; the bookmaker margin (vig) cannot be
removed without the paired NO price, so the market-implied probabilities are
biased HIGH. The robust comparison is therefore the rank correlation (Spearman),
with MAE reported only as a magnitude indicator under that bias.
"""

from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np
from scipy import stats

PROJECT = Path(__file__).resolve().parents[1]


def american_to_prob(odds: float) -> float:
    """American odds -> implied probability (margin NOT removed)."""
    return (-odds) / (-odds + 100.0) if odds < 0 else 100.0 / (odds + 100.0)


def latest_marginals() -> dict:
    files = sorted(glob.glob(str(PROJECT / "outputs" / "marginals_*.json")))
    if not files:
        raise SystemExit("no marginals_*.json in outputs/ — run scripts/run_simulation.py first")
    return json.loads(Path(files[-1]).read_text(encoding="utf-8"))


def main() -> int:
    odds_raw = json.loads(
        (PROJECT / "data" / "external" / "advancement_odds_2026.json").read_text(encoding="utf-8")
    )
    market = {t: american_to_prob(o) for t, o in odds_raw["teams"].items()}

    marg = latest_marginals()
    model = {row["team"]: row["p_reach_r16"] for row in marg["marginals"]}

    teams = [t for t in market if t in model]
    m_model = np.array([model[t] for t in teams])
    m_mkt = np.array([market[t] for t in teams])

    rho, p = stats.spearmanr(m_model, m_mkt)
    mae = float(np.mean(np.abs(m_model - m_mkt)))
    bias = float(np.mean(m_model - m_mkt))  # expected negative (market vig-inflated)

    rows = sorted(
        ({"team": t, "model_p_r16": float(model[t]), "market_implied_p_r16": float(market[t]),
          "diff": float(model[t] - market[t])} for t in teams),
        key=lambda r: -r["market_implied_p_r16"],
    )
    report = {
        "run_id": marg["run_id"],
        "provisional": True,
        "market": odds_raw["market"],
        "book": odds_raw["book"],
        "captured_as_of": odds_raw["captured_as_of"],
        "n_teams_compared": len(teams),
        "spearman_rho": float(rho),
        "spearman_p_value": float(p),
        "mae_vs_vigged_market": mae,
        "mean_model_minus_market": bias,
        "note": "Market probs include vig (biased high); rank correlation is the "
                "robust metric. Not a substitute for historical-corpus calibration.",
        "rows": rows,
    }
    out = PROJECT / "reports" / f"p3_market_check_{marg['run_id']}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"P3 market check ({len(teams)} teams):")
    print(f"  Spearman rho = {rho:.3f} (p={p:.4f})  MAE={mae:.3f}  mean(model-market)={bias:+.3f}")
    print(f"  -> {out.relative_to(PROJECT)}")
    for r in rows[:6]:
        print(f"   {r['team']:<16} model={r['model_p_r16']:.3f} "
              f"market~{r['market_implied_p_r16']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

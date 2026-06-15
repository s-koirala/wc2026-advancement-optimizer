"""Render the wagering EV figure: model P vs de-vigged market q, host-flagged.

Points above the diagonal are where the model rates a team higher than the sharp
book (the candidate 'edge' bets). The host cluster (red) sits above the line —
visualizing the +100-Elo host bias that makes those the WORST, not the best, bets.
PROVISIONAL / analysis-only.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
HOSTS = {"Canada", "Mexico", "United States"}
MARKERS = {"reach_r16": "o", "reach_qf": "^"}
PROV = "PROVISIONAL / analysis-only — no bet placed"


def main() -> int:
    rep = json.loads((PROJECT / "reports" / "wagering_ev_2026-06-15.json").read_text())
    fig, ax = plt.subplots(figsize=(8.5, 7))
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1, label="fair (model = market)")
    for row in rep["rows"]:
        host = row["team"] in HOSTS
        ax.scatter(row["devig_market_q"], row["model_p"],
                   marker=MARKERS.get(row["market"], "s"),
                   color="#E45756" if host else "#4C78A8",
                   s=70, edgecolor="black", linewidth=0.4, zorder=3)
        # annotate the notable points (positive EV)
        if row["positive_ev"]:
            ax.annotate(row["team"], (row["devig_market_q"], row["model_p"]),
                        fontsize=6.5, xytext=(3, 3), textcoords="offset points")
    # legend proxies
    ax.scatter([], [], color="#E45756", marker="o", s=70, edgecolor="black",
               label="host (model host-bias suspect)")
    ax.scatter([], [], color="#4C78A8", marker="o", s=70, edgecolor="black",
               label="non-host")
    ax.scatter([], [], color="grey", marker="o", s=70, label="reach R16 (circle)")
    ax.scatter([], [], color="grey", marker="^", s=70, label="reach QF (triangle)")
    ax.set_xlabel("de-vigged market probability  q  (FanDuel, survivor-normalized)")
    ax.set_ylabel("model probability  p")
    ax.set_title("Model vs de-vigged market — points above the line are 'edge' bets\n"
                 "host cluster above the line = +100-Elo bias (the WORST picks)\n" + PROV)
    ax.legend(loc="lower right", fontsize=7)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    fig.tight_layout()
    out = PROJECT / "reports" / "figures" / "wagering_ev_2026-06-15.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130)
    plt.close(fig)
    print(f"wrote {out.relative_to(PROJECT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

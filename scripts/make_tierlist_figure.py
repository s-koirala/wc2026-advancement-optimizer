"""Render the QF tier-list caterpillar: P(reach QF) with parameter-honest CIs,
colored by data-driven tier, host teams flagged, de-vigged market q overlaid to
show where the model is provisional (model-vs-market gap). PROVISIONAL / analysis-only.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
TIER_COLORS = ["#2E7D32", "#4C78A8", "#9E7BB5", "#B0B0B0", "#D0D0D0"]
N_SHOWN = 20


def main() -> int:
    d = json.loads((PROJECT / "reports" / "tier_list_2026-06-15.json").read_text())
    teams = sorted(d["teams"], key=lambda r: r["qf_mean"])[-N_SHOWN:]   # ascending for barh
    fig, ax = plt.subplots(figsize=(9, 8))
    for i, r in enumerate(teams):
        c = TIER_COLORS[min(r["qf_tier"] - 1, len(TIER_COLORS) - 1)]
        ax.plot([r["qf_lo"], r["qf_hi"]], [i, i], color=c, lw=3, solid_capstyle="round", zorder=2)
        ax.scatter(r["qf_mean"], i, color=c, s=55, zorder=3, edgecolor="black", linewidth=0.4)
        if r["qf_market_q"] is not None:
            ax.scatter(r["qf_market_q"], i, marker="|", color="#E45756", s=160, zorder=4)
        label = r["team"] + (" *" if r["host"] else "")
        ax.text(-0.012, i, label, ha="right", va="center", fontsize=8,
                fontweight="bold" if r["host"] else "normal")
    ax.set_yticks([])
    ax.set_xlabel("P(reach QF)  —  bar = 95% parameter-honest CI (RD ensemble)")
    ax.set_xlim(-0.16, max(r["qf_hi"] for r in teams) + 0.05)
    ax.axvline(0, color="black", lw=0.5)
    # tier legend
    for t in range(1, d["n_qf_tiers"] + 1):
        ax.plot([], [], color=TIER_COLORS[min(t - 1, len(TIER_COLORS) - 1)], lw=3,
                label=f"Tier {t}")
    ax.scatter([], [], marker="|", color="#E45756", s=160, label="de-vigged market q")
    ax.text(0.99, 0.02, "* host (model host-bias suspect)", transform=ax.transAxes,
            ha="right", fontsize=7, color="#555")
    ax.set_title("Reach-QF tier list — data-driven tiers (CI gaps), parameter-honest CIs\n"
                 "red ticks = de-vigged market: gaps to the dot show where the model is "
                 "provisional\nPROVISIONAL / analysis-only")
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    out = PROJECT / "reports" / "figures" / "tier_list_qf_2026-06-15.png"
    fig.savefig(out, dpi=130)
    plt.close(fig)
    print(f"wrote {out.relative_to(PROJECT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

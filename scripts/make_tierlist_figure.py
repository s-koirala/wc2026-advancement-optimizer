"""Render the QF tier-list caterpillar: P(reach QF) with CI-LOWER-BOUND intervals,
colored by transitive CI-overlap tier, host teams flagged, MODEL-MARKET HYBRID market q
overlaid to show where the model is provisional. The CIs are a TIGHTNESS LOWER BOUND
(per-team RD proxy under-perturbs ~10x), so the tiers are NOT robust — stated on the
figure. PROVISIONAL / analysis-only.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

from wc2026 import io_util

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
TIER_COLORS = ["#2E7D32", "#4C78A8", "#9E7BB5", "#B0B0B0", "#D0D0D0"]
N_SHOWN = 20


def main() -> int:
    d = io_util.load_json(PROJECT / "reports" / "tier_list_2026-06-15.json",
                          require=("teams", "n_qf_tiers"))
    if not d["teams"]:
        raise SystemExit("empty tier list: no teams to plot (run run_tierlist.py first)")
    teams = sorted(d["teams"], key=lambda r: r["qf_mean"])[-N_SHOWN:]   # ascending for barh
    fig, ax = plt.subplots(figsize=(9, 8))
    for i, r in enumerate(teams):
        c = TIER_COLORS[min(r["qf_tier"] - 1, len(TIER_COLORS) - 1)]
        ax.plot([r["qf_lo"], r["qf_hi"]], [i, i], color=c, lw=3, solid_capstyle="round", zorder=2)
        ax.scatter(r["qf_mean"], i, color=c, s=55, zorder=3, edgecolor="black", linewidth=0.4)
        if r["qf_market_q_hybrid"] is not None:
            ax.scatter(r["qf_market_q_hybrid"], i, marker="|", color="#E45756", s=160, zorder=4)
        label = r["team"] + (" *" if r["host"] else "")
        ax.text(-0.012, i, label, ha="right", va="center", fontsize=8,
                fontweight="bold" if r["host"] else "normal")
    ax.set_yticks([])
    ax.set_xlabel("P(reach QF)  —  bar = 95% CI from RD-proxy ensemble (TIGHTNESS LOWER BOUND)")
    ax.set_xlim(-0.16, max(r["qf_hi"] for r in teams) + 0.05)
    ax.axvline(0, color="black", lw=0.5)
    # tier legend
    for t in range(1, d["n_qf_tiers"] + 1):
        ax.plot([], [], color=TIER_COLORS[min(t - 1, len(TIER_COLORS) - 1)], lw=3,
                label=f"Tier {t}")
    ax.scatter([], [], marker="|", color="#E45756", s=160, label="hybrid de-vig market q")
    ax.text(0.01, 0.02, "* host (model host-bias suspect)", transform=ax.transAxes,
            ha="left", fontsize=7, color="#555")
    sens = d.get("tier_sensitivity", {})
    collapse = ""
    if sens.get("qf_n_tiers"):
        collapse = (f" tiers collapse {sens['qf_n_tiers'][0]}->{sens['qf_n_tiers'][-1]} "
                    f"as CI x{sens['lambda_grid'][0]:g}->x{sens['lambda_grid'][-1]:g}.")
    ax.set_title(
        "Reach-QF tier list — transitive CI-overlap tiers\n"
        "CIs are a TIGHTNESS LOWER BOUND (RD proxy ~10x too narrow) -> tiers NOT robust;"
        + collapse + "\n"
        "red ticks = MODEL-MARKET HYBRID de-vig (model-filled tail). "
        "PROVISIONAL / analysis-only", fontsize=10)
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    out = PROJECT / "reports" / "figures" / "tier_list_qf_2026-06-15.png"
    fig.savefig(out, dpi=130, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {out.relative_to(PROJECT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

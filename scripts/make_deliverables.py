"""P8 — render delivery artifacts: figures, CSVs, and an xlsx workbook.

Reads the latest P5-P7 analysis report + marginals + reach tensor and renders:
  - outputs/figures/marginals_<id>.png      (per-team P(R16) and P(QF))
  - outputs/figures/topk_combos_<id>.png    (top-K joint p with 95% CI, forest)
  - outputs/figures/calibration_<id>.png    (model vs market, 18 teams)
  - reports/wc2026_combinations_<id>.xlsx   (Combinations / Marginals / Market / Ensemble)
  - reports/topk_combos_<id>.csv, reports/marginals_<id>.csv

All artifacts inherit the PROVISIONAL status (model card).
"""

from __future__ import annotations

import glob
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]
PROV = "PROVISIONAL — reduced model (see model card)"


def latest(pattern: str) -> Path:
    files = sorted(glob.glob(str(PROJECT / pattern)))
    if not files:
        raise SystemExit(f"no file matching {pattern}")
    return Path(files[-1])


def american_to_prob(o: float) -> float:
    return (-o) / (-o + 100.0) if o < 0 else 100.0 / (o + 100.0)


def main() -> int:
    analysis = json.loads(latest("reports/analysis_*.json").read_text(encoding="utf-8"))
    marg = json.loads(latest("outputs/marginals_*.json").read_text(encoding="utf-8"))
    odds = json.loads(
        (PROJECT / "data" / "external" / "advancement_odds_2026.json").read_text(encoding="utf-8")
    )["teams"]
    rid = analysis["run_id"]
    reports = PROJECT / "reports"
    figs = reports / "figures"          # tracked deliverables (outputs/ is gitignored)
    figs.mkdir(parents=True, exist_ok=True)

    # ---- Figure 1: marginals ----
    rows = marg["marginals"][:18]
    teams = [r["team"] for r in rows][::-1]
    pr16 = [r["p_reach_r16"] for r in rows][::-1]
    pqf = [r["p_reach_qf"] for r in rows][::-1]
    y = np.arange(len(teams))
    fig, ax = plt.subplots(figsize=(8, 7))
    ax.barh(y + 0.2, pr16, height=0.4, label="P(reach R16)", color="#4C78A8")
    ax.barh(y - 0.2, pqf, height=0.4, label="P(reach QF)", color="#F58518")
    ax.set_yticks(y)
    ax.set_yticklabels(teams)
    ax.set_xlabel("probability")
    ax.set_title(f"2026 WC advancement probabilities (top 18)\n{PROV}")
    ax.legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(figs / f"marginals_{rid}.png", dpi=130)
    plt.close(fig)

    # ---- Figure 2: top-K combination forest ----
    tk = analysis["top_k"][:15][::-1]
    labels = [f"R16:{'+'.join(c['r16'])}  QF:{'+'.join(c['qf'])}" for c in tk]
    p = [c["p"] for c in tk]
    lo = [c["ci95"][0] for c in tk]
    hi = [c["ci95"][1] for c in tk]
    yy = np.arange(len(tk))
    fig, ax = plt.subplots(figsize=(9, 7))
    ax.errorbar(p, yy, xerr=[np.array(p) - lo, np.array(hi) - p], fmt="o", color="#4C78A8")
    ax.set_yticks(yy)
    ax.set_yticklabels(labels, fontsize=7)
    ax.set_xlabel("joint probability  P(2 reach R16 & 2 reach QF)")
    ax.set_title(f"Top-15 four-team combinations (95% MC CI)\n{PROV}")
    fig.tight_layout()
    fig.savefig(figs / f"topk_combos_{rid}.png", dpi=130)
    plt.close(fig)

    # ---- Figure 3: model vs market calibration ----
    model_p = {r["team"]: r["p_reach_r16"] for r in marg["marginals"]}
    xs, ys, names = [], [], []
    for t, o in odds.items():
        if t in model_p:
            xs.append(american_to_prob(o))
            ys.append(model_p[t])
            names.append(t)
    fig, ax = plt.subplots(figsize=(6.5, 6.5))
    ax.plot([0, 1], [0, 1], "--", color="grey", lw=1)
    ax.scatter(xs, ys, color="#54A24B")
    for xv, yv, nme in zip(xs, ys, names, strict=True):
        ax.annotate(nme, (xv, yv), fontsize=6, xytext=(3, 3), textcoords="offset points")
    ax.set_xlabel("market-implied P(reach R16) (FanDuel, vig-inflated)")
    ax.set_ylabel("model P(reach R16)")
    ax.set_title(f"Model vs market (18 teams)\n{PROV}")
    fig.tight_layout()
    fig.savefig(figs / f"calibration_{rid}.png", dpi=130)
    plt.close(fig)

    # ---- Tables: CSV + xlsx ----
    combos_df = pd.DataFrame(
        [
            {"rank": c["rank"], "R16_a": c["r16"][0], "R16_b": c["r16"][1],
             "QF_a": c["qf"][0], "QF_b": c["qf"][1], "p": c["p"],
             "ci95_lo": c["ci95"][0], "ci95_hi": c["ci95"][1],
             "p_is_argmax_mc": c["p_is_argmax"]}
            for c in analysis["top_k"]
        ]
    )
    marg_df = pd.DataFrame(marg["marginals"])
    market_df = pd.DataFrame(
        {"team": names, "market_implied_p_r16": xs, "model_p_r16": ys}
    ).sort_values("market_implied_p_r16", ascending=False)
    ens = analysis["parameter_ensemble"]
    ens_df = pd.DataFrame([ens])

    combos_df.to_csv(reports / f"topk_combos_{rid}.csv", index=False)
    marg_df.to_csv(reports / f"marginals_{rid}.csv", index=False)
    xlsx = reports / f"wc2026_combinations_{rid}.xlsx"
    with pd.ExcelWriter(xlsx, engine="openpyxl") as xw:
        combos_df.to_excel(xw, sheet_name="Combinations", index=False)
        marg_df.to_excel(xw, sheet_name="Marginals", index=False)
        market_df.to_excel(xw, sheet_name="MarketCheck", index=False)
        ens_df.to_excel(xw, sheet_name="ParameterEnsemble", index=False)

    print(f"P8 deliverables (provisional) for run {rid}:")
    print(f"  figures -> {figs.relative_to(PROJECT)}/ (marginals, topk_combos, calibration)")
    print(f"  workbook -> {xlsx.relative_to(PROJECT)}")
    print(f"  csv -> reports/topk_combos_{rid}.csv, reports/marginals_{rid}.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

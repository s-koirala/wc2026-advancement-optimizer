"""W1/W4/W6 — MODEL-MARKET HYBRID de-vig of the FanDuel board + model-vs-market EV/edge.

De-vig method for an advancement market with a KNOWN survivor count K (reach-R16: 16,
reach-QF: 8): the true per-team probabilities sum to K. Coverage is partial (favourites
only), so the uncovered longshots are filled with the MODEL's own marginal and the covered
teams' vig-inclusive implied probabilities are scaled so the whole field sums to K, then
each covered q is clamped to its own vig-inclusive implied. Because the uncovered tail is
model-filled, the resulting "model-vs-market" gap is PARTLY model-vs-itself (circularity);
this is a MODEL-MARKET HYBRID estimate, not a clean market reference.

Per team and market we report: model P, hybrid de-vigged market q, credibility edge (P - q),
and EV at the RAW quoted price (P*decimal - 1). A single is flagged 'positive-EV' only on
EV>0 at the raw price (the profitability gate); per the plan, actionability also requires a
credible edge, parameter-honest CI, and multiplicity control — NOT computed here, so nothing
is asserted 'actionable'. Parlays are out of scope (no quoted joint price; SPA validation
gate infeasible — see plan_wagering).
PROVISIONAL / analysis-only — no bet is placed.
"""

from __future__ import annotations

import json
from pathlib import Path

from wc2026 import io_util, repro
from wc2026.names import HOSTS, SURVIVORS
from wc2026.odds import american_to_decimal, devig_advancement

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
MODEL_KEY = {"reach_r16": "p_reach_r16", "reach_qf": "p_reach_qf"}


def main() -> int:
    analysis_path = io_util.latest(PROJECT, "reports/analysis_recal_*.json")
    analysis = io_util.load_json(analysis_path, require=("run_id", "marginals"))
    model_marg = {r["team"]: r for r in analysis["marginals"]}
    board = io_util.load_json(
        PROJECT / "data" / "external" / "fanduel_advancement_odds_2026-06-15.json",
        require=("markets",))
    markets = board["markets"]

    out_rows, summary = [], {}
    for mkt, n_surv in SURVIVORS.items():
        if mkt not in markets:
            continue
        model_p = {t: model_marg[t][MODEL_KEY[mkt]] for t in model_marg}
        q = devig_advancement(markets[mkt], model_p, n_surv)
        rows = []
        for team, o in markets[mkt].items():
            if team not in model_p:
                continue
            p = model_p[team]
            dec = american_to_decimal(o)
            rows.append({
                "market": mkt, "team": team, "american": o, "decimal": round(dec, 3),
                "model_p": round(p, 4), "devig_market_q_hybrid": round(q[team], 4),
                "credibility_edge": round(p - q[team], 4),
                "ev_at_raw_price": round(p * dec - 1.0, 4),
                "positive_ev": bool(p * dec - 1.0 > 0),
            })
        rows.sort(key=lambda r: -r["ev_at_raw_price"])
        out_rows.extend(rows)
        pos = [r for r in rows if r["positive_ev"]]
        summary[mkt] = {"n_covered": len(rows), "n_positive_ev": len(pos),
                        "best_ev_team": rows[0]["team"], "best_ev": rows[0]["ev_at_raw_price"]}

    n_played = len(io_util.load_json(
        PROJECT / "data" / "external" / "wc2026_results_to_date_2026-06-15.json",
        require=("matches",))["matches"])

    # Derive the host cluster from the COMPUTED positive-EV rows (teams in HOSTS), rather
    # than hardcoding names — keeps the verdict honest if the board/model/host set change.
    host_pos = sorted({r["team"] for r in out_rows if r["positive_ev"] and r["team"] in HOSTS})
    host_str = ", ".join(host_pos) if host_pos else "none"
    verdict = (
        "NO ACTIONABLE BET on present evidence. The positive-EV singles concentrate on host "
        f"teams ({host_str}) -- exactly where the model's crude fixed +100-Elo host bonus is "
        "least trustworthy -- so the apparent edge most plausibly reflects MODEL BIAS, not "
        "market mispricing (a sharp book prices hosts well). They are NOT actionable: no "
        "parameter-honest CI + multiplicity control, marginals not yet live-conditioned on "
        f"the {n_played} played matches, de-vig is a model-market HYBRID (survivor-count "
        "approximation, model-filled tail). Parlays are information-only (no quoted joint "
        "price; SPA validation gate infeasible -- plan_wagering)."
    )

    model_sha = repro.file_sha256(PROJECT / "artifacts" / "models" / "fitted_match_model.json")
    fanduel_sha = repro.file_sha256(
        PROJECT / "data" / "external" / "fanduel_advancement_odds_2026-06-15.json")
    dataset_checksums = {
        "artifacts/models/fitted_match_model.json": model_sha,
        "data/external/fanduel_advancement_odds_2026-06-15.json": fanduel_sha,
    }
    log = repro.capture(phase="inference", hypothesis_id="H002", rng_seed=SEED_ROOT,
                        model_hash=model_sha, config_resolved_sha256=None,
                        dataset_checksums=dataset_checksums)

    report = {
        "snapshot": "2026-06-15", "provisional": True, "analysis_only": True,
        "run_id": log.run_id, "model_run_id": analysis["run_id"],
        "model_hash": model_sha, "dataset_checksums": dataset_checksums,
        "board_snapshot": board.get("snapshot"),
        "book": board.get("book"), "n_played_matches": n_played,
        "devig_method": "model-market HYBRID: survivor-count normalization (K=16/8) with "
                        "model-filled longshot tail, each covered q clamped to its vig-"
                        "inclusive implied",
        "host_cluster_positive_ev": host_pos,
        "summary": summary, "rows": out_rows, "verdict": verdict,
        "caveats": [
            "de-vig is a MODEL-MARKET HYBRID: uncovered longshot tail is model-filled and "
            "covered q is clamped to vig-inclusive implied, so the model-vs-market gap is "
            "partly model-vs-itself (circularity)",
            "positive-EV singles concentrate on host teams where the model's fixed +100-Elo "
            "host bonus is least trustworthy -> most likely model bias, not edge",
            "model marginals NOT yet live-conditioned on played results (plan W2)",
            "no per-team NO price for a direct two-way de-vig (Shin/power de-vig deferred)",
            "positive EV != actionable (no CI/multiplicity/real-price-parlay gate here)",
            "vs a sharp book, expect little/no genuine edge; a negative result is valid",
        ],
    }
    rep = PROJECT / "reports" / "wagering_ev_2026-06-15.json"
    rep.write_text(json.dumps(report, indent=2), encoding="utf-8")
    log.write(PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json")

    print(f"Wagering EV/edge (provisional, analysis-only) -> {rep.relative_to(PROJECT)}")
    for mkt, s in summary.items():
        print(f"  {mkt}: {s['n_positive_ev']}/{s['n_covered']} positive-EV singles; "
              f"best EV {s['best_ev']:+.3f} ({s['best_ev_team']})")
    print("  Top 5 by EV:")
    for r in out_rows[:5]:
        print(f"    {r['market']:9s} {r['team']:14s} model={r['model_p']:.3f} "
              f"q={r['devig_market_q_hybrid']:.3f} edge={r['credibility_edge']:+.3f} "
              f"EV={r['ev_at_raw_price']:+.3f}")
    print(f"  VERDICT: {verdict.splitlines()[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

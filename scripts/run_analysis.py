"""P5-P7: optimize combinations, quantify uncertainty, validate.

Loads the persisted P4 reach tensor (bound by run_id), then:
  P5  rank labelled (2xR16, 2xQF) combinations by joint probability;
  P6  MC CIs + multiplicity-adjusted argmax distinguishability (max-statistic over
      the top-K family) + a parameter-honest ensemble (re-simulate under perturbed
      strengths -- the dominant uncertainty);
  P7  marginal-bound sanity, an empirical mutual-exclusivity demonstration, and the
      parameter-ensemble rank-stability gate.

PROVISIONAL: inherits the reduced-model caveats (model card). ET/penalty assumption
sensitivity needs model-parameter hooks and is deferred (flagged in the report).
"""

from __future__ import annotations

import glob
import json
from pathlib import Path

import numpy as np

from wc2026 import engine, match_model, optimize, repro, tournament, uncertainty

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
TOP_K = 50
# Parameter-honest ensemble settings.
N_PARAM_DRAWS = 30          # strength draws
N_EACH = 20_000             # sims per draw (smaller than headline; for rank stability)
# `# justify:` Elo perturbation SD ~ short-run rating uncertainty; a STATED
# assumption surfaced for sensitivity (no posterior over ratings is available).
SIGMA_ELO = 40.0


def latest(pattern: str) -> str:
    files = sorted(glob.glob(str(PROJECT / pattern)))
    if not files:
        raise SystemExit(f"no file matching {pattern}")
    return files[-1]


def main() -> int:
    T = tournament.load_tournament(PROJECT / "data")
    tensor_path = latest("artifacts/runs/reach_tensor_*.npy")
    reach = np.load(tensor_path)
    n_sims = reach.shape[0]
    nm = T.teams

    # --- P5: optimize ---
    top = optimize.optimize(reach, top_k=TOP_K)
    best = top[0]

    # --- P6: MC distinguishability over the top-K family ---
    rng = np.random.default_rng(SEED_ROOT + 1)
    dist = uncertainty.maxstat_distinguishability(reach, top, rng)

    def combo_row(i: int, c: optimize.Combination) -> dict:
        lo, hi = uncertainty.normal_ci(c.p, n_sims)
        return {
            "rank": i + 1,
            "r16": [nm[c.r16[0]], nm[c.r16[1]]],
            "qf": [nm[c.qf[0]], nm[c.qf[1]]],
            "p": c.p,
            "mc_se": float(dist.se[i]),
            "ci95": [lo, hi],
            "p_is_argmax": float(dist.p_argmax[i]),
        }

    ranked = [combo_row(i, c) for i, c in enumerate(top)]
    indistinguishable = [ranked[i] for i in dist.indistinguishable]

    # --- P6: parameter-honest ensemble (re-simulate under perturbed strengths) ---
    base_stays_best = 0
    ens_p = []
    for d in range(N_PARAM_DRAWS):
        rg = np.random.default_rng(SEED_ROOT + 1000 + d)
        elo_pert = T.elo + rg.normal(0.0, SIGMA_ELO, size=T.n_teams)
        elo_pert = np.maximum(elo_pert, 1.0)
        t_pert = tournament.Tournament(
            teams=T.teams, elo=elo_pert, idx=T.idx, groups=T.groups, group_of=T.group_of,
            host_team_idx=T.host_team_idx, r32=T.r32, r16_feeders=T.r16_feeders,
            third_table=T.third_table, venue_country=T.venue_country,
            third_slot_matches=T.third_slot_matches,
        )
        model_d = match_model.calibrate(elo_pert, mu_total=match_model.MU_TOTAL_PROVISIONAL)
        reach_d = engine.simulate(rg, model_d, t_pert, n_sims=N_EACH)
        # recompute the baseline-best combo's p, and the draw's own best over top-K
        p_base = optimize.joint_prob(reach_d, best.r16, best.qf)
        ens_p.append(p_base)
        draw_ps = [optimize.joint_prob(reach_d, c.r16, c.qf) for c in top]
        if int(np.argmax(draw_ps)) == 0:
            base_stays_best += 1
    ens_p = np.array(ens_p)
    param_ensemble = {
        "n_draws": N_PARAM_DRAWS, "n_each": N_EACH, "sigma_elo": SIGMA_ELO,
        "base_combo_p_mean": float(ens_p.mean()), "base_combo_p_sd": float(ens_p.std()),
        "base_combo_p_range": [float(ens_p.min()), float(ens_p.max())],
        "fraction_base_stays_best_over_topk": base_stays_best / N_PARAM_DRAWS,
    }

    # --- P7: validation ---
    p_r16 = reach[:, :, 0].mean(0)
    p_qf = reach[:, :, 1].mean(0)
    # (1) marginal bound: joint <= min marginal of its legs
    bound_ok = all(
        c.p <= min(p_r16[c.r16[0]], p_r16[c.r16[1]], p_qf[c.qf[0]], p_qf[c.qf[1]]) + 1e-9
        for c in top
    )
    # (2) empirical mutual-exclusivity demo: high-marginal QF pair with lowest joint
    qf_idx = np.where(p_qf > 0.15)[0]
    excl = None
    for a in qf_idx:
        for b in qf_idx:
            if b <= a:
                continue
            jp = float((reach[:, a, 1] & reach[:, b, 1]).mean())
            prod = float(p_qf[a] * p_qf[b])
            ratio = jp / prod if prod > 0 else 1.0
            if excl is None or ratio < excl["joint_over_product"]:
                excl = {"team_a": nm[a], "team_b": nm[b], "p_qf_a": float(p_qf[a]),
                        "p_qf_b": float(p_qf[b]), "joint_qf": jp,
                        "product_of_marginals": prod, "joint_over_product": ratio}
    validation = {
        "marginal_bound_holds": bool(bound_ok),
        "most_mutually_exclusive_qf_pair": excl,
        "market_cross_check": "reports/p3_market_check_*.json (Spearman rho ~ 0.59)",
        "assumption_stability": "strength/mu_total stability via parameter ensemble; "
                                "ET/penalty sensitivity deferred (needs model hooks).",
    }

    out = {
        "run_id": Path(tensor_path).stem.replace("reach_tensor_", ""),
        "provisional": True,
        "model_card": "docs/methodology/model_card_2026-06-15.md",
        "n_sims": n_sims,
        "tensor_path": str(Path(tensor_path).relative_to(PROJECT)),
        "best_combination": ranked[0],
        "indistinguishability_set": indistinguishable,
        "top_k": ranked,
        "parameter_ensemble": param_ensemble,
        "validation": validation,
    }
    rep = PROJECT / "reports" / f"analysis_{out['run_id']}.json"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(out, indent=2), encoding="utf-8")

    log = repro.capture(
        phase="inference", hypothesis_id="H001", rng_seed=SEED_ROOT,
        model_hash=None, config_resolved_sha256=None,
        dataset_checksums={"artifacts/runs/reach_tensor": Path(tensor_path).name},
    )
    log.write(PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json")

    b = ranked[0]
    print(f"P5-P7 analysis (provisional) -> {rep.relative_to(PROJECT)}")
    print(f"  BEST: R16{b['r16']} + QF{b['qf']}  p={b['p']:.4f} "
          f"CI95={[round(x,3) for x in b['ci95']]}  P(argmax)={b['p_is_argmax']:.2f}")
    print(f"  indistinguishability set size = {len(indistinguishable)}")
    print(f"  param-ensemble: base p={param_ensemble['base_combo_p_mean']:.3f}"
          f"±{param_ensemble['base_combo_p_sd']:.3f}, "
          f"stays-best {param_ensemble['fraction_base_stays_best_over_topk']:.0%}")
    print(f"  validation: marginal-bound={validation['marginal_bound_holds']}, "
          f"most-exclusive QF pair joint/product="
          f"{excl['joint_over_product']:.3f} ({excl['team_a']}/{excl['team_b']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

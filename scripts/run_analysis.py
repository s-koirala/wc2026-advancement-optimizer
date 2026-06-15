"""P5-P7: optimize combinations, quantify uncertainty, validate.

Loads the persisted P4 reach tensor (bound by run_id), then:
  P5  rank labelled (2xR16, 2xQF) combinations by joint probability;
  P6  MC CIs + multiplicity-adjusted argmax distinguishability (max-statistic over
      the top-K family) + an Elo-perturbation sensitivity sweep (re-simulate under
      perturbed strengths -- the dominant uncertainty);
  P7  marginal-bound sanity, a descriptive mutual-exclusivity demonstration, and the
      rank-stability gate over the perturbation ensemble.

PROVISIONAL: inherits the reduced-model caveats (model card). ET/penalty assumption
sensitivity needs model-parameter hooks and is deferred (flagged in the report).
"""

from __future__ import annotations

import dataclasses
import json
import math
from pathlib import Path

import numpy as np
from scipy import stats

from wc2026 import engine, match_model, optimize, repro, tournament, uncertainty
from wc2026.io_util import latest

PROJECT = Path(__file__).resolve().parents[1]
SEED_ROOT = 20260615
TOP_K = 50

# --- Elo-perturbation sensitivity sweep settings ---
N_PARAM_DRAWS = 50          # strength draws per sigma
N_EACH = 12_000             # sims per draw (bounds runtime; for rank stability)
# `# justify:` Elo perturbation SD grid bracketing short-run rating uncertainty; a
# STATED-assumption sensitivity sweep (no posterior over ratings is available). 40
# is the headline; 20/60 bracket it.
SIGMA_GRID = [20.0, 40.0, 60.0]
SIGMA_HEADLINE = 40.0


def wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score 95% CI for a binomial proportion k/n (z=1.96 -> 95%).

    Preferred over the Wald interval for proportions near 0/1 and small n
    (Brown, Cai & DasGupta 2001, Statist. Sci. 16:101). Returns (0,0) for n==0.
    """
    if n == 0:
        return (0.0, 0.0)
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = (z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - half), min(1.0, center + half))


def _read_p4_summary(run_id: str) -> dict:
    """Load the P4 marginals summary matching `run_id` for provenance reuse."""
    path = PROJECT / "outputs" / f"marginals_{run_id}.json"
    if not path.is_file():
        raise SystemExit(f"no P4 summary outputs/marginals_{run_id}.json for tensor run")
    return json.loads(path.read_text(encoding="utf-8"))


def _optimize_step(reach: np.ndarray) -> list[optimize.Combination]:
    """P5: rank the top-K labelled combinations; fail fast if too few teams."""
    top = optimize.optimize(reach, top_k=TOP_K)
    if not top:
        raise SystemExit("optimize returned no combinations (<4 eligible teams)")
    return top


def _distinguishability_step(
    reach: np.ndarray, top: list[optimize.Combination], team_names: list[str]
) -> tuple[list[dict], list[dict], uncertainty.Distinguishability]:
    """P6: MC distinguishability + per-combo rows and the indistinguishability set."""
    n_sims = reach.shape[0]
    rng = np.random.default_rng(SEED_ROOT + 1)
    dist = uncertainty.maxstat_distinguishability(reach, top, rng)

    def combo_row(i: int, c: optimize.Combination) -> dict:
        lo, hi = uncertainty.normal_ci(c.p, n_sims)
        return {
            "rank": i + 1,
            "r16": [team_names[c.r16[0]], team_names[c.r16[1]]],
            "qf": [team_names[c.qf[0]], team_names[c.qf[1]]],
            "p": c.p,
            "mc_se": float(dist.se[i]),
            "ci95": [lo, hi],
            "p_is_argmax": float(dist.p_argmax[i]),
        }

    ranked = [combo_row(i, c) for i, c in enumerate(top)]
    indistinguishable = [ranked[i] for i in dist.indistinguishable]
    return ranked, indistinguishable, dist


def _ensemble_for_sigma(
    tourney: tournament.Tournament,
    best: optimize.Combination,
    sigma: float,
) -> dict:
    """Run the perturbation ensemble at one sigma.

    Per draw: perturb Elo ~ N(0, sigma), re-calibrate, re-simulate, and (a) record
    the baseline-best combo's joint p, (b) recompute the draw's TRUE global argmax via
    optimize.optimize(..., top_k=1) and test whether its 4-team set equals the
    baseline best's 4-team set. Reports the stays-best fraction over the FULL space
    with a Wilson 95% CI, and base p mean with its SE.
    """
    base_set = frozenset(best.teams())
    base_stays_best = 0
    ens_p: list[float] = []
    for d in range(N_PARAM_DRAWS):
        rg = np.random.default_rng(SEED_ROOT + 1000 + int(sigma) * 100_000 + d)
        elo_pert = tourney.elo + rg.normal(0.0, sigma, size=tourney.n_teams)
        elo_pert = np.maximum(elo_pert, 1.0)
        t_pert = dataclasses.replace(tourney, elo=elo_pert)
        model_d = match_model.calibrate(elo_pert, mu_total=match_model.MU_TOTAL_PROVISIONAL)
        reach_d = engine.simulate(rg, model_d, t_pert, n_sims=N_EACH)
        ens_p.append(optimize.joint_prob(reach_d, best.r16, best.qf))
        draw_top = optimize.optimize(reach_d, top_k=1)
        if draw_top and frozenset(draw_top[0].teams()) == base_set:
            base_stays_best += 1
    ens = np.array(ens_p)
    n = N_PARAM_DRAWS
    lo, hi = wilson_ci(base_stays_best, n)
    return {
        "sigma_elo": sigma,
        "n_draws": n,
        "n_each": N_EACH,
        "fraction_argmax_set_stays_best": base_stays_best / n,
        "stays_best_wilson_ci95": [lo, hi],
        "base_combo_p_mean": float(ens.mean()),
        "base_combo_p_sd": float(ens.std()),
        "base_combo_p_se": float(ens.std() / math.sqrt(n)),
        "base_combo_p_range": [float(ens.min()), float(ens.max())],
    }


def _sensitivity_step(
    tourney: tournament.Tournament, best: optimize.Combination
) -> dict:
    """P6: sweep SIGMA_GRID, report fragility(sigma); keep sigma=40 as headline."""
    by_sigma = {f"sigma_{int(s)}": _ensemble_for_sigma(tourney, best, s) for s in SIGMA_GRID}
    return {
        "description": "Elo-perturbation sensitivity sweep, NOT a strength posterior.",
        "sigma_grid": SIGMA_GRID,
        "headline_sigma": SIGMA_HEADLINE,
        "headline": by_sigma[f"sigma_{int(SIGMA_HEADLINE)}"],
        "by_sigma": by_sigma,
    }


def _distinguishability_notes(
    indistinguishable: list[dict], dist: uncertainty.Distinguishability
) -> dict:
    """Conservative Bonferroni/Šidák informational note for the top-K family."""
    family_size = len(dist.p_hat)
    leader = int(np.argmax(dist.p_hat))
    leader_ci_width = 2.0 * 1.96 * float(dist.se[leader])
    # Family-wise adjusted z: Šidák alpha' = 1-(1-alpha)^(1/m); Bonferroni alpha/m.
    alpha = 0.05
    sidak_alpha = 1.0 - (1.0 - alpha) ** (1.0 / family_size)
    bonferroni_alpha = alpha / family_size
    return {
        "n_members_ci_overlap": len(indistinguishable),
        "leader_ci95_width": leader_ci_width,
        "family_size": family_size,
        "sidak_adjusted_two_sided_z": float(stats.norm.ppf(1.0 - sidak_alpha / 2.0)),
        "bonferroni_adjusted_two_sided_z": float(
            stats.norm.ppf(1.0 - bonferroni_alpha / 2.0)
        ),
        "note": "CI-overlap membership uses unadjusted z=1.96; the adjusted z values "
                "are a reported conservative bound (informational, not the gate).",
    }


def _validate_step(
    reach: np.ndarray, top: list[optimize.Combination], team_names: list[str]
) -> dict:
    """P7: marginal-bound sanity + descriptive mutual-exclusivity demonstration."""
    p_r16 = reach[:, :, 0].mean(0)
    p_qf = reach[:, :, 1].mean(0)
    # (1) marginal bound: joint <= min marginal of its legs
    bound_ok = all(
        c.p <= min(p_r16[c.r16[0]], p_r16[c.r16[1]], p_qf[c.qf[0]], p_qf[c.qf[1]]) + 1e-9
        for c in top
    )
    # (2) descriptive mutual-exclusivity demo: high-marginal QF pair with lowest
    # joint/product ratio. Skip structurally-impossible (prod==0) pairs.
    qf_idx = np.where(p_qf > 0.15)[0]
    excl = None
    for a in qf_idx:
        for b in qf_idx:
            if b <= a:
                continue
            prod = float(p_qf[a] * p_qf[b])
            if prod == 0.0:
                continue
            jp = float((reach[:, a, 1] & reach[:, b, 1]).mean())
            ratio = jp / prod
            if excl is None or ratio < excl["joint_over_product"]:
                excl = {"team_a": team_names[a], "team_b": team_names[b],
                        "p_qf_a": float(p_qf[a]), "p_qf_b": float(p_qf[b]),
                        "joint_qf": jp, "product_of_marginals": prod,
                        "joint_over_product": ratio}
    return {
        "marginal_bound_holds": bool(bound_ok),
        "most_mutually_exclusive_qf_pair": excl,
        "mutual_exclusivity_metric": "descriptive joint/product ratio, not a test",
        "market_cross_check": "reports/p3_market_check_*.json (Spearman rho ~ 0.59)",
        "assumption_stability": "strength/mu_total stability via Elo-perturbation "
                                "sweep; ET/penalty sensitivity deferred (needs model "
                                "hooks).",
    }


def main() -> int:
    tourney = tournament.load_tournament(PROJECT / "data")
    tensor_path = latest(PROJECT, "artifacts/runs/reach_tensor_*.npy")
    reach = np.load(tensor_path)
    n_sims = reach.shape[0]
    team_names = tourney.teams
    run_id = tensor_path.stem.replace("reach_tensor_", "")

    # Bind to the tensor by CONTENT SHA and reuse P4 model/config provenance.
    tensor_sha = repro.file_sha256(Path(tensor_path))
    p4 = _read_p4_summary(run_id)
    model_hash = p4.get("model_hash")
    config_resolved_sha256 = p4.get("config_resolved_sha256")

    # --- P5: optimize ---
    top = _optimize_step(reach)
    best = top[0]

    # --- P6: distinguishability + sensitivity sweep ---
    ranked, indistinguishable, dist = _distinguishability_step(reach, top, team_names)
    sensitivity = _sensitivity_step(tourney, best)
    dist_notes = _distinguishability_notes(indistinguishable, dist)

    # --- P7: validation ---
    validation = _validate_step(reach, top, team_names)

    # Embed per-team marginals INTO the analysis JSON so deliverables are
    # regenerable from reports/ alone (outputs/ is gitignored).
    p_r16 = reach[:, :, 0].mean(0)
    p_qf = reach[:, :, 1].mean(0)
    order = np.argsort(-p_r16)
    marginals = [
        {"team": team_names[i], "elo": float(tourney.elo[i]),
         "p_reach_r16": float(p_r16[i]), "p_reach_qf": float(p_qf[i])}
        for i in order
    ]

    out = {
        "run_id": run_id,
        "provisional": True,
        "model_card": "docs/methodology/model_card_2026-06-15.md",
        "n_sims": n_sims,
        "tensor_path": str(tensor_path.relative_to(PROJECT)),
        "tensor_sha256": tensor_sha,
        "model_hash": model_hash,
        "config_resolved_sha256": config_resolved_sha256,
        "best_combination": ranked[0],
        "indistinguishability_set": indistinguishable,
        "indistinguishability_notes": dist_notes,
        "top_k": ranked,
        "elo_perturbation_sensitivity": sensitivity,
        "marginals": marginals,
        "validation": validation,
    }
    rep = PROJECT / "reports" / f"analysis_{run_id}.json"
    rep.parent.mkdir(parents=True, exist_ok=True)
    rep.write_text(json.dumps(out, indent=2), encoding="utf-8")

    log = repro.capture(
        phase="inference", hypothesis_id="H001", rng_seed=SEED_ROOT,
        model_hash=model_hash, config_resolved_sha256=config_resolved_sha256,
        dataset_checksums={"artifacts/runs/reach_tensor": tensor_sha},
    )
    log.write(PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json")

    b = ranked[0]
    hl = sensitivity["headline"]
    excl = validation["most_mutually_exclusive_qf_pair"]
    print(f"P5-P7 analysis (provisional) -> {rep.relative_to(PROJECT)}")
    print(f"  BEST: R16{b['r16']} + QF{b['qf']}  p={b['p']:.4f} "
          f"CI95={[round(x, 3) for x in b['ci95']]}  P(argmax)={b['p_is_argmax']:.2f}")
    print(f"  indistinguishability set size = {len(indistinguishable)}")
    print(f"  sensitivity (sigma={SIGMA_HEADLINE:.0f}): base p="
          f"{hl['base_combo_p_mean']:.3f}±{hl['base_combo_p_se']:.3f}, "
          f"stays-best {hl['fraction_argmax_set_stays_best']:.0%} "
          f"CI{[round(x, 2) for x in hl['stays_best_wilson_ci95']]}")
    print(f"  validation: marginal-bound={validation['marginal_bound_holds']}, "
          f"most-exclusive QF pair joint/product="
          f"{excl['joint_over_product']:.3f} ({excl['team_a']}/{excl['team_b']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

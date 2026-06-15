"""P4 for-record run: simulate the bracket, persist the reach tensor + ReproLog.

Provenance wiring (design plan P4/P6 reproducibility contract):
  - config_resolved_sha256 = SHA-256 of the frozen design.md;
  - dataset_checksums       = per-file SHA-256 from data/_manifest.json;
  - model_hash              = SHA-256 of the calibrated model params + inputs;
  - reach-tensor SHA        = recorded and printed; the tensor is persisted to
                              artifacts/runs/ so P5/P6 bind to an exact tensor.
  - rng_seed                = seed_root from design.md (single source of record).

Usage: python scripts/run_simulation.py [--n-sims N] [--mu-total X]
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
from pathlib import Path

import numpy as np

from wc2026 import engine, match_model, repro, tournament

# Single source of record for the provisional mean match total (no duplication).
MU_TOTAL_PROVISIONAL = match_model.MU_TOTAL_PROVISIONAL

PROJECT = Path(__file__).resolve().parents[1]
DESIGN = PROJECT / "research" / "01_hypothesis_register" / "design_H001_2026-06-15.md"
SEED_ROOT = 20260615  # design.md §11 seed_root (single source of record)

# Frozen SHA-256 of the pre-registered design doc (design_H001_2026-06-15.md).
# The run aborts if the on-disk design no longer hashes to this value. Re-freezing
# the design (a new immutable HID) REQUIRES updating this constant to the new sha.
FROZEN_DESIGN_SHA = "6eed8d7d4d3c469f12ee5f4c79b2f5f654fa4945e7af7d5d07d9eb333f2bd335"

# This is a reduced PROVISIONAL model; ET/penalty sensitivity is not yet run.
# Unverified assumptions surfaced in the marginals JSON; see model card.
MODEL_CARD = "docs/methodology/model_card_2026-06-15.md"
ASSUMPTIONS_UNVERIFIED = [
    "reduced single-scale Poisson vs pre-registered bivariate-DC",
    "extra-time 30/90 rescale (no sensitivity yet)",
    "penalty fair-coin (no sensitivity yet)",
    "group head-to-head tie-break approximated by lots",
]


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-sims", type=int, default=100_000)
    ap.add_argument("--mu-total", type=float, default=MU_TOTAL_PROVISIONAL)
    args = ap.parse_args()
    if args.n_sims < 1:
        raise ValueError("n_sims must be >= 1")

    print("=" * 64)
    print("PROVISIONAL RUN — reduced model; ET/penalty sensitivity NOT yet run.")
    print(f"See model card: {MODEL_CARD}")
    print("=" * 64)

    # --- provenance inputs ---
    design_sha = _sha256_bytes(DESIGN.read_bytes())
    # Design-SHA gate: the frozen pre-registered design must be byte-identical.
    if design_sha != FROZEN_DESIGN_SHA:
        raise SystemExit(
            "design.md SHA mismatch — frozen design changed.\n"
            f"  expected (FROZEN_DESIGN_SHA): {FROZEN_DESIGN_SHA}\n"
            f"  on-disk                     : {design_sha}"
        )
    manifest = json.loads((PROJECT / "data" / "_manifest.json").read_text(encoding="utf-8"))
    files = manifest.get("files", manifest)
    dataset_checksums = {
        path: (meta["sha256"] if isinstance(meta, dict) else meta)
        for path, meta in files.items()
    }

    # --- model (P2) ---
    T = tournament.load_tournament(PROJECT / "data")
    model = match_model.calibrate(T.elo, mu_total=args.mu_total)
    model_hash = _sha256_bytes(
        json.dumps(
            {
                "b0": model.b0, "b1": model.b1, "rho": model.rho,
                "mu_total": args.mu_total, "seed_root": SEED_ROOT,
                "elo_sha": _sha256_bytes(T.elo.tobytes()),
                "design_sha": design_sha,
            },
            sort_keys=True,
        ).encode()
    )

    # --- ReproLog FIRST: mint the single run id (tensor sha patched in below) ---
    log = repro.capture(
        phase="inference",
        hypothesis_id="H001",
        rng_seed=SEED_ROOT,
        dataset_checksums=dataset_checksums,
        model_hash=model_hash,
        config_resolved_sha256=design_sha,
    )
    run_id = log.run_id  # single run id for tensor + marginals + log filenames

    # --- simulate (P4) ---
    rng = np.random.default_rng(SEED_ROOT)
    reach = engine.simulate(rng, model, T, n_sims=args.n_sims)

    # --- persist tensor + record SHA ---
    runs_dir = PROJECT / "artifacts" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    tensor_path = runs_dir / f"reach_tensor_{run_id}.npy"
    np.save(tensor_path, reach)
    tensor_sha = _sha256_bytes(tensor_path.read_bytes())

    # --- marginals summary (outputs/) ---
    p_r16 = reach[:, :, 0].mean(0)
    p_qf = reach[:, :, 1].mean(0)
    summary = {
        "run_id": run_id,
        "provisional": True,
        "assumptions_unverified": ASSUMPTIONS_UNVERIFIED,
        "model_card": MODEL_CARD,
        "n_sims": args.n_sims,
        "tensor_path": str(tensor_path.relative_to(PROJECT)),
        "tensor_sha256": tensor_sha,
        "model_hash": model_hash,
        "config_resolved_sha256": design_sha,
        "marginals": [
            {"team": T.teams[i], "elo": float(T.elo[i]),
             "p_reach_r16": float(p_r16[i]), "p_reach_qf": float(p_qf[i])}
            for i in np.argsort(-p_qf)
        ],
    }
    out_dir = PROJECT / "outputs"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"marginals_{run_id}.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    # --- ReproLog: patch the tensor SHA into the (already-minted) log and write ---
    log = dataclasses.replace(
        log,
        dataset_checksums={**dataset_checksums, "artifacts/runs/reach_tensor": tensor_sha},
    )
    log_path = PROJECT / "logs" / "reproducibility" / f"repro_log_{log.run_id}.json"
    log.write(log_path)

    print(f"OK: reach tensor {reach.shape} -> {tensor_path.relative_to(PROJECT)}")
    print(f"   tensor_sha256={tensor_sha[:16]}…  model_hash={model_hash[:16]}…")
    print(f"   config_resolved_sha256(design)={design_sha[:16]}…")
    print(f"   ReproLog -> {log_path.relative_to(PROJECT)}")
    n_r16 = reach[:, :, 0].sum(1).mean()
    n_qf = reach[:, :, 1].sum(1).mean()
    print(f"   #R16/sim={n_r16:.3f}  #QF/sim={n_qf:.3f} (expect 16 / 8)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

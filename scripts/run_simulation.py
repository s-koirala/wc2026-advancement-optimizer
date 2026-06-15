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
import hashlib
import json
from pathlib import Path

import numpy as np

from wc2026 import engine, match_model, repro, tournament

PROJECT = Path(__file__).resolve().parents[1]
DESIGN = PROJECT / "research" / "01_hypothesis_register" / "design_H001_2026-06-15.md"
SEED_ROOT = 20260615  # design.md §11 seed_root (single source of record)

# Provisional mean match total; `# justify:` replaced by the P3 historical-corpus
# ML estimate. Documented as provisional pending P3 (no silent magic number).
MU_TOTAL_PROVISIONAL = 2.75


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-sims", type=int, default=100_000)
    ap.add_argument("--mu-total", type=float, default=MU_TOTAL_PROVISIONAL)
    args = ap.parse_args()

    # --- provenance inputs ---
    design_sha = _sha256_bytes(DESIGN.read_bytes())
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

    # --- simulate (P4) ---
    rng = np.random.default_rng(SEED_ROOT)
    reach = engine.simulate(rng, model, T, n_sims=args.n_sims)

    # --- persist tensor + record SHA ---
    runs_dir = PROJECT / "artifacts" / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    run_id = repro._make_run_id()
    tensor_path = runs_dir / f"reach_tensor_{run_id}.npy"
    np.save(tensor_path, reach)
    tensor_sha = _sha256_bytes(tensor_path.read_bytes())

    # --- marginals summary (outputs/) ---
    p_r16 = reach[:, :, 0].mean(0)
    p_qf = reach[:, :, 1].mean(0)
    summary = {
        "run_id": run_id,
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

    # --- ReproLog (carries the full upstream triple) ---
    log = repro.capture(
        phase="inference",
        hypothesis_id="H001",
        rng_seed=SEED_ROOT,
        dataset_checksums={**dataset_checksums, "artifacts/runs/reach_tensor": tensor_sha},
        model_hash=model_hash,
        config_resolved_sha256=design_sha,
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

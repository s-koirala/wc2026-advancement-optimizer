"""R1 — fetch the international match-stream, pinned by commit SHA (deterministic).

Source: martj42/international_results results.csv (CC0-1.0). Pinned to an immutable
blob URL (commit SHA, NOT /master/) so an independent party fetches identical bytes.
Writes data/raw/international_results.csv + a provenance sidecar with the SHA-256.
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
# `# justify:` pinned commit resolved 2026-06-15 (GitHub API, latest touching results.csv).
COMMIT_SHA = "3880ec3a87c32ac63e3df23f01c2f22d1e754c69"
BLOB_URL = (
    f"https://raw.githubusercontent.com/martj42/international_results/{COMMIT_SHA}/results.csv"
)
EXPECTED_HEADER = "date,home_team,away_team,home_score,away_score,tournament,city,country,neutral"


def main() -> int:
    raw_dir = PROJECT / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(BLOB_URL, headers={"User-Agent": "wc2026-research/0.1"})
    data = urllib.request.urlopen(req, timeout=120).read()  # noqa: S310 (pinned trusted blob)

    text = data.decode("utf-8")
    header = text.splitlines()[0].strip()
    if header != EXPECTED_HEADER:
        raise SystemExit(f"header mismatch:\n got: {header}\n exp: {EXPECTED_HEADER}")
    n_rows = text.count("\n") - 1
    sha = hashlib.sha256(data).hexdigest()

    out = raw_dir / "international_results.csv"
    out.write_bytes(data)
    sidecar = raw_dir / "international_results.provenance.json"
    sidecar.write_text(
        json.dumps(
            {
                "source": "martj42/international_results",
                "license": "CC0-1.0",
                "commit_sha": COMMIT_SHA,
                "source_uri": BLOB_URL,
                "snapshot_date": "2026-06-15",
                "sha256": sha,
                "n_rows": n_rows,
                "header": EXPECTED_HEADER,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"OK: {n_rows} matches -> {out.relative_to(PROJECT)}")
    print(f"   sha256={sha[:16]}...  commit={COMMIT_SHA[:12]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

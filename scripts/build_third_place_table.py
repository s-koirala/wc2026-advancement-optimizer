"""Build the full 495-row Annex C third-place assignment table.

Source of record: the Wikipedia template `2026 FIFA World Cup third-place table`
(transcluded into the knockout-stage article), fetched via the MediaWiki API as
wikitext. This mirrors FIFA 2026 Competition Regulations Annex C. The FIFA PDF is
not machine-fetchable; the template is the authoritative reproducible surrogate.

CRITICAL column-order note: the template's 8 assignment columns are ordered by the
RECEIVING GROUP WINNER (1A, 1B, 1D, 1E, 1G, 1I, 1K, 1L) -- NOT by match number.
Each winner maps to its R32 match via `WINNER_TO_MATCH` (from
data/external/r32_bracket_2026.json). Mapping positionally to match numbers is a
known Annex C bug and is explicitly avoided here.

Validation gates (the script aborts if any fail):
  - exactly 495 rows;
  - each row advances exactly 8 of 12 groups;
  - each row assigns exactly those 8 groups' third-placed teams, one per slot
    (group conservation);
  - every assignment respects the per-slot eligibility printed on the bracket;
  - row No.1 reproduces the independently-known assignment.
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

API = (
    "https://en.wikipedia.org/w/api.php?action=parse"
    "&page=Template:2026_FIFA_World_Cup_third-place_table"
    "&prop=wikitext&format=json&formatversion=2"
)

# Receiving group winner -> R32 match number (from r32_bracket_2026.json).
WINNER_TO_MATCH = {"A": 79, "B": 85, "D": 81, "E": 74, "G": 82, "I": 77, "K": 87, "L": 80}
# Template assignment-column order (group letter of the receiving winner).
COLUMN_WINNER_ORDER = ["A", "B", "D", "E", "G", "I", "K", "L"]

# Per-slot eligible groups (bracket placeholders, cross-verified ESPN+Wikipedia),
# keyed by R32 match number.
SLOT_ELIGIBLE = {
    74: set("ABCDF"), 77: set("CDFGH"), 79: set("CEFHI"), 80: set("EHIJK"),
    81: set("BEFIJ"), 82: set("AEHIJ"), 85: set("EFGIJ"), 87: set("DEIJL"),
}

# Independently-known check row (row No.1): groups E,F,G,H,I,J,K,L advance.
# Assignment by match number, derived from the template's winner-ordered values
# [3E,3J,3I,3F,3H,3G,3L,3K] for winners [1A,1B,1D,1E,1G,1I,1K,1L].
KNOWN_ROW1_BY_MATCH = {79: "E", 85: "J", 81: "I", 74: "F", 82: "H", 77: "G", 87: "L", 80: "K"}

ALL_GROUPS = list("ABCDEFGHIJKL")
PROJECT = Path(__file__).resolve().parents[1]


def fetch_wikitext() -> str:
    """Fetch Annex C wikitext via the MediaWiki API.

    Bounded retry (3 attempts, exponential backoff) over transient network
    failures. The parsed response must carry parse.wikitext or the run aborts.
    If the network is unreachable AND a cached copy exists, fall back to it.
    """
    req = urllib.request.Request(API, headers={"User-Agent": "wc2026-research/0.1 (academic)"})
    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:  # noqa: S310 (trusted host)
                payload = json.load(r)
            wikitext = payload.get("parse", {}).get("wikitext")
            if not wikitext:
                raise SystemExit(f"FAIL: response missing parse.wikitext from {API}")
            return wikitext
        except (urllib.error.HTTPError, urllib.error.URLError) as exc:
            last_exc = exc
            if attempt < 2:
                time.sleep(2.0**attempt)  # 1s, 2s exponential backoff

    cached = PROJECT / "data" / "raw" / "third_place_template_2026.wikitext"
    if cached.is_file():
        print(f"NOTICE: network fetch failed ({last_exc}); using cached {cached}")
        return cached.read_text(encoding="utf-8")
    raise SystemExit(f"FAIL: could not fetch {API} after 3 attempts: {last_exc}")


def parse_rows(wikitext: str) -> list[dict]:
    """Parse each '! scope="row" | <No.>' block into advancing groups + assignment."""
    # Split on the row-header marker; first chunk is the table preamble.
    chunks = re.split(r'!\s*scope="row"\s*\|', wikitext)
    rows: list[dict] = []
    for chunk in chunks[1:]:
        # Row number is the leading integer.
        m = re.match(r"\s*(\d+)", chunk)
        if not m:
            continue
        no = int(m.group(1))
        # Stop the block at the next table row separator group if present; the
        # advancing-group bold letters and the 3X assignments both live in this block.
        block = chunk.split("|-")[0]
        advancing = re.findall(r"'''([A-L])'''", block)
        assigns = re.findall(r"\b3([A-L])\b", block)
        if len(advancing) != 8 or len(assigns) != 8:
            raise ValueError(f"row {no}: parsed {len(advancing)} groups / {len(assigns)} assigns")
        by_match = {
            WINNER_TO_MATCH[w]: g
            for w, g in zip(COLUMN_WINNER_ORDER, assigns, strict=True)
        }
        rows.append({"no": no, "groups": sorted(advancing), "by_match": by_match})
    return rows


def validate(rows: list[dict]) -> None:
    if len(rows) != 495:
        raise SystemExit(f"FAIL: expected 495 rows, parsed {len(rows)}")
    for row in rows:
        groups = set(row["groups"])
        if len(groups) != 8:
            raise SystemExit(f"FAIL row {row['no']}: {len(groups)} advancing groups")
        assigned = set(row["by_match"].values())
        if assigned != groups:
            raise SystemExit(
                f"FAIL row {row['no']}: group conservation — advance {sorted(groups)} "
                f"!= assigned {sorted(assigned)}"
            )
        for match, grp in row["by_match"].items():
            if grp not in SLOT_ELIGIBLE[match]:
                raise SystemExit(
                    f"FAIL row {row['no']}: 3{grp} not eligible for match {match} "
                    f"(eligible {sorted(SLOT_ELIGIBLE[match])})"
                )
    row1 = next(r for r in rows if r["no"] == 1)
    if row1["by_match"] != KNOWN_ROW1_BY_MATCH:
        raise SystemExit(f"FAIL: row 1 {row1['by_match']} != known {KNOWN_ROW1_BY_MATCH}")
    # Every combination must be distinct (495 == C(12,8)).
    keys = {tuple(r["groups"]) for r in rows}
    if len(keys) != 495:
        raise SystemExit(f"FAIL: {len(keys)} distinct group-combinations, expected 495")


def main() -> int:
    raw_dir = PROJECT / "data" / "raw"
    proc_dir = PROJECT / "data" / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    proc_dir.mkdir(parents=True, exist_ok=True)

    wikitext = fetch_wikitext()
    (raw_dir / "third_place_template_2026.wikitext").write_text(wikitext, encoding="utf-8")

    rows = parse_rows(wikitext)
    validate(rows)

    out = {
        "snapshot_date": "2026-06-15",
        "source": "Wikipedia Template:2026 FIFA World Cup third-place table "
                  "(MediaWiki API wikitext) — mirrors FIFA 2026 Regulations Annex C",
        "column_winner_order": COLUMN_WINNER_ORDER,
        "winner_to_match": WINNER_TO_MATCH,
        "n_rows": len(rows),
        "rows": rows,
    }
    out_path = proc_dir / "third_place_table_2026.json"
    out_path.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"OK: {len(rows)} rows validated -> {out_path.relative_to(PROJECT)}")
    print(f"   row1 groups={rows[0]['groups']} by_match={rows[0]['by_match']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

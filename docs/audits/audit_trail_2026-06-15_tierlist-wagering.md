# Audit Trail — Tier List + Wagering Execution

**Date:** 2026-06-15 · **Loop:** audit-remediate-loop. Closes the gap flagged when these
three deliverables (wagering EV execution, least-bad analysis, tier list) were shipped
**tested but not loop-audited**.
**Artifacts:** `src/wc2026/odds.py`, `scripts/run_wagering.py`, `scripts/run_tierlist.py`,
`scripts/make_tierlist_figure.py`, `scripts/make_wagering_figure.py`, `tests/test_odds.py`.
**Auditors (Round 1, parallel):** `quant-auditor`, `code-reviewer`, `reproducibility-verifier`.

## The loop corrected a headline overclaim

The most important outcome: the audit overturned a *reported result*. The earlier
"reach-QF splits into 3 clean tiers, Tier 1 = {Spain, Argentina, France}" was an
**artifact** of (a) a non-transitive adjacent-gap tiering rule and (b) CIs that
under-perturb by ~10×. Under correct **transitive** CI-overlap clustering the QF
probabilities form **one connected continuum** (Tier-1 cluster = 35 teams at λ=1; collapses
to a single tier at λ≥1.5). The README and chat claim were corrected accordingly.

## Round 1 — findings + disposition

| ID | Sev | Auditor | Issue | Disposition |
|----|-----|---------|-------|-------------|
| QC1 | **critical** | quant | RD-proxy CIs ~10× too tight (σ≈15 vs cross-team SD≈152) → tiers rest on optimistic intervals | **FIXED**: prominent CI-WIDTH-LOWER-BOUND caveat (docstring, JSON `ci_caveat`, figure); `tier_sensitivity` (λ-grid) shows the collapse |
| QC2 | **critical** | quant | Non-transitive tiering; conclusions collapse under any CI widening | **FIXED**: transitive connected-components clustering; QF=2/R16=1 at λ=1, →1 under widening; **headline claim corrected** |
| QM1 | major | quant | De-vig can inflate covered q **above** its vig-implied | **FIXED**: clamp `q ≤ vig-implied`; unit test |
| QM2 | major | quant | "market q" partly model-derived (37% of K) → p−q partly circular | **FIXED**: relabeled **MODEL-MARKET HYBRID** + circularity caveat everywhere |
| QM3 | major | quant | `N_DRAWS=40` unjustified; endpoint MC error large | **FIXED**: `# justify:` + endpoint-error note (absolute width already disclaimed) |
| QM4 | minor | quant | Silent floor when uncovered ≥ K | **FIXED**: raises `ValueError` + test |
| CC1 | **critical** | code | `_tier` untested + unguarded `rows[0]` | **FIXED**: empty guard + `tests/test_tierlist.py` (6 cases) |
| CC2 | major | code | ALIAS duplicated ×3; HOSTS/SURVIVORS scattered | **FIXED**: hoisted to `src/wc2026/names.py` (single source) |
| CC3 | major | code | Unguarded JSON/artifact loads | **FIXED**: `io_util.load_json(path, require=…)` everywhere |
| CC4 | major | code | Verdict hardcodes team names | **FIXED**: host cluster derived from computed rows (now "Canada, Mexico") |
| CC5 | major | code | Figures crash on empty input | **FIXED**: empty-input guards |
| RC1 | **critical** | repro | No ReproLog from either script | **FIXED**: 13-field ReproLog from both (seed, model_hash, input SHAs) |
| RC2 | **critical** | repro | Fitted model bound by SHA nowhere | **FIXED**: `model_sha` recorded in report + ReproLog |
| RC3 | major | repro | reproduce_pipeline omits both legs | **FIXED**: H002-branch table added |
| RC4 | major | repro | Tracked JSON reports CRLF-unstable | **FIXED**: `.gitattributes reports/**/*.{json,csv} -text` |

**Verification:** ruff clean; **50 tests pass** (was 42); all four scripts re-run clean;
determinism confirmed (seeded).

## Deferred (documented gaps, not implemented)

- **True Glicko-2 RD** (the proper fix for the CI-width problem; the proxy stays an
  explicit lower bound).
- **Shin/power de-vig + nested-round isotonic monotonicity** (the pre-registered method;
  current de-vig is the survivor-count hybrid, latent-monotone on this board).
- **design_H002 SHA gate** on the H002 scripts (H001 has one).
- Elo/RD recompute **perf dedup** across scripts.

## Note on task #27

Task #27 "Execute wagering plan (audit-remediate)" was marked completed but its execution
audit was skipped at the time (disclosed then). This trail closes that gap for the wagering
execution and the tier list together; #27's label is now honest.

**Exit:** no open critical/major on these deliverables; the loop materially corrected a
reported conclusion (tiers) and hardened reproducibility. Residual = the documented
deferred gates + the irreducible tournament-boundary drift.

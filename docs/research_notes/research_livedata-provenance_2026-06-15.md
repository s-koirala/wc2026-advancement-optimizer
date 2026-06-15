# Live-Data Provenance — WC2026 Advancement Optimizer (odds + results)

Snapshot: 2026-06-15 (≈18:00 UTC)
Collector: data-collection agent
Scope: two external inputs written this pass —
[fanduel_advancement_odds_2026-06-15.json](../../data/external/fanduel_advancement_odds_2026-06-15.json)
and [wc2026_results_to_date_2026-06-15.json](../../data/external/wc2026_results_to_date_2026-06-15.json).
Policy: real-data-only; every gap flagged; no fabricated odds or scores.

Tier key (evidence hierarchy): 1 = official/primary (FIFA); 2 = Wikipedia/ESPN reference; 3 = professional standards; 4 = vetted media / bookmaker board reproduced by media / forum.

## Tournament state confirmation (done BEFORE recording any result)

- Tournament started **2026-06-11** (opening match Mexico 2–0 South Africa, Estadio Azteca). Group stage 2026-06-11 → 2026-06-27; final 2026-07-19 (MetLife / "New York New Jersey Stadium").
- As of this snapshot the most recent COMPLETED matchday is **2026-06-14**. The four **2026-06-15** fixtures (Spain–Cape Verde, Belgium–Egypt, Saudi Arabia–Uruguay, Iran–New Zealand) had **no final score** in any reached source and were therefore EXCLUDED, not guessed.
- Confirmed via three independent reputable sources (ESPN, CBS Sports, Fox News) + Olympics.com corroboration.

## Source register

| Datum | Market / field | Book | Reproduced by (URL) | Tier | As-of |
|---|---|---|---|---|---|
| odds | reach_r16 (18) | FanDuel | https://www.foxsports.com/stories/soccer/2026-world-cup-round-of-16-odds-who-will-make-round-16 | 4 | 2026-06-13 |
| odds | reach_qf (25) | FanDuel | https://www.foxsports.com/stories/soccer/2026-world-cup-quarterfinal-odds-which-squads-will-make-final-8 | 4 | 2026-06-13 |
| odds | reach_sf (25) | FanDuel | https://www.foxsports.com/stories/soccer/2026-world-cup-odds-which-nations-favored-reach-semifinals | 4 | 2026-06-13 |
| odds | reach_final (19) | FanDuel | https://www.foxsports.com/stories/soccer/2026-world-cup-odds-spain-france-lead-race-reach-final | 4 | 2026-06-13 |
| odds | win — FanDuel (18) | FanDuel | https://www.foxsports.com/stories/soccer/world-cup-2026-champion-odds | 4 | 2026-06-14 |
| odds | win_group (48) | FanDuel | https://www.foxsports.com/stories/soccer/2026-world-cup-group-winner-odds | 4 | 2026-06-14 |
| odds | win_draftkings_full (48) | DraftKings | https://www.espn.com/espn/betting/story/_/id/48386952/espn-soccer-futbol-world-cup-betting-odds-championship-groups | 4 | 2026-06-15 |
| odds | win_betmgm_full (48) | BetMGM | https://sports.yahoo.com/soccer/betting/article/2026-world-cup-betting-odds-for-all-48-teams-to-win-the-title-145427136.html | 4 | 2026-06-15 15:08 UTC |
| odds | (older group board, superseded) | FanDuel | https://www.si.com/betting/every-teams-championship-group-odds-for-the-2026-world-cup-spain-and-france-top-odds-list-01kt4yygesqb | 4 | 2026-06-02 |
| results | 12 completed matches (primary) | — | https://www.espn.com/soccer/story/_/id/48939282/2026-fifa-world-cup-fixtures-results-match-schedule-group-stage-knockout-rounds-bracket | 2 | 2026-06-15 |
| results | cross-check (match #s) | — | https://www.cbssports.com/soccer/news/world-cup-2026-schedule-times-dates/ | 2 | 2026-06-15 |
| results | cross-check (scores) | — | https://www.foxnews.com/sports/fifa-world-cup-2026-schedule-results | 4 | 2026-06-13 |
| results | cross-check (Jun-14 set) | — | https://www.olympics.com/en/news/fifa-world-cup-2026-every-match-result-sunday-14-june-live-scores | 4 | 2026-06-14 |
| group map (canonical) | stage labels | — | [groups_2026.json](../../data/external/groups_2026.json) (Wikipedia draw, ESPN-confirmed) | 2 | 2026-06 |

## Cross-check outcomes

**Results (HIGH confidence).** ESPN, CBS Sports, and Fox News agree on all 12 completed matches and every score; Olympics.com corroborates the Jun-14 set. CBS supplies a sequential match index 1–12. Group labels were reconciled to [groups_2026.json](../../data/external/groups_2026.json) (the verified draw map) because several media pages mislabel groups in prose while agreeing on scores — e.g. CBS tags USA–Paraguay "Group B" (it is Group D); Fox tags Mexico–South Africa "Group F" (it is Group A). Each pairing's group was verified against the draw before assignment. No score disagreement anywhere.

**Odds (MEDIUM confidence).** The FanDuel ladder (reach_r16/qf/sf/final/win/win_group) is single-sourced per market to Fox Sports, but validated three ways:
1. **Cross-market monotonicity** — for every team appearing in ≥2 markets, implied probability is non-decreasing as the bar lowers (win ≤ reach_final ≤ reach_sf ≤ reach_qf ≤ reach_r16). Programmatic check: **0 violations** at a 2-percentage-point tolerance across all teams.
2. **Cross-book WIN agreement** — FanDuel (18), DraftKings (48, ESPN), and BetMGM (48, Yahoo) rank the field consistently (Spain/France co-favorites +450; England/Portugal next; Argentina/Brazil; Germany; Netherlands; …). Independent books, same ordering.
3. **Overround sanity** — full-field WIN boards sum to 1.192 (DraftKings) and 1.274 (BetMGM) implied probability over 48 runners — plausible outright-market margins (DK tighter, as expected), confirming real boards rather than synthetic uniform fills.

Live-news consistency: Japan's win-odds shortening to +4500 after the 88'-equaliser vs Netherlands, and Ecuador lengthening to 100-1 after losing to Ivory Coast, both match the recorded results — the boards are genuinely post-matchday-1.

## Unit conversions applied (arithmetic, not fabrication)

DraftKings (ESPN) and parts of the BetMGM (Yahoo) boards were published in fractional form (`X-1`). Converted to American by `X-1 → +X00` (e.g. 10-1 → +1000, 1500-1 → +150000, 2500-1 → +250000). Exact, lossless.

## GAPS (explicit)

1. **reach_r16 capped at 18 teams (UNCHANGED from prior pass; now re-confirmed).** Every retrievable media reproduction of the FanDuel "to reach R16" board lists only the favored 18. The other 30 teams are LEFT ABSENT — not invented. oddschecker, which carries the full board, returned **HTTP 403** on direct WebFetch (twice, two distinct URLs). This is the single largest residual gap.
2. **reach_qf / reach_sf truncated to ~25 teams; reach_final to 19.** FanDuel media pages publish only down to those depths; the longest longshots are absent. Not fabricated.
3. **win (FanDuel) only 18 teams in media.** Full-field WIN coverage exists but only from OTHER books — supplied as `win_draftkings_full` (48, DraftKings) and `win_betmgm_full` (48, BetMGM), both clearly labelled. If the optimizer requires a single-book full-field WIN board, use DraftKings or BetMGM, not FanDuel.
4. **No per-team "advance/qualify from group" (reach Round of 32) market.** Reached sources give `win_group` (finish 1st) and the FanDuel `reach_r16` (survive group AND win the R32 match), but NOT a clean "top-2 / best-third → reach R32" per-team market. `win_group` MUST NOT be used as an advancement probability — flagged in-file under `market_definitions_caution`.
5. **No direct sportsbook API/UI pull.** No authenticated book access; all odds are tier-4 media reproductions. Timestamps are media-asserted as-of dates (Jun 13–15), not live ticks. A direct FanDuel/Pinnacle/odds-aggregator API pull would close gaps 1–4 and upgrade tier.
6. **Results: match numbers are a display-order index, not verified FIFA fixture IDs;** exact kickoff timestamps not captured (calendar date only).
7. **403/blocked sources this pass:** oddschecker (https://www.oddschecker.com/us/insight/soccer/20260611-... and the /us/soccer/world-cup board) — HTTP 403 Forbidden, same as the earlier pass.

## File confidence summary

- [wc2026_results_to_date_2026-06-15.json](../../data/external/wc2026_results_to_date_2026-06-15.json): **HIGH** — 12 matches, triple-sourced, zero score disagreement, groups reconciled to verified draw.
- [fanduel_advancement_odds_2026-06-15.json](../../data/external/fanduel_advancement_odds_2026-06-15.json): **MEDIUM** — rich multi-market FanDuel ladder (qf/sf/final/win_group) + two full-field WIN boards (DK, BetMGM); internally monotone-consistent and cross-book-consistent; residual gaps are full-field reach_r16 and a true reach-R32 market, both behind book UIs / 403.

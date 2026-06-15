# Data Provenance — WC2026 Advancement Optimizer

Snapshot date: 2026-06-15
Collector: data-collection agent
Scope: external inputs in [data/external/](../../data/external/)

## Source register

| File | Primary source | URL | Tier | As-of |
|---|---|---|---|---|
| [groups_2026.json](../../data/external/groups_2026.json) | Wikipedia 2026 WC draw | https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_draw | 2 | draw 2025-12-05 |
| (cross-check) | Wikipedia 2026 WC main | https://en.wikipedia.org/wiki/2026_FIFA_World_Cup | 2 | 2026-06 |
| [r32_bracket_2026.json](../../data/external/r32_bracket_2026.json) | ESPN bracket (record) + Wikipedia knockout | https://www.espn.com/soccer/bracket ; https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage | 2 | 2026-06 |
| (cross-check m73) | TickPick ticket listing | https://www.tickpick.com (SoFi, Jun 28, "Match 73 2A vs 2B") | 4 | 2026-06 |
| (cross-check winners-vs-3rd) | snapbracket guide | https://snapbracket.com/guides/world-cup-2026-best-third-place-rules | 4 | 2026-06 |
| [third_place_assignment_2026.json](../../data/external/third_place_assignment_2026.json) | FIFA Annex C (regulations) / Wikipedia knockout table | (FIFA PDF not fetchable) ; https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage | 1 / 2 | 2026-06 |
| [team_ratings_2026.json](../../data/external/team_ratings_2026.json) Elo | World Football Elo via international-football.net mirror | https://www.international-football.net/elo-ratings-table?year=2026&month=06&day=11 | 2 | 2026-06-11 |
| team_ratings FIFA | FIFA/Coca-Cola Men's World Ranking | https://en.wikipedia.org/wiki/FIFA_Men's_World_Ranking ; cross-check https://www.whereig.com/football/fifa-world-rankings.html ; ranks https://sports.yahoo.com/articles/fifa-world-rankings-2026-updated-150253426.html | 2 | edition 2026-06-11 |
| [venues_2026.json](../../data/external/venues_2026.json) | NBC Sports schedule (R32) + Wikipedia knockout (R16+) | https://www.nbcsports.com/soccer/news/2026-world-cup-schedule-kick-off-times-stadiums-dates-groups-how-to-watch-live-bracket | 2 | 2026-06 |
| [advancement_odds_2026.json](../../data/external/advancement_odds_2026.json) | FanDuel via Fox Sports | https://www.foxsports.com/stories/soccer/2026-world-cup-round-of-16-odds-who-will-make-round-16 | 4 | 2026-06-13 |

Tier key (per evidence hierarchy): 1 = official/primary (FIFA), 2 = Wikipedia/ESPN reference, 3 = professional standards, 4 = vetted media/forum/bookmaker.

## Cross-check outcomes

- Groups A–L: two independent Wikipedia fetches agree on all 48 teams and group membership. Playoff winners resolved: Czechia, Bosnia and Herzegovina, Turkey, Sweden (UEFA paths); Iraq (beat Bolivia), DR Congo (beat Jamaica) — inter-confederation, 31 Mar 2026.
- R32 bracket (matches 73–88): ESPN and Wikipedia agree EXACTLY on all 16 slot pairings and on every third-place eligible-group set. TickPick independently confirms m73 = 2A v 2B. snapbracket independently confirms the eight winners facing third-placed teams = {A,B,D,E,G,I,K,L}. No disagreements.
- R16/QF/SF/Final feeder map: single-sourced to Wikipedia knockout page, internally consistent with the R32 bracket halves; ESPN bracket consistent at the structural level.
- Ratings: Elo (international-football.net mirror of eloratings.net) and FIFA points (Wikipedia, corroborated by whereig full list — identical point values to 2 dp). FIFA ranks corroborated by Yahoo. 48/48 teams covered.

## Rating → expected-goals calibration (recommended relationship)

The optimizer needs to turn a rating gap into a match-outcome model. Recommended two-stage approach; cite, do not invent constants.

### Stage 1 — Elo expected result (win-probability scale)

World Football Elo defines the expected result for a team as:

    We = 1 / (10^(-dr/400) + 1)

where `dr` = (team Elo − opponent Elo) + home/neutral adjustment. The eloratings.net methodology adds **+100 to the home side's Elo** for home advantage (0 for a neutral venue). Source: World Football Elo Ratings methodology, eloratings.net/about and [Wikipedia: World Football Elo Ratings](https://en.wikipedia.org/wiki/World_Football_Elo_Ratings). `We` is a result expectation on [0,1] that blends win and draw, NOT a clean P(win); it must be split into W/D/L before use (see Stage 2). For WC2026, all matches are at neutral venues EXCEPT where a host (USA/MEX/CAN) plays — use the per-match `country` in venues_2026.json to decide the +100 home term.

### Stage 2 — map rating gap to expected goals for a (bivariate-)Poisson model

Do not hard-code a slope. Two literature-grounded options, in preference order:

1. **Poisson regression of goals on a rating covariate (recommended; fit on data, do not assume constants).**
   The canonical football scoring model is independent/bivariate Poisson with team attack/defence and home effects: Maher 1982, "Modelling association football scores," *Statistica Neerlandica* 36(3):109–118, [doi:10.1111/j.1467-9574.1982.tb00782.x](https://doi.org/10.1111/j.1467-9574.1982.tb00782.x); Dixon & Coles 1997, "Modelling Association Football Scores and Inefficiencies in the Football Betting Market," *JRSS-C* 46(2):265–280, [doi:10.1111/1467-9876.00065](https://doi.org/10.1111/1467-9876.00065) (adds low-score dependence correction + time weighting); bivariate-Poisson formulation: Karlis & Ntzoufras 2003, "Analysis of sports data by using bivariate Poisson models," *JRSS-D* 52(3):381–393, [doi:10.1111/1467-9884.00366](https://doi.org/10.1111/1467-9884.00366). Recommended: regress log(expected goals) on the rating difference (Elo dr and/or FIFA-points difference) plus a host/home indicator, estimate the slope by ML on historical international results, and validate with out-of-sample log-loss / RPS. This keeps the rating→goals slope **empirically estimated**, satisfying the no-magic-number rule.

2. **Closed-form Elo-difference → goal-supremacy mapping (use only with a cited/fitted constant).**
   A widely used practical form sets expected goal supremacy proportional to Elo difference: `E[home goals − away goals] = k · dr/100`, with `k` fit from data, then splits the supremacy and an estimated match total into two Poisson means (Hirotsu & Wright / standard supremacy-and-total decomposition). The constant `k` is NOT universal and MUST be fit (grid/ML on historical results) and reported with a bootstrap CI; flag if used without fitting. Background on Elo-to-football and supremacy modelling: Hvattum & Arntzen 2010, "Using ELO ratings for match result prediction in association football," *Int. J. Forecasting* 26(3):460–470, [doi:10.1016/j.ijforecast.2009.10.002](https://doi.org/10.1016/j.ijforecast.2009.10.002) (shows Elo-difference is a strong single predictor of match outcome and benchmarks it against bookmaker odds).

### Recommendation

Use Elo `dr` (with the +100 host term from venues_2026.json) as the primary rating covariate; fit a bivariate-Poisson (Karlis–Ntzoufras) with a Dixon–Coles low-score correction and time-decay weighting on recent international fixtures; estimate the dr→log-mean-goals slope by ML rather than assuming it. Calibrate/validate against: (a) the 18 FanDuel "to reach R16" quotes in advancement_odds_2026.json (favored half only), and (b) out-of-sample RPS on a held-out window. FIFA points may enter as a secondary covariate or tie-break (it is also the published 5th-level third-place ranking tiebreaker), but Elo is the better-validated outcome predictor (Hvattum & Arntzen 2010).

## Gaps / could-not-verify (for orchestrator triage)

1. **Annex C third-place table — 494 of 495 rows MISSING (highest priority).** Only combination #1 (groups E F G H I J K L → m74:3E, m77:3J, m79:3I, m80:3F, m81:3H, m82:3G, m85:3L, m87:3K) is verbatim-verified. The full table lives in the FIFA regulations PDF (not WebFetch-retrievable) and in a large collapsed Wikipedia wikitable (truncated/summarized by the fetch tool). No accessible source gives a closed-form enumeration algorithm. The per-slot eligible-group sets and the same-pathway exclusion rule ARE captured, so the table is reconstructible by constrained bipartite matching at runtime — but that computation must be validated against the one known row plus a second independent row before trust. Do not hand-enter rows. See third_place_assignment_2026.json → GAP.

2. **Group-stage per-match venues — NOT collected.** Knockout venues (matches 73–104) are complete and cross-checked. The 72 group matches' venue assignments were not pulled; needed only if host-advantage is modeled in the group stage. Source: official FIFA fixture list or Wikipedia group-stage section. See venues_2026.json → GAP.

3. **Advancement odds — 30 of 48 teams MISSING; no QF market.** Only the favored 18 teams' "to reach R16" FanDuel quotes (2026-06-13) were retrievable; oddschecker direct fetch 403'd. Remaining teams left blank (not fabricated). See advancement_odds_2026.json → GAP.

4. **Elo source is a mirror.** eloratings.net is JS-rendered and not WebFetch-retrievable; values were taken from international-football.net, which reproduces the same World Football Elo dataset (static table, 2026-06-11). Spot-checks vs. search snippets (Spain 2157, Argentina 2115, France 2063) are consistent. If exact eloratings.net integers are required, re-pull from eloratings.net directly via a JS-capable fetch.

5. **Group slot ordering.** groups_2026.json lists teams in the Wikipedia draw-table order. If the optimizer needs strict pot-1..pot-4 ordering within each group, verify against the official FIFA draw recap.

6. **Single-source items.** R16/QF/SF/Final feeder pairings and group-stage venue city list are effectively single-sourced to Wikipedia (structurally consistent with ESPN). Low risk but not double-sourced row-by-row.

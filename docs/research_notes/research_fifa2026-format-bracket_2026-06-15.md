# Research Notes — FIFA World Cup 2026 Competition Format & Knockout Bracket Map

Source-tier hierarchy per user CLAUDE.md.

**Compiled:** 2026-06-15
**Purpose:** Authoritative, citation-traced specification of the 2026 FIFA World Cup competition structure and the *deterministic* knockout-bracket wiring, for use as the structural input to a Monte Carlo bracket simulator. Bracket-wiring errors silently corrupt all downstream advancement probabilities, so every slot is enumerated and cross-checked.

**Source-tier legend** (per [CLAUDE.md](../../CLAUDE.md) evidence hierarchy):
- **[T1]** Peer-reviewed literature — not applicable to this factual/structural topic.
- **[T2]** Official documentation (FIFA primary: fifa.com, FIFA Competition Regulations, official match schedule). **NB: no fact in this document was actually fetched from a [T2] source — see the fetch-access caveat. Where a value's authoritative source of record is a FIFA primary URL that could not be fetched, it is tagged [T-sec; FIFA-primary verification PENDING], NOT [T2].**
- **[T3]** Professional standards — not applicable.
- **[T4]** Vetted technical forums.
- **[T-sec]** Reputable secondary press / encyclopedic compilation (ESPN, FOX, Wikipedia). Used because the FIFA primary could not be machine-fetched; each such fact is flagged and the underlying FIFA primary is named so it can be verified manually.
- **[T-sec; FIFA-primary verification PENDING]** As [T-sec], but explicitly marking that the named FIFA primary is the *intended* source of record and has **not yet** been confirmed. This is a verification gap, not a satisfied [T2].

> **Fetch-access caveat.** During compilation, direct `WebFetch` of FIFA-hosted pages (`fifa.com`, `tickets.fifa.com`) returned HTTP 403 / empty bodies to the automated fetcher. **The FIFA primary was never machine-fetched in any session.** The FIFA primary URLs are cited below as the *authoritative* source of record, but every value reproduced here was captured from secondary mirrors (ESPN, Wikipedia, which themselves cite FIFA's Annex C / official schedule) and cross-checked for mutual consistency across ≥2 independent secondary sources. No fact in this document carries direct FIFA-primary confirmation; tags that previously read "[T2] FIFA primary of record" have been demoted to **[T-sec; FIFA-primary verification PENDING]** to reflect that the FIFA URL is the *intended* source of record but has not been fetched. Items that could not be confirmed against the FIFA primary are listed in **Open items** at the end.
>
> **BLOCKING PRECONDITION (engine must not run for record until cleared).** Before the simulator is run to produce any artifact of record, a human must open the FIFA Competition Regulations / knockout-stage bracket article and the official match schedule and **diff §2.1–§2.4 and Annex C (§3) cell-by-cell against the FIFA primary**. This is not a deferred open-item: it is a hard precondition. The independent T-sec corroboration (Wikipedia + ESPN, mutually consistent) is sufficient for development and internal-consistency checks but is **not** a substitute for the primary diff. Until a human signs off on this diff, the engine output is "development only."

---

## 1. Competition format

| Fact | Value | Tier | Source |
|---|---|---|---|
| Teams | 48 | [T-sec; FIFA-primary verification PENDING] | FIFA Council approval 14 Mar 2023; [Wikipedia 2026 FIFA World Cup](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup) tracing to FIFA |
| Groups | 12, lettered **A–L** | [T-sec] | [Wikipedia](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup); [Gulf News citing FIFA](https://gulfnews.com/sport/football/fifa-world-cup-2026-to-feature-12-groups-of-four-teams-1.1678815163795) |
| Teams per group | 4 | [T-sec; FIFA-primary verification PENDING] | FIFA Council 14 Mar 2023 |
| Group-stage matches | **72** (12 groups × C(4,2)=6) | [T-sec] | [Wikipedia 2026 FIFA World Cup](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup) |
| Knockout matches | **32** (incl. third-place match) | [T-sec] | [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage) |
| **Total matches** | **104** | [T-sec] | [Wikipedia](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup); [CBS Sports citing FIFA](https://www.cbssports.com/soccer/news/world-cup-2026-format-fifa-sticks-with-four-team-groups-as-tournament-grows-to-104-games-over-40-days) |
| Each team plays | 3 group matches min. | [T-sec] | FIFA rationale ("minimum of three matches"), [Soccerway/FIFA](https://www.soccerway.com/news/soccer-world-cup-how-the-new-48-team-format-at-the-2026-world-cup-will-work/tIrc4C5j) |

**Advancement counts (the critical 24 + 8 = 32):**

- Top **2** of each of **12** groups advance → **24** teams. [T-sec] [Al Jazeera citing FIFA](https://www.aljazeera.com/sports/2026/5/14/fifa-world-cup-2026-what-to-expect-from-the-48-team-format)
- **8** best third-placed teams (of 12 third-placed sides) advance → **8** teams. [T-sec] same source.
- Total into **Round of 32 = 24 + 8 = 32**. [T-sec] [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage).
- 4 of the 12 third-placed teams are eliminated. Implied identity; 12 − 8 = 4. [T-sec] [FOX Sports](https://www.foxsports.com/stories/soccer/fifa-world-cup-group-stage-third-place-tiebreakers).

**Knockout progression:** Round of 32 → Round of 16 → Quarter-finals → Semi-finals → Final, plus a Third-place match. Single-elimination from R32 onward. [T-sec] [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage).

**Match-number anchors (official numbering):** Group stage = matches 1–72. Round of 32 = **73–88** (16 matches). Round of 16 = **89–96** (8). Quarter-finals = **97–100** (4). Semi-finals = **101–102** (2). Third-place match = **103**. Final = **104**. [T-sec] [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage). FIFA primary of record (verification PENDING — not fetched): [FIFA official match schedule](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures).

**Group third-place ranking tie-break order** (used to pick the 8 best thirds), in order: (1) points, (2) goal difference, (3) goals scored, (4) team-conduct/fair-play score (yellow/red cards), (5) FIFA World Ranking [some secondary sources list "drawing of lots" as the final fallback in place of FIFA Ranking — see Open items]. [T-sec] [FOX Sports](https://www.foxsports.com/stories/soccer/fifa-world-cup-group-stage-third-place-tiebreakers); FIFA primary of record (verification PENDING — not fetched): FIFA World Cup 2026 Competition Regulations.

---

## 2. Deterministic R32 → R16 → QF bracket map

> **Notation.** `1X` = winner of Group X; `2X` = runner-up of Group X; `3{set}` = the best third-placed team allocated to that slot, drawn from one of the listed groups (the actual group is resolved by the Annex C table in §3). Match numbers are FIFA's official numbering.

### 2.1 Round of 32 (matches 73–88) — all 16 slots enumerated

| Match | Pairing | Type |
|---|---|---|
| 73 | **2A** vs **2B** | RU vs RU |
| 74 | **1E** vs **3 (A/B/C/D/F)** | W vs 3rd |
| 75 | **1F** vs **2C** | W vs RU |
| 76 | **1C** vs **2F** | W vs RU |
| 77 | **1I** vs **3 (C/D/F/G/H)** | W vs 3rd |
| 78 | **2E** vs **2I** | RU vs RU |
| 79 | **1A** vs **3 (C/E/F/H/I)** | W vs 3rd |
| 80 | **1L** vs **3 (E/H/I/J/K)** | W vs 3rd |
| 81 | **1D** vs **3 (B/E/F/I/J)** | W vs 3rd |
| 82 | **1G** vs **3 (A/E/H/I/J)** | W vs 3rd |
| 83 | **2K** vs **2L** | RU vs RU |
| 84 | **1H** vs **2J** | W vs RU |
| 85 | **1B** vs **3 (E/F/G/I/J)** | W vs 3rd |
| 86 | **1J** vs **2H** | W vs RU |
| 87 | **1K** vs **3 (D/E/I/J/L)** | W vs 3rd |
| 88 | **2D** vs **2G** | RU vs RU |

Source: [T-sec], cross-checked across [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage) and [ESPN match schedule](https://www.espn.com/soccer/story/_/id/48939282/2026-fifa-world-cup-fixtures-results-match-schedule-group-stage-knockout-rounds-bracket) (consistent). FIFA primary of record (verification PENDING — not fetched; subject to the BLOCKING PRECONDITION at the top of this file): [FIFA knockout-stage bracket article](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/knockout-stage-match-schedule-bracket) and the [official match schedule](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures).

**Structural invariants (engine-verifiable assertions):**
- Exactly **8** matches are Winner-vs-Third: {74, 77, 79, 80, 81, 82, 85, 87}.
- Exactly **4** matches are Winner-vs-Runner-up: {75, 76, 84, 86}.
- Exactly **4** matches are Runner-up-vs-Runner-up: {73, 78, 83, 88}.
- No group winner ever meets another group winner in the R32.
- The 8 winner-vs-third matches are precisely the 8 destination slots of the Annex C third-place allocation in §3. The receiving winners are {1E, 1I, 1A, 1L, 1D, 1G, 1B, 1K} — i.e. winners of groups **A, B, D, E, G, I, K, L** receive a third; winners of **C, F, H, J** do not (they face a runner-up).

### 2.2 Round of 16 (matches 89–96) — feed map

| Match | Feeders |
|---|---|
| 89 | W74 vs W77 |
| 90 | W73 vs W75 |
| 91 | W76 vs W78 |
| 92 | W79 vs W80 |
| 93 | W83 vs W84 |
| 94 | W81 vs W82 |
| 95 | W86 vs W88 |
| 96 | W85 vs W87 |

Source: [T-sec] [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage). FIFA primary of record (verification PENDING — not fetched): [FIFA knockout-stage bracket article](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/knockout-stage-match-schedule-bracket).

### 2.3 Quarter-finals (matches 97–100) — feed map and the four QF "quadrants"

| QF Match | Feeders | R16 feeders (expanded) | R32 slots in this quadrant |
|---|---|---|---|
| **97** | W89 vs W90 | W(74·77) vs W(73·75) | {73,74,75,77} |
| **98** | W93 vs W94 | W(83·84) vs W(81·82) | {81,82,83,84} |
| **99** | W91 vs W92 | W(76·78) vs W(79·80) | {76,78,79,80} |
| **100** | W95 vs W96 | W(86·88) vs W(85·87) | {85,86,87,88} |

Source: [T-sec] [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage), consistent with ESPN. SF-feed of each QF (matches 89–96 → 97–100) re-confirmed by direct fetch of the Wikipedia knockout-stage page on 2026-06-15. FIFA primary of record (verification PENDING — not fetched): [FIFA knockout-stage bracket article](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/knockout-stage-match-schedule-bracket).

**Quadrant interpretation for the simulator.** Each QF berth is contested by exactly the **four** R32 matches (eight R32 starting slots) listed in the last column. Any two teams whose R32 slots fall in the same quadrant are **mutually exclusive** for that QF berth. The four quadrants partition the 16 R32 matches {73–88} disjointly and exhaustively (4 × 4 = 16). This is the mutual-exclusivity structure the engine must respect when computing "reach QF" / "reach SF" marginals.

**Load-bearing structure for THIS project.** The project's optimisation targets are reach-R16 and reach-QF only. The **QF quadrant partition above is therefore the load-bearing structure**: it fully determines same-quadrant mutual exclusivity at the QF, which is the deepest dependence the current objective touches. The SF/half wiring in §2.4 does not affect any reach-R16 or reach-QF probability; it is documented and corrected for internal consistency and for any later extension to reach-SF / reach-Final targets. The quadrant→R32-slot map in the last column above is the one the engine must get right for the current objective.

### 2.4 Semi-finals, third place, final

- SF (match **101**): **W97 vs W98**. SF (match **102**): **W99 vs W100**.
- The two **bracket halves / "pathways"** (each half is the pair of QFs that meet in one semi-final): **Half-1 = QF97 ∪ QF98**, R32 slots **{73,74,75,77, 81,82,83,84}**; **Half-2 = QF99 ∪ QF100**, R32 slots **{76,78,79,80, 85,86,87,88}**. Teams in opposite halves can only meet in the Final. (Each half is the union of two §2.3 quadrants — QF97={73,74,75,77} and QF98={81,82,83,84} for Half-1; QF99={76,78,79,80} and QF100={85,86,87,88} for Half-2 — so §2.3 and §2.4 are now mutually consistent: the halves are an exact coarsening of the quadrant partition.)
- Third-place match = **103** (losers of 101, 102). Final = **104** (winners of 101, 102).

Source: [T-sec] [Wikipedia knockout stage](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_knockout_stage). The SF pairing 101 = W97 vs W98 and 102 = W99 vs W100 was **re-confirmed by direct fetch of the Wikipedia knockout-stage page on 2026-06-15** (page text: "Match 101: Winner Match 97 vs Winner Match 98"; "Match 102: Winner Match 99 vs Winner Match 100"). **Caveat:** this SF/half wiring remains secondary-sourced (Wikipedia mirror only) and must be confirmed against the FIFA primary before the engine locks — the same condition that governs the R32 map (§2.1). It is covered by the BLOCKING PRECONDITION at the top of this file. Note that for the current reach-R16 / reach-QF objective this SF/half correction is for internal consistency only (see the load-bearing note in §2.3); it becomes load-bearing only if the objective is extended to reach-SF or reach-Final.

### 2.5 Bracket revision history (CRITICAL CONTEXT) — partially verified

**Confirmed facts:**
- **10 Jan 2017:** FIFA approved a 48-team expansion originally structured as **16 groups of 3** feeding a 32-team R32. [T-sec] [Wikipedia 2026 FIFA World Cup](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup).
- **14 Mar 2023:** FIFA Council approved the **revised group-stage format** — **12 groups of 4** with top-2 + 8 best thirds → new Round of 32. This is the group-stage format change. [T-sec] [Wikipedia](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup); [Guardian/PressReader 16 Mar 2023 citing FIFA](https://www.pressreader.com/usa/the-guardian-usa/20230316/282295324433191).
- **Competitive-balance "two pathways" mechanism (the seeding revision):** FIFA established two separate pathways (bracket halves) to the semi-finals and seeded the draw so the No.1 (Spain) and No.2 (Argentina) ranked sides are in opposite pathways, as are No.3 (France) and No.4 (England); winning their groups, each top-2 pair can only meet in the Final and all four can only meet in the SFs. [T-sec] [Wikipedia draw](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_draw); [SI](https://www.si.com/soccer/unprecedented-rule-change-fifa-implemented-2026-world-cup-draw).

**Claim requiring manual FIFA verification (see Open items):** The task states FIFA *revised the R32→R16 bracket wiring in 2024* (changing the original December 2022 knockout schedule so the two best-ranked qualified teams could only meet in the final). The **outcome** of that intent — the current bracket in §2.1–2.4 with top seeds in opposite halves — is well-corroborated. However, I could **not** locate, in any currently-fetchable source, an explicit dated statement (e.g., a specific 2024 FIFA press release) that re-mapped the group-to-slot wiring relative to a December-2022 original. The **current/final** bracket documented above is the operative one; treat the precise revision date and the diff-from-original as **unverified against FIFA primary**.

---

## 3. The 8-best-third-place assignment table (Annex C)

**Rule type.** FIFA does **not** route thirds by a free draw; it uses a **pre-published deterministic lookup table** = **Annex C** of the FIFA World Cup 2026 Competition Regulations. The table enumerates every way 8 of the 12 third-placed teams can be the qualifiers and, for each, fixes which third goes to which R32 winner-vs-third slot. FIFA primary of record (verification PENDING — not fetched): **FIFA World Cup 2026 Competition Regulations, Annex C** (fifa.com publications). [T-sec attribution of the Annex C designation] [worldcuplocaltime](https://worldcuplocaltime.com/world-cup-2026-495-scenarios-round-of-32/); structure mirrored at [Wikipedia third-place template](https://en.wikipedia.org/wiki/Template:2026_FIFA_World_Cup_third-place_table).

**Table size.** **495 rows** = C(12,8) = the number of ways to choose which 8 of 12 groups supply a qualifying third. [T-sec] verified numerically: C(12,8) = C(12,4) = 495. Each row = one qualifying-group combination → an assignment of the 8 thirds to the 8 receiving slots.

**Receiving slots (destinations).** The 8 winner-vs-third R32 matches are {74, 77, 79, 80, 81, 82, 85, 87} with receiving winners {1E, 1I, 1A, 1L, 1D, 1G, 1B, 1K}. The Wikipedia template renders the destinations in a canonical paired layout with column headers **1A vs · 1B vs · 1D vs · 1E vs · 1G vs · 1I vs · 1K vs · 1L vs** (i.e. one column per receiving group winner A,B,D,E,G,I,K,L). Each cell holds the `3X` routed to that winner for that combination. [T-sec] [Wikipedia third-place template](https://en.wikipedia.org/wiki/Template:2026_FIFA_World_Cup_third-place_table).

**Per-slot eligibility constraint** (which groups' thirds *can* reach each destination — from §2.1, a hard constraint the table always satisfies):

| Destination (winner) | R32 match | Eligible third-place groups |
|---|---|---|
| 1A | 79 | C, E, F, H, I |
| 1B | 85 | E, F, G, I, J |
| 1D | 81 | B, E, F, I, J |
| 1E | 74 | A, B, C, D, F |
| 1G | 82 | A, E, H, I, J |
| 1I | 77 | C, D, F, G, H |
| 1K | 87 | D, E, I, J, L |
| 1L | 80 | E, H, I, J, K |

Source: [T-sec] derived from §2.1 bracket map (Wikipedia/ESPN, mutually consistent). FIFA primary of record (verification PENDING — not fetched): Annex C.

**Anchor rows of the 495-row table (verbatim, for engine unit-tests) — [verification-gap: Wikipedia mirror only; confirm against FIFA Annex C primary]:** Column order = [combination No.] | [groups supplying the 8 thirds] | assignment under headers (1A,1B,1D,1E,1G,1I,1K,1L):

| No. | Third-placed teams from groups | 1A | 1B | 1D | 1E | 1G | 1I | 1K | 1L |
|---|---|---|---|---|---|---|---|---|---|
| 1 | E F G H I J K L | 3E | 3J | 3I | 3F | 3H | 3G | 3L | 3K |
| 2 | D F G H I J K L | 3H | 3G | 3I | 3D | 3J | 3F | 3L | 3K |
| 495 | A B C D E F G H | 3H | 3G | 3B | 3C | 3A | 3F | 3D | 3E |

Source: [T-sec] [Wikipedia third-place template](https://en.wikipedia.org/wiki/Template:2026_FIFA_World_Cup_third-place_table). **[verification-gap: Wikipedia mirror only; confirm against FIFA Annex C primary.]** These three rows are retained as prospective engine unit-test fixtures but are **not yet confirmed against the FIFA Annex C primary** (which was not fetched — see the BLOCKING PRECONDITION). **The full 493 interior rows are NOT reproduced here** — see Open items. The engine must **ingest the complete 495-row Annex C table wholesale** from the FIFA primary (or a verified mirror) rather than interpolate; the per-slot eligibility table above plus these three anchors are sufficient to validate a loaded copy but **not** to regenerate the interior assignments, because within the eligibility constraints FIFA's specific cell assignments are fixed by Annex C and not derivable from a simple rule. Validation of the loaded table must assert that **each row assigns exactly the 8 qualifying groups' thirds** and that **every assignment respects the per-slot eligibility table**, in addition to matching these three (still-unconfirmed) anchor rows.

**Implementation note (known bug source).** The combination key is the *set of 8 groups that supplied a qualifying third*, NOT the ranking of the thirds. Resolve which 8 groups qualify first (via the §1 third-place ranking tie-breaks), look that 8-group set up in Annex C, then read off the 8 `3X→slot` assignments. Do not assume the highest-ranked third always goes to slot 1A; the mapping is combinatorial, not rank-ordered.

---

## 4. Data-availability notes

| Item | Source | Tier |
|---|---|---|
| **Final group draw** | Held **5 Dec 2025**, John F. Kennedy Center for the Performing Arts, Washington, D.C. | [T-sec] [Wikipedia draw](https://en.wikipedia.org/wiki/2026_FIFA_World_Cup_draw) — verify on [FIFA draw page](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026) |
| **Official fixture list / match schedule** | [FIFA official scores-fixtures](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/scores-fixtures); standings at [FIFA standings](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/standings) | [T2] target — verification PENDING (not fetched) |
| **Knockout bracket article** | [FIFA knockout-stage bracket](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/articles/knockout-stage-match-schedule-bracket) | [T2] target — verification PENDING (not fetched) |
| **Competition Regulations / Annex C (third-place table)** | FIFA World Cup 2026 Competition Regulations PDF (fifa.com publications, ~May 2025) | [T2] target — verification PENDING (not machine-fetched — see Open items + BLOCKING PRECONDITION) |
| **Group composition (Groups A–L)** | [FIFA standings](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/standings) | [T2] target — verification PENDING (not fetched) |
| **Bookmaker advancement-market odds** | Aggregator: [Oddschecker World Cup](https://www.oddschecker.com/football/world-cup) (cross-book "to qualify from group" / "to reach R16/QF"); books: [DraftKings WC2026](https://sportsbook.draftkings.com/leagues/soccer/world-cup-2026); editorial snapshots: [CBS Sports odds](https://www.cbssports.com/betting/news/world-cup-odds/), [FOX Sports advance odds](https://www.foxsports.com/stories/soccer/2026-world-cup-odds-teams-favored-advance-knockout-stage); tracker: [Neil Paine odds tracker](https://neilpaine.substack.com/p/2026-world-cup-odds-tracker) | [T4]/[T-sec] |

> Odds note: for a calibration/benchmark target the simulator should prefer **de-vigged** consensus from an aggregator (Oddschecker) over a single book; "to advance from group" markets are the cleanest cross-check for the group-stage module, and "to reach QF/SF/Final" markets for the bracket module. Document the book(s), snapshot timestamp, and vig-removal method when used as a benchmark (per quant-project reporting rules).

---

## Open items / residual uncertainty

1. **FIFA primary not machine-fetched (now a BLOCKING PRECONDITION, see top of file).** Every `fifa.com` / `tickets.fifa.com` URL returned HTTP 403 / empty to the automated fetcher. All §1–§3 *values* are from secondary mirrors (Wikipedia, ESPN, FOX, worldcuplocaltime) that cite FIFA, cross-checked for mutual consistency (≥2 sources where possible). The cell-by-cell diff of §2.1–§2.4 and Annex C (§3) against the FIFA primary has been **elevated from an open-item to an explicit BLOCKING PRECONDITION** stated near the top of this file: the engine must not run for record until a human completes that diff. The full bracket map (§2.1–§2.4) is internally consistent and agrees across Wikipedia and ESPN, but has **not** been confirmed against the FIFA primary in any session.

2. **2024 bracket-revision claim — date/diff unverified.** The *current/final* bracket (§2.1–§2.4, top seeds in opposite halves) is well-corroborated. The specific assertion that FIFA *re-wired the R32→R16 mapping in 2024* relative to a *December 2022 original*, and the exact date/nature of that change, could **not** be confirmed against any currently-fetchable source. The corroborated mechanism is the "two pathways" competitive-balance seeding tied to the **5 Dec 2025** draw (§2.5). **Action:** locate the dated FIFA press release / regulations changelog to confirm the revision date and the original-vs-final diff; until then treat the "2024 revision" framing as plausible-but-unverified and rely on the *current* bracket as documented.

3. **Annex C interior rows (493 of 495) not reproduced.** Only anchor rows No.1, No.2, No.495 and the per-slot eligibility constraints (§3) were captured. The remaining 493 combination→assignment rows must be ingested wholesale from the FIFA Competition Regulations Annex C (or a verified full mirror such as the Wikipedia third-place template, which reproduces all 495). **This is the single highest bug-risk input.** The mapping is combinatorial (not rank-ordered), so it cannot be regenerated from a rule — it must be loaded verbatim and validated against the §3 eligibility table (every assigned `3X` must lie in the destination's eligible-group set) and the three anchor rows. **Action:** load all 495 rows from the primary/mirror and add a unit test asserting (a) 495 rows, (b) each row assigns exactly the 8 qualifying groups' thirds, (c) every assignment respects the eligibility table, (d) anchor rows match.

4. **Third-place final tie-break (criterion 5) discrepancy.** Sources split on whether the 5th-level tie-break for ranking thirds is "FIFA World Ranking" (FOX) or "drawing of lots" (an earlier-format summary). Low impact on a simulator (5th-level ties are near-zero probability) but should be resolved against the Competition Regulations text. Also confirm the *intra-group* third-place tie-break chain vs the *cross-group best-thirds* ranking chain are the correct, separate rule sets.

5. **SF pairing — CORRECTED and re-confirmed (secondary).** §2.4 now reads SF101 = **W97 vs W98** and SF102 = **W99 vs W100**, with Half-1 = QF97 ∪ QF98 and Half-2 = QF99 ∪ QF100. This was re-confirmed on 2026-06-15 by direct fetch of the Wikipedia knockout-stage page (verbatim: "Match 101: Winner Match 97 vs Winner Match 98"; "Match 102: Winner Match 99 vs Winner Match 100"). The previous draft (97↔99 / 98↔100) was inconsistent with the §2.3 quadrant grouping and has been corrected; §2.3 and §2.4 now agree (halves = coarsening of quadrants). **Residual gap:** still secondary-sourced (Wikipedia mirror); confirm against the FIFA bracket article under the BLOCKING PRECONDITION. **Impact:** none on the current reach-R16 / reach-QF objective (the QF quadrant partition in §2.3 is the load-bearing structure); load-bearing only for any later reach-SF / reach-Final extension.

6. **Group membership not captured here.** This note fixes the *structure* only. The actual teams in Groups A–L (from the 5 Dec 2025 draw) must be loaded separately from [FIFA standings](https://www.fifa.com/en/tournaments/mens/worldcup/canadamexicousa2026/standings) and are out of scope for this structural document.

# Research Note — Match-Results Data Sources and Empirical Model Parameters

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Author:** research/data-sourcing agent
**Purpose:** Source (a) the match-results dataset and (b) empirically-grounded
values/ranges for the bivariate-Poisson / Dixon–Coles match-outcome model that
the optimizer re-fits on *recent international matches* (not past World Cups),
using continuously-updated team ratings as the strength input. Every numeric
parameter below carries a source or an explicit derivation; gaps are flagged in
the final section. Companion machine-readable file:
[config/empirical_priors_2026-06-15.json](../../config/empirical_priors_2026-06-15.json).

Evidence-tier key (per project hierarchy): 1 = peer-reviewed; 2 = official
docs/canonical reference; 3 = standards; 4 = vetted technical forum/community.

---

## 1. Match-results dataset (model-fitting population)

### 1.1 Canonical open dataset — Mart Jürisoo "International football results"

**Confirmed.** GitHub repo [martj42/international_results](https://github.com/martj42/international_results),
mirrored on Kaggle as
[martj42/international-football-results-from-1872-to-2017](https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017)
(slug retains the old "2017" suffix; the live title reads "1872 to 2026").

| Property | Value | Verification |
|---|---|---|
| Coverage span | First official international (Scotland 0–0 England, 1872-11-30) to present | Raw CSV header + first rows fetched 2026-06-15 (Tier 2) |
| Row count | ~49,400 men's full-international results (49,398 at the 2024 README snapshot; Kaggle title now ~49,393–49,400+) | GitHub README (Tier 2) |
| Scope | Men's full internationals only. **Excludes** Olympic Games, B-teams, U-23, league/regional selects | GitHub README (Tier 2) |
| Update cadence | Maintainer pushes after most international match windows (near-continuous; daily-to-weekly during windows). No formal SLA — pin by commit SHA. | repo activity (Tier 4) |
| License | **CC0-1.0** (public domain dedication) — no attribution required, redistribution unrestricted | repo LICENSE / README (Tier 2) |

**`results.csv` schema (header verbatim, fetched 2026-06-15):**

```
date,home_team,away_team,home_score,away_score,tournament,city,country,neutral
```

First three rows (verbatim):

```
1872-11-30,Scotland,England,0,0,Friendly,Glasgow,Scotland,FALSE
1873-03-08,England,Scotland,4,2,Friendly,London,England,FALSE
1874-03-07,Scotland,England,2,1,Friendly,Glasgow,Scotland,FALSE
```

Field semantics (from README): `home_team`/`away_team` use the team's **current**
name; `country` uses the country name **at the time of the match**; `neutral` is
TRUE/FALSE for a neutral venue (when TRUE the "home_team" label has no venue
meaning — relevant for the home-advantage term). Companion files in the repo:
`shootouts.csv`, `goalscorers.csv`, `former_names.csv`.

**Deterministic fetch path (pin by SHA in the pipeline):**

```
https://raw.githubusercontent.com/martj42/international_results/master/results.csv
```

Confirmed to resolve to the CSV (Tier 2, fetched 2026-06-15). For reproducibility
**do not** fetch `master` at run time; resolve `master` to a commit SHA once, then
fetch the immutable blob form so the snapshot is byte-stable:

```
https://raw.githubusercontent.com/martj42/international_results/<COMMIT_SHA>/results.csv
```

Record the resolved `<COMMIT_SHA>` and the SHA-256 of the downloaded file in
`data/_manifest.json` per the project reproducibility contract.

### 1.2 Alternatives / cross-checks

- **footballcsv** ([footballcsv.github.io](https://footballcsv.github.io/)) —
  open-data (public-domain) football CSVs; carries a mirror of the Jürisoo
  internationals to ~2020. Use only as a staleness cross-check; the martj42 repo
  is fresher. (Tier 4.)
- **Kaggle derivative mirrors** (e.g. `patateriedata/all-international-football-results`,
  `aissaouihamda/international-football-matches-1872-present`) repackage the same
  martj42 data; they add lag and indirection. **Prefer the GitHub raw source.**
- **Nations League / competition coverage:** the martj42 `tournament` field
  already labels UEFA Nations League, World Cup, continental championships and
  qualifiers, Confederations Cup, and friendlies, so confederation-level
  competition coverage is intrinsic — no separate Nations League feed needed.
- **Elo time series (ratings, not results):** see §2.

---

## 2. Ratings history (strength input)

### 2.1 World Football Elo — eloratings.net

**Primary rating source.** The optimizer's strength covariate. Methodology is
the World Football Elo Ratings system. The canonical site
[eloratings.net](https://www.eloratings.net/) is JS-rendered (its `/about` and
ratings tables load via `ratings.js` and are **not** WebFetch-retrievable as
static HTML — confirmed 2026-06-15, consistent with the existing
[data-provenance note](research_data-provenance_2026-06-15.md) item 4). The
documented formula and constants are captured verbatim from
[Wikipedia: World Football Elo Ratings](https://en.wikipedia.org/wiki/World_Football_Elo_Ratings)
(Tier 2), which transcribes the eloratings.net methodology.

**Update formula (verbatim):**

```
Rn = Ro + P,   with   P = K · G · (W − We)
```

`Rn` = new rating, `Ro` = old rating, `W` = match result (1 win / 0.5 draw /
0 loss), `We` = expected result.

**Expected result (verbatim):**

```
We = 1 / (10^(−dr/400) + 1)
```

`dr` = rating difference = (own Elo − opponent Elo) + **home-advantage term**.

**Home advantage:** add **100 Elo points** to the home side's `dr` (0 at a
neutral venue). On the logistic scale this 100-point home bonus corresponds to a
home expected-result of `1/(10^(−100/400)+1) ≈ 0.640` between equal teams.

**K-factor (weight) by match importance (verbatim table):**

| Match type | K |
|---|---|
| World Cup finals; Olympic Games (1908–1980) | 60 |
| Continental championship / intercontinental tournament finals | 50 |
| World Cup & continental qualifiers; other major tournaments | 40 |
| All other tournaments | 30 |
| Friendly matches | 20 |

**Goal-difference index `G` (verbatim):**

- Draw or 1-goal margin: `G = 1`
- 2-goal margin: `G = 3/2`
- N-goal margin, N ≥ 3: `G = (11 + N) / 8`

**Obtaining a historical Elo time series:** (a) recompute it deterministically
from the §1 results dataset by replaying the formula above (preferred — fully
reproducible, no scraping, point-in-time-correct, and required to avoid
look-ahead since eloratings.net only exposes current values); or (b) use a
published reconstructed series, e.g. the Kaggle dataset
[saifalnimri/international-football-elo-ratings (1872–2025)](https://www.kaggle.com/datasets/saifalnimri/international-football-elo-ratings)
as a cross-check only (third-party reconstruction; verify against (a)). A
current-snapshot Elo table (2026-06-11) already lives in
[data/external/team_ratings_2026.json](../../data/external/team_ratings_2026.json)
via the international-football.net mirror.

**Snapshot isolation (leakage rule).** `data/external/team_ratings_2026.json` is a
**FORECAST-TIME-ONLY artifact**: usable **only** for the live WC2026 forecast,
**NEVER** in any historical walk-forward fit or score. All historical Elo used in
fitting/scoring must be **recomputed in-pipeline from `results.csv`** (option a). The
2026-06-11 snapshot is reconciled against the in-pipeline recompute **as a consistency
check only** — **log the discrepancy**; it never substitutes for the recomputed series
in a historical fold.

**Recommendation:** recompute Elo in-pipeline from results (option a) so every
rating used at time *t* is computable from data available at *t* (satisfies the
no-look-ahead rule in [rules/quant-project.md](../../../../.claude/rules/quant-project.md)),
and respect point-in-time discipline: the rating `R(t⁻)` for match *t* is built only
from matches dated strictly before *t*, with a purge/embargo at the rating→θ handoff
(see the calibration note §5b.1–§5b.2).

### 2.2 FIFA / Coca-Cola Men's World Ranking — secondary

Secondary covariate / tie-break. It is the published 5th-level third-place
ranking tiebreaker for WC2026, so it is needed structurally regardless. As an
*outcome predictor* it is weaker than Elo (Hvattum & Arntzen 2010 show Elo-difference
is a strong single predictor and benchmark it against bookmaker odds —
[doi:10.1016/j.ijforecast.2009.10.002](https://doi.org/10.1016/j.ijforecast.2009.10.002),
Tier 1). Current edition (2026-06-11) snapshot is already collected (see
[data-provenance note](research_data-provenance_2026-06-15.md)). Reference:
[Wikipedia: FIFA Men's World Ranking](https://en.wikipedia.org/wiki/FIFA_Men%27s_World_Ranking).

---

## 3. Empirical parameters (values / ranges with citations or derivation)

All values below are intended as **priors / search-range centers / sanity
bounds**, not hard-coded constants. The model re-fits attack/defence/home/ρ on
the recent-international population by weighted ML; these entries justify the
prior means and grid ranges and replace arbitrary magic numbers.

### 3.1 Rating volatility — PRIMARY: Glicko-2 RD; scalar σ demoted to fallback

**No single peer-reviewed point estimate of "the standard error of an
international team's Elo" was located.** The **primary path drops the scalar σ
entirely** in favour of a per-team uncertainty estimate; a scalar band is retained
only as an empirically-calibrated fallback (see §5).

**PRIMARY — Glicko-2 per-team Rating Deviation (RD).** Adopt an *uncertainty-aware*
rating that estimates each team's rating-deviation directly rather than assuming a
scalar σ — **Glicko-2** (Glickman). Glicko-2 augments Elo with a per-team Rating
Deviation (RD) and a volatility parameter, so the "σ on the rating" becomes a
**fitted, time-varying RD per team** instead of a global constant. This is the
operative rating-uncertainty input for the perturbation ensemble. Glickman, M. E.
(1999/2001), "Parameter estimation in large dynamic paired comparison experiments,"
*JRSS-C* 48(3):377–394,
[doi:10.1111/1467-9876.00159](https://doi.org/10.1111/1467-9876.00159) (Tier 1);
Glicko-2 spec: [glicko.net/glicko/glicko2.pdf](http://www.glicko.net/glicko/glicko2.pdf)
(Tier 2).

**FALLBACK ONLY — scalar σ, empirically calibrated, NOT K-factor-derived.** If a
scalar σ must be used (no Glicko-2 RD available), it **must be calibrated empirically**
— from the **RD distribution** or from the **out-of-sample rating-prediction-error
dispersion** — **not** from the K-factor heuristic. The K-factor accumulation argument
below is shown only to *bound* a plausible band; **the band must not be used as the
σ value, and σ must not be set from K**. *(K-factor sketch, for bounding only: one
match moves Elo by `ΔR = K·G·(W − We)`; with `Var(W − We) ≤ 0.25` and `G ≈ 1`, the
per-match step SD is `σ_step ≲ K·0.5` — ≈ 20 for `K = 40`, ≈ 10 for `K = 20` — and a
1–2-window accumulation lands around **[25, 60] Elo**. The legacy σ = 40 sits inside
this band but is K-derived and therefore **demoted to a fallback**; it is not a fitted
or independently-cited value.)* Note: classic Elo theory fixes the *performance*
standard deviation at **σ = 200** points per player and σ' = 200√2 ≈ 282.84 for the
difference ([Wikipedia: Elo rating system](https://en.wikipedia.org/wiki/Elo_rating_system),
Tier 2) — this is the within-game performance scale, **not** the rating's estimation
error, and must not be conflated with the σ being replaced here.

**Action for the ensemble:** use **Glicko-2 RD** as the primary per-team rating
uncertainty and **drop the scalar σ**. Only if RD is unavailable, fall back to a scalar
**empirically calibrated** from the RD distribution or out-of-sample rating-prediction
error (the [25, 60] band is a bound for sanity, not the value); never fix σ = 40 and
never derive σ from the K-factor.

### 3.2 Home advantage

Two scales — keep both, applied to the matching covariate.

- **Elo scale: +100 Elo points** to the home side (0 at neutral venues). Verbatim
  from the World Football Elo methodology
  ([Wikipedia: World Football Elo Ratings](https://en.wikipedia.org/wiki/World_Football_Elo_Ratings),
  Tier 2). Equal-strength home expected result ≈ 0.640. For WC2026 the home term
  applies **only** when a host (USA / MEX / CAN) plays at home — gate it on the
  per-match `country` in [venues_2026.json](../../data/external/venues_2026.json);
  all other WC2026 matches are effectively neutral.

- **Goals scale (Poisson home log-effect): ≈ 0.25–0.30** as a prior mean for the
  additive home term in `log λ`. **This ~0.29 goals-scale value is Tier-4-anchored:**
  it is a fitted *club-level* Dixon–Coles home parameter, **0.294** (2017/18 EPL ML
  fit, dashee87, Tier 4), close to the widely reproduced ~0.27 (`exp(0.29) ≈ 1.34×`
  more goals for the home side). **Pollard 2008 supports only the *qualitative
  existence* of home advantage**, not this numeric prior. **The operative number must
  be COMPUTED on the international dataset** (home/away mean-goal split on
  `neutral == FALSE`); the ~0.29 figure is a blog-fit prior/grid center, do not import
  it as a fitted international value.

- **Raw international split (for sanity/calibration, compute on the §1 data):**
  home advantage in international football is well established and substantial.
  **Pollard 2008 documents the *existence* of home advantage in football
  qualitatively** (it is "an unsolved puzzle"); it does **not** supply a goals-scale
  point estimate for international matches.
  Pollard, R. (2008), "Home advantage in football: a current review of an unsolved
  puzzle," *The Open Sports Sciences Journal* 1:12–14,
  [doi:10.2174/1875399X00801010012](https://doi.org/10.2174/1875399X00801010012)
  ([benthamopen.com/ABSTRACT/TOSSJ-1-12](https://benthamopen.com/ABSTRACT/TOSSJ-1-12),
  Tier 1). **Flag:** Pollard supports only the qualitative existence of home
  advantage; the ~0.29 goals-scale prior is Tier-4 (blog fit) and must be **computed
  on the dataset** (restrict to `neutral == FALSE`, report the home/away mean-goal
  split) as the empirical anchor.

### 3.3 Mean goals per international match

**Best practice: compute directly from the §1 dataset** (it is the model-fitting
population, so the fitted Poisson intercept *is* this quantity) and report the
restricted-window mean. Literature/benchmark anchors for sanity-checking the
fitted intercept:

- **Modern World Cup finals: ≈ 2.5–2.7 goals per match.** 2002→2018 average 2.48;
  2014 = 2.67, 2018 = 2.64, 2022 = 2.63
  ([Statista: WC goals per game 1930–2022](https://www.statista.com/statistics/269031/goals-scored-per-game-at-the-fifa-world-cup-since-1930/),
  Tier 4; cross-check [footballhistory.org WC statistics](https://www.footballhistory.org/world-cup/statistics.html)).
  Total match mean ≈ **2.6** is a reasonable benchmark; per-side mean ≈ **1.3**,
  split ~1.5 home / ~1.1 away after the home term. Use the **dataset-computed**
  value as the operative number; this band is the cross-check, not the input.

### 3.4 Dixon–Coles ρ (low-score dependence)

**Sign: negative. Typical fitted range ≈ −0.03 to −0.18; prior center ≈ −0.13.**

- Original Dixon & Coles (1997) report a **negative** ρ for English league data
  (more one-sided low scores than independent Poisson predicts), JRSS-C 46(2):265–280,
  [doi:10.1111/1467-9876.00065](https://doi.org/10.1111/1467-9876.00065) (Tier 1,
  already in [literature references](../literature/literature_references_2026-06-15.md)).
- Reproduced ML fits land near **ρ ≈ −0.13**: a 2017/18 EPL ML fit gives
  **ρ = −0.1285**, matching the opisthokonta blog's −0.13
  (dashee87, [post](https://dashee87.github.io/football/python/predicting-football-results-with-statistical-modelling-dixon-coles-and-time-weighting/),
  Tier 4; `goalmodel::rho.ml`, [rdrr.io](https://rdrr.io/github/opisthokonta/goalmodel/man/rho.ml.html), Tier 4).

**Action:** estimate ρ by ML on the international population (it affects only the
four scorelines 0-0, 1-0, 0-1, 1-1); use **−0.13** as the optimizer's starting
value and **[−0.20, 0]** as the admissible/grid range. Do not hard-code.

### 3.5 Time-decay half-life

**Two candidate anchors with UNCONFIRMED attribution; the operative half-life is
CV-selected, not imported.** Do **not** present 1096 d as a Ley-confirmed
national-team constant: the ~1096 d (≈ 3 yr) figure and the ~500 d figure both come
from **secondary search summaries** of the Ley et al. weighted-Poisson work and its
women's-WC application, and neither is byte-confirmed against the published table (see
§5 item 4). Treat **both 500 d and ~1096 d as candidate grid anchors with stated
attribution uncertainty**. The half-life `H` is **SELECTED by walk-forward
proper-score cross-validation over a grid** ([~370, ~1825] days), not set to a
constant; the JSON encodes this as
`time_decay_halflife_days = {grid, default: null, selection: "walk-forward
proper-score CV", note: "500/1096 candidate anchors, attribution unconfirmed"}`.

- **Ley, Van de Wiele & Van Eetvelde (2019), "Ranking soccer teams on the basis
  of their current strength," *Statistical Modelling* 19(1):55–73,
  [doi:10.1177/1471082X18817650](https://doi.org/10.1177/1471082X18817650)** (Tier 1).
  Weighted-ML (bivariate/independent Poisson) with time-depreciation weight

  ```
  w_time(x) = (1/2)^(x / H)        x = days since match,  H = half-period (days)
  ```

  i.e. a match `H` days old contributes half the weight of a match today. Their
  selection (by average Rank Probability Score over a grid of half-periods from
  ~half a year to ~six years) on **FIFA national-team matches** is *reported in
  secondary summaries* as a **half-period of ≈ 3 years ≈ 1095.75 days** for
  international teams — **attribution unconfirmed against the published table**, so it
  is a candidate anchor, not a confirmed constant. (The Groll/Ley hybrid-RF WC/EURO
  work — the JQAS 2019 method paper [doi:10.1515/jqas-2018-0060](https://doi.org/10.1515/jqas-2018-0060),
  Tier 1, and its separate WC-2018 companion arXiv:1806.03208 — reuse this
  weighted-Poisson ranking.) A second secondary figure, **~500 days**, appears for
  women's-WC-style shorter windows (attributed to the Ley group's 2019 women's-WC
  forecast) — **also unconfirmed**; it serves as the recency-prioritized lower
  candidate anchor.

- **Dixon & Coles (1997)** original club-level decay: `w = exp(−ξ·t)`, with
  **ξ = 0.0065 per half-week** (their time unit; half-week ≈ 3.5 days), tuned by
  predictive performance, [doi:10.1111/1467-9876.00065](https://doi.org/10.1111/1467-9876.00065)
  (Tier 1). Converting to a daily exponential rate: ξ_day = 0.0065 / 3.5 ≈
  0.001857 /day ⇒ **half-life = ln2 / ξ_day ≈ 373 days (~1.0 year)**. This is the
  club-football anchor; international rosters/strength drift more slowly, hence
  the longer Ley national-team half-period.

**Action:** parameterize decay by **half-life H in days**; do **not** set a scalar
default — `H` is **SELECTED by walk-forward proper-score CV** (out-of-sample RPS /
log-loss) over a grid spanning **[~370, ~1825] days** (Dixon–Coles club ≈ 373 d → ≈ 5 yr
upper). The 500 d and ~1096 d secondary figures are **candidate anchors that bracket
the grid, with attribution unconfirmed**, not the input value. Report the selected H
with its CV curve. Convert to the project's chosen decay form (`(1/2)^(x/H)`
half-period or `exp(−ln2·x/H)` — identical) consistently. JSON:
`time_decay_halflife_days.default = null`.

---

## 4. Licensing / reproducibility summary (per dataset)

| Input | Source | License | Deterministic fetch / pin | Tier |
|---|---|---|---|---|
| Match results | [martj42/international_results](https://github.com/martj42/international_results) `results.csv` | **CC0-1.0** | `raw.githubusercontent.com/martj42/international_results/<COMMIT_SHA>/results.csv`; pin SHA + file SHA-256 in `data/_manifest.json` | 2 |
| Elo ratings | World Football Elo (recompute in-pipeline from results; methodology [Wikipedia](https://en.wikipedia.org/wiki/World_Football_Elo_Ratings)) | derived (recomputed); methodology text Tier 2 | deterministic from results CSV + pinned formula constants (§2.1) | 2 |
| Elo snapshot (current) — **FORECAST-TIME-ONLY** | international-football.net mirror of eloratings.net | site ToS (read-only snapshot) | already captured in [team_ratings_2026.json](../../data/external/team_ratings_2026.json) (as-of 2026-06-11); **live forecast only — never in any historical fit/score**; reconcile vs in-pipeline recompute as a consistency check, log discrepancy | 2 |
| FIFA ranking | FIFA/Coca-Cola Men's World Ranking ([Wikipedia](https://en.wikipedia.org/wiki/FIFA_Men%27s_World_Ranking)) | FIFA data (published ranking) | edition-dated snapshot already captured | 2 |

eloratings.net itself is JS-rendered and not directly WebFetch-pinnable; the
reproducible path is **recompute Elo from the CC0 results CSV** using the pinned
constants in §2.1.

---

## 5. Gaps / could-not-verify (for orchestrator triage)

1. **Rating volatility σ has no peer-reviewed point estimate.** **Primary fix:
   Glicko-2 per-team RD** (fitted, time-varying) — the scalar σ is **dropped** on the
   primary path. The K-factor band σ ≈ 25–60 Elo is a **bound only**, not a value, and
   σ **must not be derived from the K-factor**. If a scalar is unavoidable it must be
   **empirically calibrated** from the RD distribution or out-of-sample
   rating-prediction-error dispersion; the legacy σ = 40 is K-derived and demoted to a
   fallback. JSON `rating_volatility_elo`: primary = Glicko-2 RD; scalar [25, 60] band
   flagged "empirically-calibrated, not K-factor-derived" fallback.

2. **Home-advantage-in-goals for *international* football is not pinned to a
   verbatim peer-reviewed figure.** The Poisson home log-effect prior (~0.25–0.30,
   centred ~0.29) is **Tier-4-anchored** on a *club* (EPL) Dixon–Coles ML fit;
   **Pollard 2008 ([doi:10.2174/1875399X00801010012](https://doi.org/10.2174/1875399X00801010012),
   Tier 1) supports only the *qualitative existence* of home advantage**, not the
   numeric goals-scale prior. The operative number must be **computed from the §1
   dataset** (home/away mean-goal split on `neutral==FALSE`) and that empirical value
   used, not the club prior.

3. **Mean goals per international match** is given as a World Cup-finals benchmark
   (~2.6, Tier 4 aggregators) only. The fitting population is *all recent
   internationals* (friendlies + qualifiers + finals), whose mean differs —
   **compute the windowed mean directly from the dataset**; the literature value
   is a sanity bound, not the input.

4. **Half-life anchors have UNCONFIRMED attribution.** Both the **~1096 d (≈ 3 yr)**
   and the **~500 d** figures were obtained from **secondary search summaries**, not the
   primary table; the source PDFs (arXiv 1705.09575, orbilu) are **not WebFetch-parseable**
   (binary/encoded). The Ley et al. DOI
   ([10.1177/1471082X18817650](https://doi.org/10.1177/1471082X18817650)) is verified, but
   **neither half-life figure is byte-confirmed against the published table.** They are
   **candidate grid anchors only**; the operative `H` is CV-selected (§3.5) over
   [370, 1825] d, with `default = null` in the JSON. Confirm the exact half-period against
   the published table before treating either anchor as more than a grid bracket.

5. **eloratings.net `/about` constants** are transcribed from Wikipedia (Tier 2),
   not the JS-rendered primary page. The formula and K-table are stable and widely
   reproduced; if exact primary-source integers are required, render eloratings.net
   with a JS-capable fetcher.

6. **martj42 update cadence** has no formal SLA (Tier 4 inference from repo
   activity). Pin by commit SHA — do not assume freshness.

# Methodology — Monte Carlo Bracket Simulation

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Scope:** Simulation design that turns per-match outcome models into the
**joint** advancement distribution over teams, from which any 4-team
combination's joint reach-probability is read off. The fixed FIFA 2026 bracket
map is documented separately in
[../research_notes/research_fifa2026-format-bracket_2026-06-15.md](../research_notes/research_fifa2026-format-bracket_2026-06-15.md)
(produced in parallel) and is **referenced, not reproduced** here.

---

## 1. Objective restated

Select the 4-team combination — 2 teams targeted to reach the **Round of 16** and
2 teams targeted to reach the **Quarterfinal** — that maximises the **joint**
probability that all four hit their respective targets simultaneously. The
quantity is a joint event over a correlated tournament, not a product of four
independent marginals (§4).

---

## 2. Inputs

- Per-match score-line model from
  [methodology_match-outcome-models_2026-06-15.md](methodology_match-outcome-models_2026-06-15.md):
  given two teams (and venue/host flag), it returns a distribution over
  (home goals, away goals).
- Calibrated/anchored team strengths (market-anchored per the same document).
- The fixed bracket map (group composition, the R32→R16→QF slot wiring) from the
  research note above.

---

## 3. Simulation pipeline (one replicate)

Each Monte Carlo replicate plays a complete tournament:

1. **Group stage.** For every scheduled group match, draw a score line from the
   match model. Accumulate points (3/1/0). Rank each group by the FIFA tie-break
   ladder (points → goal difference → goals scored → …), which is why a
   **score-line** model is required (§1 of the match-outcome doc). Determine the
   group qualifiers (and, for the 48-team 2026 format, the best third-placed
   teams as specified by the bracket research note).
2. **Round of 32 (R32).** Seed qualifiers into the fixed bracket slots per the
   research note's map. Play each tie; resolve knockout draws by §5.
3. **Round of 16 (R16).** Winners advance per the bracket wiring.
4. **Quarterfinal (QF).** Winners advance; the simulation records reach of QF.

The simulation is carried to QF because that is the deepest round in the
objective. For every replicate *s* and team *t* we record two booleans:
reached-R16 and reached-QF.

---

## 4. Why Monte Carlo: dependence a product-of-marginals misses

A naive estimate would multiply published or model marginal advancement
probabilities. That is wrong because team-advancement events are **dependent**,
and the dependence is structural:

- **Within-group competition for slots.** Only a fixed number of teams advance
  per group. If team A advances, it consumes a slot that team B in the same group
  cannot also take in that scenario. Their advancement events are **negatively
  associated**; the product of marginals ignores this.
- **Same-quadrant mutual exclusivity at QF.** Two teams routed into the same
  bracket quadrant can meet before the quarterfinal; at most one of them can
  occupy that quadrant's QF slot. Asking both to "reach the QF" jointly is, for
  same-quadrant pairs, an event whose probability the product of marginals
  badly over-states.
- **Shared paths / common opponents.** Teams advancing through the same sub-tree
  face correlated opponent draws; a strong team eliminated in one branch changes
  the conditional advancement odds of others in that branch.

Monte Carlo resolves all of this automatically: because each replicate plays one
internally consistent tournament, the **empirical co-occurrence frequency** of
any joint event already embeds every one of these dependencies. No closed-form
dependence model is needed.

**Same-quadrant QF target pairs: structural-zero ONLY for quadrant-invariant
teams.** A team's QF quadrant is fixed only if its R32 slot is fixed. **Group
winners and runners-up** have fixed slots (§2.1 of the bracket research note), so
their quadrant is invariant across replicates. **Third-placed teams do not**: their
R32 slot — hence quadrant — is a function of *which* 8 groups supply the qualifying
thirds (the Annex C combinatorial routing, §3 of the bracket note), so it **varies
across replicates**. Therefore:

- For a candidate targeting **two quadrant-invariant teams** (winners/runners-up)
  in the **same** quadrant, both reaching the QF is **structurally impossible** (at
  most one team per quadrant occupies that quadrant's single QF berth); the
  co-occurrence frequency correctly returns 0, by bracket geometry.
- For a candidate targeting **any third-placed team**, the pair may be same-quadrant
  in some Annex-C scenarios and different-quadrant in others, so its joint-QF
  probability is **genuinely positive-but-small**, NOT a structural zero.

The engine's **structural feasibility pre-check** therefore flags
"structurally constrained (p = 0 exactly)" **only** for pairs that are same-quadrant
under **every** admissible Annex-C realization — i.e. both teams quadrant-invariant.
Such pairs (and only such pairs) are excluded from the argmax. Pairs involving a
third-placed team are **never** screened to zero or excluded; their small joint
probability is **resolved by N** (§6/§7). This separates three cases: structural
zero (exact, invariant-team geometry), scenario-dependent small positive
(third-placed teams), and ordinary statistical near-zero (N-adequacy, §6/§7).

---

## 5. Knockout draw resolution (extra time / penalties)

A knockout tie drawn after 90 minutes must resolve to a single qualifier:

- **Extra time.** Draw additional goals for the 30-minute period from the match
  model rescaled to the extra-time exposure. **This is a STATED ASSUMPTION, not a
  quantity derived from the model.** The default rescale multiplies the 90-minute
  Poisson mean by 30/90 = 1/3, which embeds a **stationary scoring-intensity
  assumption** — that the per-minute goal rate in extra time equals the
  regulation-time per-minute rate. That linear-exposure form is a hand-set
  functional choice; it is not implied by the fitted match model, which only
  pins down the 90-minute means.
  - **Required empirical basis.** Either (a) estimate the extra-time-to-regulation
    scoring-rate **ratio** from historical knockout data (extra-time goals per
    minute ÷ regulation goals per minute, across past World Cup / major-tournament
    knockouts) and use the estimated ratio in place of the flat 1/3, **OR**
    (b) run a sensitivity analysis of the headline joint reach-R16 / reach-QF
    probabilities to the rescale factor over a plausible range, and report that the
    decision (selected combination) is stable to it.
  - `# justify:` placeholder — record the empirical scoring-rate-ratio estimate
    (source dataset, sample of knockout matches, point estimate + CI) or the
    sensitivity-analysis result here before the run is treated as of record. The
    stationary-intensity assumption must not stand unexamined.
- **Penalties.** If still level after extra time, resolve by a penalty shootout.
  The default models the shootout as a **fair coin (p = 0.5)** — **but 0.5 is
  itself an unjustified parameter, not a derived value**, and the claim that
  shootout outcome is unpredictable from open-play strength is an assertion that
  requires support, not a default.
  - **Required empirical basis.** Provide an empirical basis for the shootout
    model: either cite shootout-outcome literature on the (un)predictability of
    shootouts from team strength, or estimate a strength-conditioned conversion /
    win model from historical shootout data. If the fair-coin model is retained,
    it must be **justified** by that evidence (e.g. a finding of negligible
    strength signal), not assumed.
  - **Sensitivity analysis.** Report the sensitivity of the headline joint
    probabilities (and of the selected combination) to the shootout model — e.g.
    fair coin vs a strength-tilted conversion model over a plausible tilt range.
  - `# justify:` 0.5 — anchor for the empirical justification / sensitivity result;
    do not assert null predictability without it.

The extra-time/penalty rescaling and any shootout parameters are tunables and
are subject to the same empirical-selection discipline (data-driven estimate or
documented sensitivity analysis, no hand-set magic numbers) as elsewhere.

---

## 6. The reach matrix and reading off joint probabilities

Across N replicates the simulation materialises a boolean **reach tensor**

    R[s, t, r],   s = 1..N (sims),  t = 1..T (teams),  r ∈ {R16, QF}

R[s,t,r] = 1 iff team *t* reached round *r* in replicate *s*.

For a candidate combination C = ({a₁,a₂} targeted at R16, {b₁,b₂} targeted at QF),
the per-replicate joint indicator is

    J_C[s] = R[s,a₁,R16] · R[s,a₂,R16] · R[s,b₁,QF] · R[s,b₂,QF]

and the estimated joint advancement probability is the **empirical co-occurrence
frequency**

    p̂_C = (1/N) Σ_s J_C[s].

The optimiser maximises p̂_C over admissible combinations. Because every p̂_C is a
mean of the same N simulated tournaments, all combinations are evaluated on a
common sample, which is what makes the dependence-aware comparison valid and what
the selection-bias treatment in
[methodology_uncertainty-and-selection-bias_2026-06-15.md](methodology_uncertainty-and-selection-bias_2026-06-15.md)
relies on.

**Structural feasibility gate and near-zero resolution.** Before the argmax, apply
the structural feasibility pre-check of §4: a combination is reported as
**structurally constrained (p = 0 exactly)** and excluded from the argmax **only**
when its two QF targets are **quadrant-invariant** teams (group winners/runners-up)
in the same quadrant. Combinations involving any **third-placed** target are
**never** excluded — their quadrant varies across Annex-C realizations, so their
joint probability is genuinely small-positive and is resolved by N (below). For
*feasible* combinations whose
true joint probability is genuinely small, confirm **N is large enough to resolve
near-zero joint probabilities**: a count of k successes in N draws has relative
standard error ≈ 1/√k, so resolving a true p of order p₀ to useful precision
requires N·p₀ successes well above 1 (see the N-sizing rule in §2/§7 of the
uncertainty doc). Report the success count k = Σ_s J_C[s] alongside p̂_C so a
near-zero estimate backed by too few successes is not misread as a resolved value.

**Note (target semantics).** "Reach the QF" is taken to include reaching any
deeper round (QF is a lower bound on depth), since a team in the semifinal has
necessarily reached the QF. If the objective is later redefined as "exactly
reach round r," the indicator changes to an equality on elimination round; this
is a definitional choice to be fixed in the pre-registered design.

---

## 7. Determinism, seeding, and reproducibility

- A single RNG seed (logged in the ReproLog per CLAUDE.md) controls the entire
  N-replicate run so the reach tensor is reproducible bit-for-bit.
- Choice of N is **not** arbitrary: it is set so the Monte Carlo standard error of
  p̂ is below the gap between the top candidate combinations. The derivation and
  selection rule live in
  [methodology_uncertainty-and-selection-bias_2026-06-15.md](methodology_uncertainty-and-selection-bias_2026-06-15.md).
- Bracket map, match-model commit hash, anchor-data snapshot, and seed are all
  recorded so the selected combination is fully reconstructable.

---

## References

This document specifies simulation mechanics and inherits its statistical
citations from the linked methodology files:

- Match-outcome model citations (Maher 1982; Dixon & Coles 1997; Karlis &
  Ntzoufras 2003; Hvattum & Arntzen 2010; Groll et al. 2019):
  [methodology_match-outcome-models_2026-06-15.md](methodology_match-outcome-models_2026-06-15.md).
- Market anchoring/de-vig citations (Shin 1993; Clarke et al. 2017;
  Štrumbelj 2014; Wunderlich & Memmert 2018):
  [methodology_market-implied-and-devig_2026-06-15.md](methodology_market-implied-and-devig_2026-06-15.md).
- Monte Carlo error and selection-bias citations:
  [methodology_uncertainty-and-selection-bias_2026-06-15.md](methodology_uncertainty-and-selection-bias_2026-06-15.md).
- Consolidated bibliography:
  [../literature/literature_references_2026-06-15.md](../literature/literature_references_2026-06-15.md).

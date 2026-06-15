# Consolidated Literature References

**Project:** wc2026-advancement-optimizer
**Date:** 2026-06-15
**Purpose:** Single source of truth for every citation used across the
methodology documents. Each entry carries a verified DOI/identifier and an
evidence-tier label per the project's evidence hierarchy
(1 = peer-reviewed literature; 2 = official documentation; 3 = professional
standards; 4 = vetted technical forums). All DOIs/identifiers below were verified
against primary sources (publisher pages and/or CrossRef) on 2026-06-15.

---

## Match-outcome / goal models

1. **Maher, M. J. (1982).** Modelling association football scores. *Statistica
   Neerlandica*, 36(3), 109–118.
   [doi:10.1111/j.1467-9574.1982.tb00782.x](https://doi.org/10.1111/j.1467-9574.1982.tb00782.x)
   — **Tier 1.** Attack/defence/home Poisson decomposition; foundation of the
   goal model.

2. **Dixon, M. J. & Coles, S. G. (1997).** Modelling association football scores
   and inefficiencies in the football betting market. *Journal of the Royal
   Statistical Society: Series C (Applied Statistics)*, 46(2), 265–280.
   [doi:10.1111/1467-9876.00065](https://doi.org/10.1111/1467-9876.00065)
   — **Tier 1.** Low-score dependence correction (τ, ρ) and exponential
   time-decay weighting.

3. **Karlis, D. & Ntzoufras, I. (2003).** Analysis of sports data by using
   bivariate Poisson models. *Journal of the Royal Statistical Society: Series D
   (The Statistician)*, 52(3), 381–393.
   [doi:10.1111/1467-9884.00366](https://doi.org/10.1111/1467-9884.00366)
   — **Tier 1.** Bivariate Poisson with common-component correlation; EM
   estimation; diagonal-inflated draw extension.

4. **Hvattum, L. M. & Arntzen, H. (2010).** Using ELO ratings for match result
   prediction in association football. *International Journal of Forecasting*,
   26(3), 460–470.
   [doi:10.1016/j.ijforecast.2009.10.002](https://doi.org/10.1016/j.ijforecast.2009.10.002)
   — **Tier 1.** Elo-derived covariates in ordered-logit; Elo-logistic
   alternative.

5. **Groll, A., Ley, C., Schauberger, G. & Van Eetvelde, H. (2019).** A hybrid
   random forest to predict soccer matches in international tournaments. *Journal
   of Quantitative Analysis in Sports*, 15(4), 271–287.
   [doi:10.1515/jqas-2018-0060](https://doi.org/10.1515/jqas-2018-0060)
   — **Tier 1.** Random-forest + Poisson-ranking hybrid for World Cup
   forecasting; benchmark/anchor.

---

## Market-implied probabilities and de-vigging

6. **Shin, H. S. (1993).** Measuring the incidence of insider trading in a market
   for state-contingent claims. *The Economic Journal*, 103(420), 1141–1153.
   [doi:10.2307/2234240](https://doi.org/10.2307/2234240)
   — **Tier 1.** Insider-adjusted de-vig generating endogenous
   favourite–longshot bias.

7. **Clarke, S. R., Kovalchik, S. & Ingram, M. (2017).** Adjusting bookmaker's
   odds to allow for overround. *American Journal of Sports Science*, 5(6),
   45–49.
   [doi:10.11648/j.ajss.20170506.12](https://doi.org/10.11648/j.ajss.20170506.12)
   — **Tier 1 (caveat).** Power-method de-vig. Published in a peer-reviewed
   journal, but the venue (Science Publishing Group / *AJSS*) is a small,
   APC-funded outlet of lower standing than the others here; the method itself is
   widely reproduced (e.g. the R `implied` and Python `shin` packages). Treat the
   *method* as Tier 1 (independently reproduced) while noting the venue caveat.

8. **Štrumbelj, E. (2014).** On determining probability forecasts from betting
   odds. *International Journal of Forecasting*, 30(4), 934–943.
   [doi:10.1016/j.ijforecast.2014.02.008](https://doi.org/10.1016/j.ijforecast.2014.02.008)
   — **Tier 1.** Calibration evidence that Shin-de-vigged odds beat
   normalisation/regression.

9. **Wunderlich, F. & Memmert, D. (2018).** The betting odds rating system: using
   soccer forecasts to forecast soccer. *PLOS ONE*, 13(6), e0198668.
   [doi:10.1371/journal.pone.0198668](https://doi.org/10.1371/journal.pone.0198668)
   — **Tier 1.** Odds-based forecasting system; odds as strong forecast input.

---

## Uncertainty, bootstrap, and multiple-testing

10. **Efron, B. & Tibshirani, R. J. (1993).** *An Introduction to the Bootstrap.*
    Chapman & Hall / CRC, New York. ISBN 978-0-412-04231-7.
    [WorldCat](https://search.worldcat.org/isbn/9780412042317)
    — **Tier 1.** Canonical nonparametric bootstrap; percentile/BCa intervals.

11. **White, H. (2000).** A reality check for data snooping. *Econometrica*,
    68(5), 1097–1126.
    [doi:10.1111/1468-0262.00152](https://doi.org/10.1111/1468-0262.00152)
    — **Tier 1.** Family-wise data-snooping test over a set of strategies.

12. **Hansen, P. R. (2005).** A test for superior predictive ability. *Journal of
    Business & Economic Statistics*, 23(4), 365–380.
    [doi:10.1198/073500105000000063](https://doi.org/10.1198/073500105000000063)
    — **Tier 1.** Studentised SPA; project's registered correction over the
    strategy family.

13. **Ledoit, O. & Wolf, M. (2008).** Robust performance hypothesis testing with
    the Sharpe ratio. *Journal of Empirical Finance*, 15(5), 850–859.
    [doi:10.1016/j.jempfin.2008.03.002](https://doi.org/10.1016/j.jempfin.2008.03.002)
    — **Tier 1.** Studentised time-series bootstrap for pairwise strategy
    comparison.

---

## Verification log (2026-06-15)

| Ref | Authors/year/venue | DOI/ID | Verified against |
|---|---|---|---|
| 1 | Maher 1982, Statistica Neerlandica 36(3):109–118 | 10.1111/j.1467-9574.1982.tb00782.x | Wiley Online Library |
| 2 | Dixon & Coles 1997, JRSS-C 46(2):265–280 | 10.1111/1467-9876.00065 | Wiley / Oxford Academic |
| 3 | Karlis & Ntzoufras 2003, JRSS-D 52(3):381–393 | 10.1111/1467-9884.00366 | Wiley Online Library |
| 4 | Hvattum & Arntzen 2010, IJF 26(3):460–470 | 10.1016/j.ijforecast.2009.10.002 | CrossRef + RePEc/ScienceDirect |
| 5 | Groll et al. 2019, JQAS 15(4):271–287 | 10.1515/jqas-2018-0060 | De Gruyter (via RePEc) |
| 6 | Shin 1993, Economic Journal 103(420):1141–1153 | 10.2307/2234240 | CrossRef + Oxford Academic |
| 7 | Clarke, Kovalchik & Ingram 2017, AJSS 5(6):45–49 | 10.11648/j.ajss.20170506.12 | Science Publishing Group |
| 8 | Štrumbelj 2014, IJF 30(4):934–943 | 10.1016/j.ijforecast.2014.02.008 | ScienceDirect + Google Scholar lookup |
| 9 | Wunderlich & Memmert 2018, PLOS ONE 13(6):e0198668 | 10.1371/journal.pone.0198668 | PLOS / PMC |
| 10 | Efron & Tibshirani 1993, Chapman & Hall | ISBN 978-0-412-04231-7 | AbeBooks/Amazon/Taylor & Francis |
| 11 | White 2000, Econometrica 68(5):1097–1126 | 10.1111/1468-0262.00152 | Wiley / Econometric Society |
| 12 | Hansen 2005, JBES 23(4):365–380 | 10.1198/073500105000000063 | Taylor & Francis |
| 13 | Ledoit & Wolf 2008, JEF 15(5):850–859 | 10.1016/j.jempfin.2008.03.002 | ZORA/UZH + Google Scholar lookup |

All thirteen entries confirmed against a primary or publisher source. No
citation in the methodology set is unverified.

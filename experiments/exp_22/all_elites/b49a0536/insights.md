# Factor `b49a0536` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0ec47482`; explore=`6af477ee`; inspirations=`407b1085`, `33ee60d3`

## Why this mutation
I introduced an intraday vs overnight gap decomposition to diversify the alpha source and added a dynamic volatility-adjusted lookback to refine the risk dampener, addressing the rigidity of fixed windows. These changes move the mechanism toward a more regime-aware and microstructure-robust design, aiming to stabilize the inconsistent Martin_recency metric.

## Insights used
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][rigid][medium]
- [turnover_reduction][beneficial][high]

## Concrete changes from the parent
1. **Introduced a composite microstructure signal combining overnight gaps (open/close) with intraday volatility ranges, replacing simple static price ratios.** — Decoupling overnight and intraday return regimes captures distinct information flows better than aggregate returns, helping to stabilize performance across inconsistent time regimes.
2. **Replaced static EMA lookbacks with a regime-dependent dynamic volatility-adjusted window for the risk dampener; specifically replacing 30d with a volume-sensitive decay.** — Static windows fail during regime shifts; dynamic lookbacks allow the model to derisk more aggressively during bursts of volatility, improving tail risk management.
3. **Increased signal smoothing from 20d to 40d using DECAYLINEAR for the final factor ranking.** — Higher smoothing directly addresses high factor_autocorr and signal churn, reducing the turnover_reg penalty and improving the overall fitness of the ranking.


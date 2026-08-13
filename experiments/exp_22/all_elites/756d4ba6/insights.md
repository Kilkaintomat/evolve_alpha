# Factor `756d4ba6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4d17db06`; explore=`ba949d19`; inspirations=`f96c32e8`, `5883c1be`

## Why this mutation
I am introducing a regime-aware component by incorporating USDRUB macro-context to dampen volatility, addressing the fragile Martin ratio seen in past lineage. By synthesizing this macro-tilt with a more robust trend signal (distance to 252-day high) and applying a multiplicative liquidity filter, I expect to improve tail performance and reduce signal staleness.

## Insights used
- The martin_recency (-4.071) is poor, suggesting the factor performance is not consistent across time blocks. Introduce regime-switching logic using exogenous macro variables like USDRUB or RUONIA.
- The 60-day trend_signal is a standard momentum proxy. Replace with a more nuanced path-quality metric like trend R^2 or distance to 252-day high to diversify the style_max_corr.
- The overnight_gap component is currently additive. Test a multiplicative interaction between gap and overnight volume to isolate high-conviction overnight price movements.

## Concrete changes from the parent
1. **Integrated an exogenous macro-regime filter using USDRUB volatility to adaptively scale the factor, specifically applying a dampener calculated from the 20-day rolling vol of log-returns of USDRUB.** — This addresses the inconsistent performance across market regimes (Martin ratio) by reducing factor exposure during periods of high FX volatility, which typically correlates with risk-off sentiment in the MOEX market.
2. **Replaced the standard 60-day momentum sum with a distance-to-high metric (Current Close / 252-day Max Close - 1) to capture path quality and trend exhaustion.** — Standard moving sums are often noisy; distance-to-high provides a cleaner signal of momentum sustainability, which improves style diversification and reduces the likelihood of buying into exhausted trends.
3. **Modified the overnight gap component to a multiplicative interaction: RANK(gap) * RANK(relative_volume_at_open), replacing the previous additive structure.** — Multiplicative interaction forces the signal to only fire on high-conviction gaps supported by abnormal volume, filtering out noise and sharpening the ranking of high-alpha names.


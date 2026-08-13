# Factor `edde2a31` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fbb84f6c`; explore=`76e1a172`; inspirations=`bee5edcc`, `45637f83`

## Why this mutation
The current mechanism suffers from high turnover and noise due to aggressive short-term signal components. By introducing a smoother, volume-weighted regime-sensitive approach and replacing the noisy Amihud metric with a range-based Corwin-Schultz spread, we aim to improve Signal IC stability and reduce turnover regularizer costs.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias][beneficial][medium]
- [mechanism_reinitialization][neutral][low]

## Concrete changes from the parent
1. **Replaced the volatile Amihud liquidity metric with a range-based Corwin-Schultz spread estimator for more stable microstructure friction proxying.** — Amihud is notoriously noisy at daily frequencies; Corwin-Schultz utilizes high/low price data to estimate spreads more robustly, which should improve the signal-to-noise ratio in the cross-sectional ranking.
2. **Implemented a directional macro-regime filter that scales by the sign of the USDRUB trend rather than the absolute rank of its volatility.** — Directional macro conditioning allows the factor to adapt to trend-following opportunities in currency-sensitive Russian equities, leveraging the policy_bias insight to move beyond mere volatility dampening.
3. **Normalized signal components using robust Z-score scaling within a multiplicative framework to prevent outlier dominance.** — Large magnitude outliers in price-pressure signals were causing excessive turnover; scaling by Zscore and volume conviction ensures the final rank is driven by information density rather than extreme price moves.


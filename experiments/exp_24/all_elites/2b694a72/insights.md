# Factor `2b694a72` — how the LLM arrived at it

**Mutation archetype:** Approach Synthesis

**Parents:** exploit=`a5ab777b`; explore=`5b2c6783`; inspirations=`f6b662a2`, `29294563`

## Why this mutation
This model synthesizes a volume-based reversal mechanism with price-volume interaction and volatility normalization to address volatility-driven noise and excessive turnover. By incorporating Parkinson volatility as a filter and using decay-weighted sums, we stabilize the signal and reduce turnover costs while enhancing idiosyncratic return targeting.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Incorporated Parkinson volatility normalization to scale volume-related signals; specifically divided volume-based factors by the high-low range.** — High-volatility days introduce noise into volume-based indicators; normalizing by the Parkinson range (high/low) ensures the factor responds proportionally to price movement rather than just volume spikes, stabilizing cross-sectional ranks.
2. **Transitioned from simple TS_SUM to DECAYLINEAR for windowed aggregates; specifically shifted the 60-bar volume-turnover window to a linear decay profile.** — Standard TS_SUM treats all days in the lookback equally, causing jumps in the signal. DECAYLINEAR places higher weight on recent data, smoothing the signal evolution and improving rank autocorrelation.
3. **Added residualization against market returns; explicitly calculated market beta using REGBETA and subtracted the beta-adjusted market return from individual stock returns.** — Poor beta-neutral performance indicates the signal was previously contaminated by market beta. Residualizing forces the factor to focus on stock-specific anomalies.


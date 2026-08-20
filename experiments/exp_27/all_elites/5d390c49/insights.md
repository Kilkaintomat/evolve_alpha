# Factor `5d390c49` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`d0303cbe`; explore=`cc57651a`; inspirations=`0d26eac4`, `406b48cc`

## Why this mutation
The previous signal suffered from noise domination and excessive smoothing, leading to poor IC and high turnover. I introduced a lead-lag mechanism against lagged market returns and switched to a more responsive, volatility-normalized signal structure to capture idiosyncratic momentum while optimizing for turnover efficiency.

## Insights used
- [strategy_mutation][harmful][high]
- [signal_horizon][beneficial][medium]
- [mechanism_design][beneficial][high]

## Concrete changes from the parent
1. **Implemented a lead-lag signal mechanism using lagged market returns (mkt_ret.shift(1)) to identify cross-sectional idiosyncratic momentum.** — This moves away from raw price-volume correlations that are heavily mined; by conditioning on the market's recent path, the factor captures relative performance that is robust to market-wide volatility regimes.
2. **Replaced the inverse Parkinson-volatility scaling with a volatility-normalized Z-score approach for signal conditioning.** — Inverse scaling (1/(1+vol)) was too sensitive to low-volatility regimes, often leading to signal spikes; normalizing by the rolling standard deviation provides a more consistent, stable signal magnitude.
3. **Reduced the smoothing window from 60-bar EMA to a 20-bar DECAYLINEAR.** — The 60-bar window was masking intraday alpha and contributing to the poor information horizon; a shorter, linearized decay period improves signal responsiveness while maintaining controlled turnover.


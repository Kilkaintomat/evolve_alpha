# Factor `bc28df45` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`e72c392b`; explore=`af7c81a8`; inspirations=`c9852d22`, `e82c018f`

## Why this mutation
The signal was transformed from a saturated momentum benchmark into a microstructure-aware execution pressure factor by replacing price-only momentum with an adj_close-to-vwap execution bias. This methodology reduces style correlation and increases robustness by conditioning on intraday liquidity dispersion and volatility, addressing the high turnover and decay issues identified in the parent programs.

## Insights used
- new_mechanism
- turnover_optimization
- volatility_scaling

## Concrete changes from the parent
1. **Replaced price-level momentum with a VWAP-based execution pressure signal.** — Using the deviation of price (adj_close) from VWAP provides a measure of intraday price pressure (buy/sell imbalance) rather than raw momentum, which helps move away from saturated momentum style anchors.
2. **Implemented volatility conditioning using Parkinson Range and Amihud-style liquidity scaling.** — Integrating intraday H-L range volatility and liquidity-weighted normalization filters out low-signal-quality trades, addresses the high turnover regularizer, and improves the risk-adjusted return (Martin ratio).
3. **Extended EMA smoothing and incorporated a rank-based threshold filter.** — Increasing the smoothing window and introducing rank-based constraints reduces the signal churn (autocorrelation), directly tackling the excessive turnover costs and IC decay issues.


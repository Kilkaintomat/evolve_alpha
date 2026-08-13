# Factor `b494b428` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`2428fc1d`; explore=`2bfbf166`; inspirations=`306d1667`, `1446b8e5`

## Why this mutation
I am introducing a signed VWAP-to-Close deviation to capture directional pressure instead of absolute volatility, and using a 60-day median Amihud liquidity measure to stabilize the signal. This hybrid approach leverages findings from the parent while addressing the high signal turnover through a more robust liquidity filter.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover (32.0) is too high relative to the turnover regularizer. Increasing the EMA period beyond 10 or using a stronger decay filter would reduce turnover and improve fitness.
- [strategy_mutation][beneficial][high]: The VWAP spread (abs) captures volatility but ignores direction. Given the positive b2_net_pnl, exploring signed VWAP deviations (vwap - c) might reveal directional alpha currently lost by the absolute value.
- [strategy_mutation][beneficial][medium]: Liquidity_factor uses a 20-day standard deviation of Amihud. The low rank_ic (0.0109) suggests this measure is noisy. Consider using a 60-day window or median to stabilize the liquidity signal.

## Concrete changes from the parent
1. **Replaced absolute VWAP divergence with a signed price-to-VWAP ratio.** — Absolute values discard directional information. A signed ratio (C/VWAP - 1) captures whether the market is actively pushing price above or below the session average, which is a stronger indicator of buyer or seller pressure.
2. **Used a 60-day rolling median for Amihud liquidity normalization.** — Standard deviation on 20 days is often too sensitive to noise. A 60-day median provides a more robust baseline for liquidity, helping to stabilize the factor's cross-sectional ranking across different market regimes.
3. **Increased the EMA smoothing window from 10 to 40.** — The previous 10-day window was excessively reactive, causing signal turnover of 32.0. Increasing to 40 reduces churn and aligns the signal horizon better with the observed alpha decay.


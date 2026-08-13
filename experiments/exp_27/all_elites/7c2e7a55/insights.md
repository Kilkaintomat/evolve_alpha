# Factor `7c2e7a55` — how the LLM arrived at it

**Mutation archetype:** Exploration

**Parents:** exploit=`6e4b446a`; explore=`3d41a5a0`; inspirations=`731c41a7`, `26c8fbbf`

## Why this mutation
The current alpha suffers from high turnover and noise in the flow signal. I am introducing a more robust, liquidity-weighted microstructure filter by replacing the noisy price-volume correlation with a volume-scaled price-to-VWAP divergence and incorporating an overnight gap signal normalized by a shorter-term Parkinson range, which better reflects intraday microstructure frictions.

## Insights used
- turnover_optimization
- strategy_mutation
- feature_engineering

## Concrete changes from the parent
1. **Replaced the high-churn price-volume correlation with a volume-scaled price-to-VWAP divergence.** — Correlation signals can be noisy and lead to high turnover; scaling price divergence by normalized volume focuses the signal on liquidity-backed price pressure, which is more persistent.
2. **Normalized the overnight gap using a shorter 10-day Parkinson range instead of a 60-day standard deviation.** — Microstructure regimes shift quickly; a shorter lookback for volatility normalization improves responsiveness to current liquidity constraints, helping to capture alpha before it decays.
3. **Increased the DECAYLINEAR smoothing window to 126 bars.** — Extending the decay window directly addresses the excessive turnover reported in the stats, reducing the turnover regularizer penalty and improving overall fitness stability.


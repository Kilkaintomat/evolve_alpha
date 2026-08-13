# Factor `484e9e7d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a19a5c47`; explore=`d1bb097b`; inspirations=`1a3ad880`, `ff89b096`

## Why this mutation
I am introducing a multi-scale volatility-liquidity dampener to replace the static Parkinson filter, which addresses the poor Martin_recency metric. By conditioning the signal on adaptive liquidity shocks and incorporating a regime-mask based on USDRUB rather than market volatility, I balance idiosyncratic alpha capture with the need for better drawdown management in distressed regimes.

## Insights used
- turnover_optimization
- mechanics_shift
- policy_bias

## Concrete changes from the parent
1. **Replaced static Parkinson-vol dampener with a dynamic, multi-scale volatility-liquidity dampener.** — The original filter was too slow to react to regime shifts. By combining Parkinson range volatility with turnover-based liquidity shocks, the factor now penalizes names that exhibit sudden increases in volatility or liquidity risk, thereby improving drawdown management.
2. **Switched from a market-volatility regime mask to a macro-conditioned USDRUB trend mask.** — Market-volatility masks are often pro-cyclical and exacerbate losses during panics. A USDRUB-based trend mask provides a more stable, exogenous signal of macro distress, allowing the model to reduce absolute exposure proactively.
3. **Increased signal persistence using a dual-weighted DECAYLINEAR smoothing mechanism.** — Previous iterations suffered from high turnover and churn. By increasing the effective memory of the signal, we enforce lower turnover (decreasing the regularizer penalty) and align the signal with more durable trend regimes.


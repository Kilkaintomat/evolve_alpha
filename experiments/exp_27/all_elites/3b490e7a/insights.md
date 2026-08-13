# Factor `3b490e7a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`823a1c29`; explore=`5d671900`; inspirations=`19a19c92`, `988014af`

## Why this mutation
The previous mechanism suffered from an overly rigid and slow 60-day EMA, which caused significant lag and diluted the alpha signal. I am introducing a more responsive 20-day adaptive smoothing and adding a relative volume metric to prioritize liquid names, aiming to improve signal sensitivity while maintaining stability.

## Insights used
- [strategy_mutation][harmful][high]: The 60-day EMA produces excessive autocorrelation (0.982) and low IC decay (1.0). High churn (17.9x) indicates the signal is too noisy. Reduce EMA window to 20-30 days to improve responsiveness.
- [parameter_tuning][beneficial][high]: The negative rank IC (-0.01) suggests the current ranking is inverted relative to the target alpha. Try reversing the final signal sign (e.g., -ZSCORE(RANK(smoothed))).
- [new_mechanism][beneficial][high]: Introduce a relative volume metric: compare current volume to the rolling 20-day mean (volume/TS_MEAN(volume, 20)) to capture abnormal activity as a lead indicator for liquidity shocks.

## Concrete changes from the parent
1. **Reduced smoothing window from 60 to 20 days and applied a sign-reversal to the final factor.** — High churn and low IC stability indicated that the 60-day EMA was excessively dampening the signal. A 20-day EMA balances responsiveness with stability, while the sign reversal addresses the negative Rank IC observed in historical performance.
2. **Integrated a relative volume filter by scaling the liquidity proxy by the ratio of current volume to its 20-day mean.** — This mechanism captures abnormal liquidity shocks which are strong lead indicators for price movement. It prevents the model from trading in illiquid, noisy regimes where microstructure alpha is less reliable.


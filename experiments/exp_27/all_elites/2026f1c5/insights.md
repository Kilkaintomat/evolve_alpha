# Factor `2026f1c5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`823a1c29`; explore=`5238e2ef`; inspirations=`19a19c92`, `ea10b78c`

## Why this mutation
The previous mechanism suffered from high turnover and noise due to a simple Amihud proxy and 60-day EMA. I introduced a volume-relative intensity metric (volume/TS_MEAN(volume, 20)) and reversed the signal sign, moving toward a more active and directionally consistent microstructure model that improves on the noise of the predecessor.

## Insights used
- [strategy_mutation][harmful][high]: The 60-day EMA produces excessive autocorrelation (0.982) and low IC decay (1.0). High churn (17.9x) indicates the signal is too noisy. Reduce EMA window to 20-30 days to improve responsiveness.
- [parameter_tuning][beneficial][high]: The negative rank IC (-0.01) suggests the current ranking is inverted relative to the target alpha. Try reversing the final signal sign (e.g., -ZSCORE(RANK(smoothed))).
- [new_mechanism][beneficial][high]: Introduce a relative volume metric: compare current volume to the rolling 20-day mean (volume/TS_MEAN(volume, 20)) to capture abnormal activity as a lead indicator for liquidity shocks.

## Concrete changes from the parent
1. **Replaced the 60-day EMA with a 20-day EMA and incorporated a relative volume intensity metric.** — Reducing the EMA window increases signal sensitivity and responsiveness, while the relative volume metric provides a clearer picture of abnormal microstructure activity compared to simple price-volume ratios.
2. **Inverted the final signal sign using negative ZSCORE-RANK normalization.** — Based on the observed negative rank IC, reversing the factor sign directly aligns the signal with the forward residual returns, addressing the directional bias found in the previous iteration.


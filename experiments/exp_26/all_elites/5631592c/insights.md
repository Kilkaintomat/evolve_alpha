# Factor `5631592c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`07a3beba`; explore=`8dbbbebb`; inspirations=`5b023ca6`, `5da6211e`

## Why this mutation
I am combining the liquidity-volatility interaction from Parent 1 with a volatility-adjusted microstructure range to reduce the high style correlation and excessive churn identified in Parent 2. By incorporating a non-linear volume-price interaction and lengthening the smoothing, I expect to lower turnover costs while maintaining the alpha-generating properties of the price-volume interplay.

## Insights used
- The signal integrates momentum and turnover, but the turnover regularizer is high (27.0). Reduce signal churn by increasing the EMA window from 40 to 120 to improve fitness by lowering turnover costs.
- Incorporate intraday range using (high - low) / close to proxy microstructure noise, as existing momentum/gap signals are overly style-correlated (style_max_corr 0.477).
- The abnormal_vol factor (ZSCORE of turnover ratio) is currently linear. Apply a non-linear transform like SIGNEDPOWER(abnormal_vol, 2) to increase the weight of high-conviction liquidity spikes.

## Concrete changes from the parent
1. **Increased EMA smoothing window to 120 days and applied SIGNEDPOWER to volume-liquidity components.** — Increasing the EMA window significantly reduces signal churn and turnover costs, addressing the high turnover penalty. Applying SIGNEDPOWER to liquidity spikes highlights high-conviction events, improving signal discriminative power.
2. **Added volatility-adjusted intraday range to the signal composition.** — Standard momentum is style-crowded; incorporating the high-low range provides a proxy for microstructure noise and volatility, helping to decorrelate the factor from standard price-only momentum signals.


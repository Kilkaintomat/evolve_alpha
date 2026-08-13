# Factor `69631fbd` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`94ef4e31`; explore=`4f5bab79`; inspirations=`36fa4cd4`, `6c31edb1`

## Why this mutation
This mutation preserves the high-ICIR residual momentum core while diversifying the signal with an overnight gap component and dynamic volatility-regime conditioning. By introducing the gap return and replacing the static Parkinson scaling with a relative volatility ratio, we directly address the Martin ratio and drawdown issues observed in the lineage.

## Insights used
- Overnight vs. Intraday decomposition is absent. Adding the gap return (Open/Close_prev) as a separate alpha leg would provide an orthogonal information source to the VWAP divergence signal.
- Factor autocorrelation is very high (0.996), indicating a slow-moving signal that incurs low turnover but potentially misses short-term alpha. Reducing the 60-day EMA window can improve agility.
- The Martin ratio is negative (-3.162), suggesting the current signal delivery is inconsistent across periods. Replace the linear ZSCORE combination with a weighted average favoring the most stable component (res_ret).

## Concrete changes from the parent
1. **Introduced an orthogonal overnight gap component (Open/Close_prev) as a new alpha leg.** — Adding information about overnight price discovery decorrelates the signal from purely intraday VWAP pressure, providing a stronger, multi-source alpha foundation.
2. **Reduced EMA smoothing window from 60 to 30 and increased sensitivity of the residual return component in the final sum.** — Decreasing the smoothing window increases signal agility to better capture short-term alpha, while re-weighting towards res_ret improves signal stability and consistency, addressing the poor Martin ratio.
3. **Replaced static volatility scaling with a ratio-based approach using 5-day / 60-day Parkinson range volatility.** — Using a dynamic ratio instead of a static denominator conditions the signal on current volatility regimes, allowing the model to suppress noise during periods of market instability.


# Factor `ca8c4f17` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2637fe20`; explore=`ae30a5f4`; inspirations=`900f0de6`, `e226bb7c`

## Why this mutation
The factor is currently too sluggish (high autocorrelation) and styles-crowded. I am introducing a fast mean-reversion component (5-day reversal) to counter the slow 60-day trend, and replacing the noisy Amihud proxy with a rank-based volume-price interplay to improve signal quality.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is extremely high at 0.994, indicating excessive smoothing. Reduce the EMA window from 40 to 10-15 to increase signal responsiveness and improve rank_ic.
- [turnover_optimization][beneficial][low]: The ranking uses a linear combination of three ranked signals. Replace with a Z-scored weighted sum to allow for signal variance differences and potentially improve the RankICIR.
- [strategy_mutation][harmful][medium]: The 20-day momentum window is standard and saturated. Shift to a 60-day or 90-day window combined with a 5-day reversal term to capture both slow trend and fast mean-reversion.

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 40 to 12 bars to increase signal responsiveness to recent return shifts.** — High autocorrelation (0.994) indicates the signal is too sluggish; a shorter EMA window allows the factor to capture alpha decay more effectively, improving RankIC.
2. **Integrated a 5-day reversal component alongside the 60-day IMAX trend signal to capture both mean reversion and trend persistence.** — Combining signals with different time horizons diversifies the alpha source and helps break the correlation with pure momentum strategies.
3. **Replaced linear RANK summation with Z-scored weighted components.** — Z-scoring preserves the magnitude of signal strength differences between assets, which allows the model to distinguish between high-conviction and low-conviction signals more effectively than purely ordinal ranking.


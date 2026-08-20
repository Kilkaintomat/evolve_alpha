# Factor `6c171880` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`5b023ca6`; explore=`908c3363`; inspirations=`d72c9034`, `07a3beba`

## Why this mutation
The factor leverages the price-pressure and volume-weighted return mechanisms from the second parent while introducing a Parkinson volatility-scaling filter to address noise and stabilize signal quality. By replacing simple ZSCORE with cross-sectional RANK and increasing the smoothing horizon, the factor reduces turnover and exposure to outliers, addressing the high turnover and inconsistency identified in the metrics.

## Insights used
- turnover_optimization
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a volatility-scaling mechanism using Parkinson range-based volatility, normalizing price pressure.** — Parkinson volatility (high/low range) provides a robust measure of intraday volatility independent of volume; scaling the pressure signal by this metric filters out noise-driven pressure spikes, improving signal precision.
2. **Replaced ZSCORE with cross-sectional RANK for all alpha components.** — RANK is inherently resistant to outliers, which helps keep the cross-sectional ranking stable and reduces the impact of extreme price movements on the overall portfolio, enhancing the Martin ratio of the resulting strategy.
3. **Increased EMA window to 25 and introduced a DECAYLINEAR transition for smoothing.** — The previous 10-bar EMA was too responsive given the high turnover penalty; a larger window combined with linear decay provides a more persistent signal, reducing transaction costs and improving the turnover regularizer axis.


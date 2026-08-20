# Factor `90756a0f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`775c3483`; explore=`d75ecbe2`; inspirations=`6788978b`, `1d5052f5`

## Why this mutation
The current mechanism relies on high-turnover microstructure pressure signals that suffer from high regularizer costs. I am introducing a longer-window smoothing (40-day) and a Parkinson range volatility adjustment to dampen noise, which stabilizes the factor ranking and reduces churn.

## Insights used
- strategy_mutation
- turnover_reduction
- mechanism_change

## Concrete changes from the parent
1. **Introduce Parkinson range volatility normalization to the microstructure pressure.** — Dividing the price-VWAP deviation by the Parkinson volatility (ratio of High/Low) normalizes the signal against intraday noise, ensuring that the alpha is derived from meaningful price movement rather than volatility spikes.
2. **Extend smoothing window from 10 to 40 bars using TS_MEAN.** — The current 10-bar window is too reactive, leading to excessive turnover. By increasing the memory to 40 bars, we stabilize the ranking, reduce the turnover regularizer, and improve the signal's persistence.
3. **Replace absolute dampening with ZSCORE-based clipping.** — Replacing aggressive log-dampening with standard ZSCORE normalization makes the signal behavior more predictable across the cross-section, reducing the impact of extreme outliers.


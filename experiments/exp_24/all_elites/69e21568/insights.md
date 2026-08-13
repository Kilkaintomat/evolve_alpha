# Factor `69e21568` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6ec6ba8e`; explore=`921a1e7b`; inspirations=`82651b54`, `e601c2ed`

## Why this mutation
The current alpha suffers from high turnover and inconsistent tail performance. By introducing a volatility-normalized regime filter, replacing static rank components with Z-score normalized microstructure signals, and implementing a 252-day high distance penalty, we aim to improve both the Martin recency and signal responsiveness.

## Insights used
- turnover_optimization
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Normalized Corwin-Schultz spread and abnormal turnover components using cross-sectional Z-score to mitigate outlier influence.** — Raw rank signals can be dominated by extreme absolute values; Z-score normalization ensures that the cross-sectional distribution is balanced, preventing a few outlier stocks from skewing the ranking.
2. **Introduced a falling-knife penalty by incorporating distance to the 252-day high into the raw signal.** — Stocks in long-term downtrends (approaching their 52-week low) often exhibit poor risk-adjusted returns; penalizing these improves tail consistency (Martin recency) by avoiding 'value traps'.
3. **Replaced the tanh-based regime filter with a volatility-weighted transition based on market-wide Parkinson volatility.** — Static tanh filters can be too binary and potentially trigger on noise; scaling participation based on market volatility baseline provides a smoother, more adaptive entry/exit mechanism.


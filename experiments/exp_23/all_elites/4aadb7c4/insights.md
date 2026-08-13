# Factor `4aadb7c4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b88f83eb`; explore=`2bee9ca4`; inspirations=`ef50d377`, `f45918e1`

## Why this mutation
I addressed high turnover by introducing a multi-scale smoothing mechanism (EMA + DECAYLINEAR) and added an overnight gap component to capture structural alpha, addressing the volatility-related Martin ratio degradation.

## Insights used
- turnover_reduction
- new_mechanism
- performance_gap

## Concrete changes from the parent
1. **Integrated an overnight gap component (Log(Open/Close_prev)) to capture structural gaps instead of continuous returns.** — Overnight gaps are often influenced by institutional overnight order flow, providing a signal source independent of intraday microstructure noise, potentially improving the information ratio.
2. **Replaced the high-turnover micro signal with a dampened, multi-scale smoothed signal structure.** — Combining 21-day EMA (fast) and 120-day DECAYLINEAR (slow) creates a more stable signal that respects current market trends while filtering out noise, directly addressing the signal turnover penalty.
3. **Applied Parkinson-range volatility scaling to the final alpha structure.** — Scaling by volatility ensures that the factor is not disproportionately influenced by high-volatility regimes, which is critical for improving the Martin ratio and reducing drawdown.


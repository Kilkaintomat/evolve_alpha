# Factor `5b11679a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8ac842dd`; explore=`e2237077`; inspirations=`b965ddc5`, `a1a33ab7`

## Why this mutation
I am combining the structural regime filtering from the parent with the idiosyncratic residual return approach from successful lineage to optimize for both alpha quality and turnover efficiency. By introducing a rank-based log transformation for turnover and switching to EMA-based volatility dampening, I expect to improve tail risk control while reducing signal churn.

## Insights used
- The signal decay horizon (360) is too long, causing excessive signal blur and low rank autocorrelation (0.886). Reduce DECAYLINEAR window to 120-180 bars to improve signal reactivity.
- Abnormal turnover is currently used as a raw multiplier. Evidence shows this inflates signal turnover (30.4). Use a rank-based log transformation of abnormal turnover to stabilize weights.
- The Parkinson volatility normalizer uses a simple rolling mean. Evidence from martin_recency (-3.436) suggests poor tail risk control. Switch to an exponential decay (EMA) for Parkinson vol dampening.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 360 to 150 bars to improve signal reactivity to recent market changes.** — High decay windows smooth out valuable short-term information; reducing the window improves the signal's ability to react to current regime shifts, directly addressing the low rank autocorrelation observed in the parent.
2. **Applied a rank-based log transformation to abnormal turnover instead of using raw ratios.** — Raw abnormal turnover ratios can be skewed by outliers in low-volume stocks. Ranking them log-linearly stabilizes the cross-sectional distribution and reduces the noise-induced turnover penalty.
3. **Replaced simple rolling Parkinson volatility normalization with an EMA-based approach for dampening.** — Rolling means are sensitive to the inclusion/exclusion of past observation windows, causing step-function volatility adjustments. EMA-based dampening provides a smoother, more responsive tail-risk control mechanism that better matches the recency-weighted fitness metric.


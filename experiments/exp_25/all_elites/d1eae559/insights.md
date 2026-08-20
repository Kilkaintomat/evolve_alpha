# Factor `d1eae559` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`3e66429d`; explore=`8dba630d`; inspirations=`7c38b3b4`, `41f7ca9f`

## Why this mutation
This evolution combines exploration of a new liquidity-drainage metric with exploitation of the existing Parkinson-range framework to improve signal responsiveness. By shortening the excessive 180-bar smoothing window and weighting the sub-components, we aim to recover lost RankIC and Sharpe while maintaining controlled turnover.

## Insights used
- The signal is too slow (factor_autocorr_raw=0.998). Reducing the 180-bar DECAYLINEAR smoothing window will improve responsiveness to regime shifts and boost RankICIR, as the signal currently lags behind information decay.
- The unweighted sum of RANK(pressure) + RANK(conviction) + RANK(macro_tilt) + RANK(gap) treats all sub-signals as equal. Use weights (e.g., 0.4, 0.2, 0.2, 0.2) to prioritize more predictive signals like gap and pressure.
- The Parkinson-based pressure signal is currently normalized by mean range. Testing a volume-weighted average price difference (vwap - c) directly against volume-shock might provide a cleaner liquidity-drainage metric.

## Concrete changes from the parent
1. **Shortened the DECAYLINEAR smoothing window from 180 to 90 bars and introduced weighted sum aggregation for sub-signals.** — Reducing the smoothing window directly addresses the excessive signal lag detected in the autocorrelation analysis (0.998), while weighted summation (0.4/0.2/0.2/0.2) forces the factor to emphasize the most predictive components (pressure and gap) over less reliable macro-tilts.
2. **Replaced Parkinson-range normalization with a more direct Volume-Weighted Average Price divergence metric.** — Simplified the microstructure pressure component to (vwap - close) / close, which provides a cleaner proxy for liquidity drainage and intraday exhaustion compared to the more volatile Parkinson range-based normalization.


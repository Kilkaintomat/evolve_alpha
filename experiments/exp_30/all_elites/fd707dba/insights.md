# Factor `fd707dba` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`ebbd9cde`; explore=`2ac23c54`; inspirations=`62137944`, `9160d41e`

## Why this mutation
The signal turnover was excessively high (591.9), largely due to the 60-bar EMA reversion. By replacing the EMA with a non-linear volume-conditioned overnight gap signal and using a long-horizon DECAYLINEAR smoothing (150 bars), we stabilize the ranking, reduce transaction costs, and incorporate a structural intraday microstructure anomaly.

## Insights used
- The signal turnover (230.8) is excessive, severely penalizing fitness. Reduce the smoothing window or switch to an adaptive decaying weight to lower churn while maintaining signal persistence.
- Current residual momentum/reversion is a saturated style. Introduce a PRICE-VOLUME mechanism like volume-weighted price deviation (close/vwap) to capture microstructure inefficiencies instead of pure return reversals.
- Expand beyond the opening gap mechanism by incorporating intraday session momentum (e.g., last-hour vs first-hour returns) to capture structural intraday persistent patterns that survive the overnight period.

## Concrete changes from the parent
1. **Replaced the high-turnover 60-bar EMA with a non-linear volume-conditioned gap signal combined with a 150-bar DECAYLINEAR smoother.** — High turnover (591.9) was the primary fitness killer; increasing the smoothing horizon to 150 bars significantly reduces churn while preserving the signal's information decay.
2. **Incorporated a microstructure-based price-volume divergence feature (close/vwap).** — Pure return-based reversal is a saturated style. Adding microstructure metrics like close/vwap divergence provides independent alpha that captures liquidity-sensitive mispricing.


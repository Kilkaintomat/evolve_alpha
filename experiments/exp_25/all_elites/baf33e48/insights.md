# Factor `baf33e48` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a666c137`; explore=`cd4c1b68`; inspirations=`975c4f25`, `d59bed17`

## Why this mutation
The current factor suffers from excessive persistence and suboptimal liquidity dampening. This mutation replaces the static correlation-based macro-sensitivity with a more responsive volume-price interaction mechanism and replaces the overly-simple liquidity dampener with a robust, ZSCORE-standardized microstructure penalty to stabilize the book against turnover noise.

## Insights used
- The factor has excessive persistence (autocorr 0.997). The current DECAYLINEAR(60) is too slow. Reduce the decay window to 5-10 bars to capture short-term microstructure shifts and improve turnover efficiency.
- Amihud-inspired illiquidity (h-l)/value is highly noisy. Standardize this metric across the cross-section using ZSCORE before ranking to prevent outliers from dominating the weight allocation.
- Incorporate volume-price correlation (CORR(v, ret, 20)) as a new mechanism. High positive correlation often precedes exhaustion in momentum, providing a signal edge distinct from current momentum.

## Concrete changes from the parent
1. **Replaced the static correlation-based macro-sensitivity with a dynamic volume-price correlation signal.** — Correlation between volume and returns often signals trend exhaustion or institutional accumulation; this provides a more localized, signal-specific edge compared to macro-market correlation.
2. **Standardized the Amihud illiquidity proxy using ZSCORE to prevent outliers from dominating signal weights.** — Illiquidity metrics are often prone to extreme outliers in low-value stocks; ZSCORE normalization ensures these outliers contribute to the rank-based signal without causing disproportionate weight shifts in the long-only book.
3. **Reduced the smoothing decay window from 60 to 10 bars.** — High autocorrelation (0.997) suggests the signal is barely moving; shortening the decay window allows the factor to capture transient microstructure shifts, reducing the lag between signal generation and execution.


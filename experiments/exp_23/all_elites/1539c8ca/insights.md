# Factor `1539c8ca` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7f0cba76`; explore=`8d12d200`; inspirations=`7103582c`, `2428fc1d`

## Why this mutation
I am stabilizing the high-turnover microstructure signal by increasing the EMA smoothing window and replacing the volatile turnover-ratio normalization with a rank-based liquidity metric. I have also added a cross-sectional ZSCORE after the trend-component integration to improve signal distribution consistency and further decouple the mechanism from style-clones.

## Insights used
- turnover_optimization
- mechanism_design
- threshold_tuning

## Concrete changes from the parent
1. **Increased EMA window for smoothing from 10 to 45 bars to improve signal stability.** — High annual signal turnover (93.7) was significantly eroding the fitness score; longer smoothing reduces churn and improves the turnover regularizer.
2. **Replaced turnover-ratio normalization with a rank-based liquidity proxy.** — Replacing noisy volume ratios with rank-transformed volume improves robustness against microstructure outliers and reduces style-correlation.
3. **Applied ZSCORE normalization on the final integrated signal.** — Cross-sectional standardization ensures the signal is well-behaved for the long-only book, preventing extreme outliers from skewing rank-based positions.


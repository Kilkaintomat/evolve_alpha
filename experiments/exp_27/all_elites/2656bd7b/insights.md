# Factor `2656bd7b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b29e68d`; explore=`e4ce2a54`; inspirations=`19fc8e7b`, `309389b7`

## Why this mutation
I am refining the microstructure-driven signal by replacing the rigid rank-multiplication with a more dynamic, volatility-adjusted interaction of volume-price flow and cross-sectional liquidity. This addresses the high signal turnover and poor RankIC observed in the parents while maintaining the successful microstructure focus.

## Insights used
- The signal decay horizon is too low (ic_decay_horizon_raw=1.0). The 60-bar DECAYLINEAR is likely masking short-term alpha signals. Reduce the decay window to capture microstructure persistence more effectively.
- Signal turnover is excessive (signal_turnover_ann=37.4). The current mechanism relies heavily on high-frequency price patterns that induce churn. Shorten the look-back of the volume intensity filter to reduce turnover.
- The factor ignores volatility dynamics. Introduce a parkinson range-vol (high/low) normalization to weight the price_pressure component by current volatility, potentially improving the Sharpe ratio.

## Concrete changes from the parent
1. **Introduce a Parkinson range-based volatility normalization to weight the microstructure flow metrics.** — This scales the signal intensity by the current volatility regime, allowing the alpha to be more pronounced during stable periods and dampened during volatile micro-regimes where signal-to-noise is poor.
2. **Adopt a shorter, adaptive 15-bar decay for signals.** — Shortening the decay window from 60 to 15 bars directly improves the information horizon and responsiveness to short-term microstructure alpha, which was previously suppressed by over-smoothing.
3. **Implement a volume-price pressure metric using TS_CORR.** — Using a dynamic correlation between price changes and volume as an intensity weight provides a more robust, non-arbitrary way to filter for meaningful institutional flow compared to static scalar multipliers.


# Factor `dcc0e3f4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9356c710`; explore=`a53577e8`; inspirations=`8245d43b`, `7456990f`

## Why this mutation
This mutation preserves the macro-conditioned regime-awareness structure (USDRUB delta) while swapping the unstable turnover-based normalization for a more robust Parkinson-range volatility divisor. It further stabilizes the signal by extending the DECAYLINEAR window, addressing the high signal turnover identified in the lineage.

## Insights used
- Turnover regularizer is high (signal_turnover_ann=40.4). Reduce reliance on noisy turnover_ratio by using a more stable liquidity proxy like the 60-bar median turnover to improve the turnover_reg penalty.
- Incorporate Parkinson range volatility (high/low) as a divisor instead of just volume. This adds structural information about intraday price discovery
- Increase the decay window to 20-30 bars to align with the 0.942 rank autocorrelation and stabilize the long-only book.

## Concrete changes from the parent
1. **Replaced the volatile 'turnover_ratio' normalizing factor with a Parkinson range (High/Low) volatility measure to scale signals by intraday price discovery stability.** — Parkinson range offers a more structurally sound volatility proxy that is less prone to the data noise and liquidity outliers associated with simple turnover ratios, improving the risk-adjusted stability of the ranking.
2. **Increased the DECAYLINEAR smoothing window from 12 bars to 30 bars.** — Expanding the smoothing window aligns the signal persistence with the observed rank autocorrelation (0.942), significantly reducing churn and lowering the turnover penalty.


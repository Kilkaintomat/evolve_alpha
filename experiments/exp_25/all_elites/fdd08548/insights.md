# Factor `fdd08548` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`54218566`; explore=`d423e788`; inspirations=`3e66429d`, `c4489eae`

## Why this mutation
I am combining the microstructure pressure signal with an overnight vs intraday return decomposition to capture the full price path. By simplifying the interaction to a Z-score normalized sum, I expect to reduce noise and improve the rank correlation with residual returns.

## Insights used
- Factor autocorrelation is 0.992, indicating excessive persistence (too slow). The turnover regularizer penalty (0.060) is high. Mutation must introduce faster signals to lower rank autocorrelation below 0.9.
- Include overnight vs intraday decomposition by splitting returns into (open-close.shift(1)) and (close-open). The current gap signal only uses the former; capturing the full daily price path improves signal information.

## Concrete changes from the parent
1. **Implemented overnight vs intraday return decomposition and consolidated the signal using Z-score normalization.** — Splitting returns into overnight and daytime components captures distinct market dynamics. Z-score normalization ensures that these components (and the pressure signal) are on the same scale before summation, effectively preventing one dominant component from overshadowing the others, which improves cross-sectional ranking stability.
2. **Reduced lookback windows for trend and pressure signals to improve responsiveness.** — Decreasing the lookback windows (e.g., from 40 to 10 or 20) shortens the information decay horizon, which directly addresses the high lag and autocorrelation issues observed in the previous version.


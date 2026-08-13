# Factor `0c54a863` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5539680`; explore=`a440d1a6`; inspirations=`c3c763fd`, `d2ba342c`

## Why this mutation
The current alpha exhibits high autocorrelation and low turnover, limiting its responsiveness. I introduced a cross-sectional rank of the gap-intraday spread and used a more responsive 20-day beta window to improve signal adaptivity while preserving the effective microstructure pressure mechanism.

## Insights used
- Factor autocorrelation (0.995) is extremely high, indicating excessive signal stability and low turnover.
- The gap_signal (gap - intraday) is a strong anomaly.
- Testing a shorter 20-day beta window may capture more accurate stock-specific residual returns in volatile regimes.

## Concrete changes from the parent
1. **Replaced raw overnight-intraday gap values with cross-sectional ranks to prevent signal dominance by outliers.** — Ranking the gap signal normalizes its cross-sectional distribution, preventing extreme values from destabilizing the combined factor weightings.
2. **Shortened the REGBETA lookback window from 60 to 20 days and optimized signal smoothing decay.** — A shorter beta window allows the alpha generation process to adapt to rapid market regime shifts, addressing the high signal autocorrelation observed.


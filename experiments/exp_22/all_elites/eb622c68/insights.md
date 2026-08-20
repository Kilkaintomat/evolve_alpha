# Factor `eb622c68` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ab439848`; explore=`286e54e2`; inspirations=`92c58a5c`, `963d7276`

## Why this mutation
The current signal suffers from high turnover and noise-driven performance. I am integrating a regime-aware volatility-adjusted momentum signal (with USDRUB macro-conditioning) while replacing the noisy VWAP pressure with a more robust, liquidity-filtered microstructure anomaly to improve consistency.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (109.5) and poor recency performance (martin_recency: -5.03) suggest the signal is too noisy. Increase the smoothing decay (e.g., from 5 to 20) to suppress high-frequency noise.
- [strategy_mutation][beneficial][medium]: Introduce a 'calendar effect' mechanism. Sector-specific momentum or seasonal dividend signals could differentiate this factor from the crowded momentum/reversal space (style_max_corr 0.477).
- [strategy_mutation][beneficial][medium]: Introduce an Amihud illiquidity factor as a conditional volume filter.

## Concrete changes from the parent
1. **Increased signal smoothing by extending the DECAYLINEAR decay window from 5 to 60 bars.** — High turnover metrics and poor recency performance in recent iterations suggested the signal was overly sensitive to daily noise; increasing the window stabilizes the rank order and reduces the turnover penalty.
2. **Introduced a macro-regime filter based on USDRUB 20-day returns to condition the trend signal.** — Integrating macro-context allows the model to differentiate between regime-supported trends and transitory noise, reducing style crowding and improving cross-sectional IC stability.
3. **Replaced simple VWAP pressure with a normalized Amihud illiquidity shock, volume-filtered.** — Standard pressure metrics were noisy; an Amihud-based liquidity measure captures microstructure frictions more consistently, acting as a robust anomaly that persists across different market phases.


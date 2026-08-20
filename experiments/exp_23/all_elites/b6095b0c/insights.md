# Factor `b6095b0c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`5e1c0d69`; explore=`0f78026e`; inspirations=`30496885`, `d147b395`

## Why this mutation
I am introducing a refined microstructure signal by combining overnight gap behavior with intraday price-VWAP deviations, while simultaneously improving signal stability via a shorter decay window and explicit volatility scaling. This addresses the high autocorrelation and poor risk-adjusted returns observed in the latest generation while maintaining a distinct, low-correlation style profile.

## Insights used
- High factor_autocorr_raw (0.991) indicates an extremely slow signal, forcing high turnover penalties. Replace the 120-day DECAYLINEAR with a shorter horizon (e.g., 20-60) to increase signal responsiveness and reduce autocorrelation lag.
- The signal turnover (22.1) is high relative to the desired slow-regime target (~10). Reducing the persistence of the raw_signal will decrease the turnover_reg penalty and improve the net fitness.
- The gap definition (o/c.shift(1)-1) uses raw prices. Consider using adjusted prices to ensure the gap reflects actual returns, avoiding discontinuities from dividends or splits that might create spurious signals.

## Concrete changes from the parent
1. **Shortened the signal smoothing horizon from 120 days to 45 days using DECAYLINEAR.** — High autocorrelation (0.991) identified in parent programs indicated that the signal was too stagnant. A 45-day window provides a balanced compromise between responsiveness to new information and low turnover costs.
2. **Switched raw price gaps to adjusted price gaps.** — Using raw prices for gap calculation is vulnerable to dividend/split discontinuities, which act as noise. Adjusted prices clean these signals, ensuring they reflect actual return performance.
3. **Integrated 60-day volatility scaling of the combined microstructure signal.** — Scaling by rolling volatility normalizes the factor across different regimes, preventing volatile assets from dominating the cross-section and improving the stability of the long-only book.


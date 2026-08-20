# Factor `14332e50` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c78d2b6c`; explore=`fcc75cf5`; inspirations=`78d5b328`, `558fb34b`

## Why this mutation
I am introducing a volatility-normalized reversal signal that uses Parkinson range to better capture microstructure risk, replacing the rigid close-open gap. By synchronizing all lookback windows to 21 days (a trading month) and applying a rank-based liquidity filter, I am addressing the signal noise and coverage issues while maintaining stability.

## Insights used
- The signal has high persistence (autocorr 0.972) but high turnover (43.4). The EMA(10) is too slow for the fast components, creating a mismatch. Reduce EMA window or use a faster decay.
- The oscillator uses a 30-day window, while volatility uses 20 days. These disjoint lookbacks likely create noise in the denominator. Synchronize window parameters to 21 or 22 (trading month).
- The factor relies on raw price oscillation. Introduce Parkinson range (high-low) or intraday gap volatility to capture microstructure risk, replacing the simple close-open gap to improve signal robustness.

## Concrete changes from the parent
1. **Synchronize all rolling window lookbacks to 21 days to align signal components with a standard trading month.** — Disjoint lookbacks create phase mismatches in the signal; synchronizing them improves the signal-to-noise ratio and reduces erratic behavior in the combined factor.
2. **Replace simple price-based gaps with a Parkinson-range volatility component for microstructure risk assessment.** — Parkinson range (high/low) provides a more robust estimate of daily volatility than simple price gaps, helping to filter out noisy regimes and improve signal reliability.
3. **Apply RANK-based normalization to volume and signal components before aggregation.** — Rank-based normalization prevents extreme outliers (common in turnover and volume spikes) from distorting the cross-sectional signal, improving factor stability.


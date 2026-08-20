# Factor `80c5c03c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ba950efc`; explore=`988014af`; inspirations=`19a19c92`, `b47d0b3e`

## Why this mutation
The current factor suffers from high turnover and noise. I am introducing a liquidity-aware anomaly using volume-price correlation and Parkinson volatility to shift from simple price-level changes to microstructure flow quality, while smoothing with a 30-day DECAYLINEAR window to enforce low turnover and persistence.

## Insights used
- [strategy_mutation][harmful][high]: Current indicator uses price-only drops (sum of negative returns). Evidence: TS_SUM(np.abs(c - pc).where(c < pc, 0.0), 12). This is a basic loss-based reversal signal. Replace with volume-weighted price interaction for better differentiation.
- [turnover_tuning][rigid][medium]: Turnover is too high (17.4) resulting in 0.044 penalty. Evidence: signal_turnover_ann. Increase the smoothing window from 12 bars to 20-30 bars to reduce churn and stabilize the ranking.
- [mechanism_expansion][beneficial][high]: The signal ignores liquidity. Evidence: factor_autocorr_raw is 0.993. Incorporate turnover or value data fields to modulate the reversal intensity by trading activity, creating a liquidity-aware anomaly.

## Concrete changes from the parent
1. **Replaced simple price-change summation with a volume-price divergence signal weighted by Parkinson volatility.** — Simple price-level signals are prone to noise; volume-weighted divergence captures institutional participation pressure, which is more predictive and less saturated than simple return-based momentum.
2. **Increased signal smoothing window to 30 bars using DECAYLINEAR to enforce lower turnover.** — Extending the smoothing window reduces the turnover regularizer penalty and improves signal stability, which is essential for surviving the 3bp execution cost structure.


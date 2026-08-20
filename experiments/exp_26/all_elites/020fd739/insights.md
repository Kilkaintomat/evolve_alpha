# Factor `020fd739` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`99de8c3f`; explore=`93678210`; inspirations=`1535268c`, `9ba28ea5`

## Why this mutation
This mutation balances the high-turnover microstructure insights with liquidity-based robustness to address the Martin ratio and turnover penalty bottlenecks. By introducing a relative-liquidity-weighted VWAP mean-reversion signal and tightening the decay, we aim to improve the signal quality while controlling the churn that currently penalizes fitness.

## Insights used
- High factor_autocorr_raw (0.918) and signal_turnover_ann (44.5) penalize fitness. The current decay (30) is overly slow. Reduce DECAYLINEAR window to 10-15 to increase responsiveness.
- Liquidity normalization (liq_norm) uses 120-day mean turnover. This is structural and rigid. Parameterize the window or use a rolling ZSCORE of turnover to focus on relative liquidity shocks.
- The signal synthesis adds vwap_pressure and gap_signal. These variables likely have different distributions; applying SCALE() to each before summation would improve robustness.

## Concrete changes from the parent
1. **Implemented relative liquidity scoring using a 60-day rolling ZSCORE of turnover, replacing rigid 120-day mean normalization.** — Moving from a static 120-day mean to a rolling ZSCORE identifies stocks experiencing abnormal liquidity shocks, which are more predictive of microstructure alpha, and avoids structural bias toward high-volume names.
2. **Normalized signal components using SCALE() before aggregation and tightened the DECAYLINEAR window to 15.** — Applying SCALE() ensures that components like vwap_pressure and gap_signal contribute equally regardless of their native scale, while the faster decay (15) reduces rank autocorrelation, directly targeting the high turnover regularizer.


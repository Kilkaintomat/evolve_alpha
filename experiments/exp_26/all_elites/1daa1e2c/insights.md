# Factor `1daa1e2c` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e21a63bf`; explore=`410f4622`; inspirations=`f2c5f967`, `84cffe73`

## Why this mutation
This evolution preserves the successful price-volume interplay mechanism while addressing turnover and inconsistency by replacing brute smoothing with a volatility-weighted decay and adding a macro-regime filter. It introduces a volume-shock component to distinguish institutional liquidity from noise, directly targeting the high turnover_reg penalty.

## Insights used
- Current signal turnover is too high (48.2) compared to the target (<10), driving a 0.12 turnover tax. Increase smoothing windows in SCALE components to stabilize rank autocorrelation.
- The 20.0 multiplier on the second leg dominates the factor. Use ZSCORE instead of SCALE to normalize the magnitude of the two components and prevent component dominance.
- The strategy lacks macro-conditioning. Multiply the final factor by the sign of the recent 20-day trend of USDRUB to capture regime-specific performance shifts.

## Concrete changes from the parent
1. **Implemented ZSCORE-based component normalization and dual-stage smoothing.** — Replacing SCALE with ZSCORE balances component contributions, preventing the correlation leg from dominating the signal. The dual-stage smoothing (EMA of a DECAYLINEAR signal) reduces rank-churn and lowers turnover costs.
2. **Integrated an USDRUB-based regime conditioning filter.** — Multiplying the factor by the sign of the 20-day USDRUB trend aligns the signal's exposure with macro-regime shifts, improving consistency during volatility-prone periods.


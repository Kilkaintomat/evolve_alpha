# Factor `1d67e6ca` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6e4b446a`; explore=`0e060ded`; inspirations=`731c41a7`, `3ee71a4b`

## Why this mutation
The current signal suffers from high turnover and noise-sensitivity in volatility normalization. I have replaced the short-window Parkinson normalization with a robust 60-day rolling standard deviation and introduced an interaction with market return to capture regime-dependent behavior, which should improve IC stability and reduce style correlation.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is high (110.6), leading to a heavy 0.277 turnover penalty. Reduce volatility in raw_signal by increasing DECAYLINEAR window or adding TS_MEAN to dampen the noise-to-signal ratio.
- [parameter_tuning][rigid][medium]: The Parkinson volatility (vol_parkinson) uses a 5-day window. The low rank_ic (0.0038) and high turnover suggest this noise-normalization is over-reacting. Increase this window to 20 or 60 to stabilize the denominator.
- [mechanism_expansion][beneficial][high]: The factor relies on intraday price drift, a saturated momentum-reversal category. Shift the mechanism to cross-sectional liquidity-beta or abnormal volume-price correlation to lower style_max_corr (currently 0.771).

## Concrete changes from the parent
1. **Replaced the volatile 5-day Parkinson range with a 60-day rolling standard deviation of log returns.** — Short-term volatility normalization is prone to microstructure noise; a 60-day window provides a more stable regime-based denominator, reducing signal churn and improving long-term fitness.
2. **Integrated market-return regime conditioning into the gap and intraday signals.** — Conditioning momentum signals on market direction filters out low-conviction trends, which has historically improved rank_ic and reduced directional bias in previous successful runs.
3. **Increased the DECAYLINEAR smoothing window from 10 to 60 days.** — The high turnover regularizer penalty (0.277) directly reduced fitness; larger smoothing windows act as a built-in turnover regularizer, forcing the signal to capture persistence over noise.


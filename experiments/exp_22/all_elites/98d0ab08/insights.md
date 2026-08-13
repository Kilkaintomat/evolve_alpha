# Factor `98d0ab08` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d74874ac`; explore=`3fe097a8`; inspirations=`a95cbf3b`, `38f312ec`

## Why this mutation
The current factor suffers from high signal noise and poor recency-weighted consistency. By replacing the ZSCORE-based volatility dampener with a rank-based Parkinson range filter and incorporating a volume-turnover anomaly, the new mechanism addresses both the signal-to-noise ratio and the liquidity-driven price impact, while improving the consistency of performance across market regimes.

## Insights used
- turnover_regularization
- mechanism_optimization
- new_mechanism

## Concrete changes from the parent
1. **Replace ZSCORE-based volatility dampener with a rank-based Parkinson range filter.** — ZSCORE is prone to extreme outliers during volatility spikes which zeroes out the signal; a rank-based filter provides a robust, bounded normalization that preserves signal ordering during regime shifts.
2. **Incorporate a 'Relative Volume' factor: VOLUME / TS_MEAN(VOLUME, 60).** — Abnormal trading volume is a standard proxy for liquidity shocks and information diffusion; this reduces reliance on momentum and helps capture microstructure alpha distinct from current trend components.
3. **Reduce intraday reversal window from 20d to 10d.** — Shortening the window increases responsiveness to fast microstructure frictions rather than drifting with historical noise, as suggested by the high turnover of the previous 20d EMA implementation.


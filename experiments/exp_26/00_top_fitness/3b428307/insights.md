# Factor `3b428307` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`731c2539`; explore=`077feb04`; inspirations=`699742ea`, `b7278695`

## Why this mutation
I am addressing the rigidness of the 90-day EMA smoothing and the high autocorrelation by introducing a faster, multi-window decay mechanism while retaining the effective Parkinson-range volatility dampener. This modification specifically targets the liquidity-gate bottleneck and signal latency identified in the lineage, aiming to improve ICIR and recency-weighted returns.

## Insights used
- turnover_optimization
- liquidity_gate
- parameter_tuning

## Concrete changes from the parent
1. **Replaced excessive 90-day EMA smoothing with a dual-decay hybrid signal architecture.** — High smoothing (90d) was the primary cause of signal latency and poor recency-weighted metrics. By using a faster decay for the microstructure component and a moderate decay for long-term trend, the factor can respond to microstructure anomalies while maintaining momentum stability.
2. **Reduced the liquidity-gate lookback window from 60 to 20 days and applied a non-linear ranking.** — A 60-day window for liquidity shocks is too slow to capture temporary frictions. Shortening this to 20 days and normalizing via rank ensures that liquidity-impacted stocks are correctly identified during short-term regimes.


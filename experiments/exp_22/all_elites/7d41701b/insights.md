# Factor `7d41701b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`704d4035`; explore=`371e8cfc`; inspirations=`e2df3fed`, `0925ae38`

## Why this mutation
I am replacing the failed range-volatility and volume-price flow mechanism with a targeted microstructure combination of overnight gap returns and abnormal volume indicators. This addresses the zero RankIC issue by introducing a non-correlated alpha source while using rank-based smoothing to honor the low-churn constraint.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a new mechanism: use overnight gap returns (open/close - 1) as a separate component.
- [strategy_mutation][beneficial][high]: Replace the simple vol-flow ratio with a rank-based measure of abnormal volume.
- [threshold_tuning][rigid][medium]: Reduce lookback windows to 5-10 days to capture faster information decay.

## Concrete changes from the parent
1. **Introduced an overnight gap return component (open/close - 1) as a source of microstructure alpha; combined with a rank-based abnormal volume measure.** — Overnight gaps capture information not contained in daily continuous momentum; normalized by rank, they provide a stable, non-correlated cross-sectional signal that improves RankIC consistency.
2. **Replaced the generic 20-day EMA with a shorter 7-day DECAYLINEAR smoothing mechanism.** — Shortening the smoothing lookback reduces the decay horizon and prevents the signal from becoming too stale, as indicated by the prior high factor autocorrelation.


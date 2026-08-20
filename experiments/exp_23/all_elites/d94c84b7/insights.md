# Factor `d94c84b7` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`7db9a610`; explore=`21ad211f`; inspirations=`126ee3a3`, `58ed755b`

## Why this mutation
I am stabilizing the signal by increasing the smoothing window to reduce turnover costs, while introducing a longer-term trend component to enhance RankIC persistence as suggested by recent strategy mutations. This combination balances the high-frequency microstructure signals with structural trend information to improve both signal-to-noise ratio and churn.

## Insights used
- turnover_optimization
- strategy_mutation: Add a longer-term (60-day) trend component to differentiate from the saturated short-term reversal/momentum space and improve RankIC persistence.
- volatility_scaling

## Concrete changes from the parent
1. **Increased signal smoothing window from 5 to 20 days and integrated a 60-day trend component.** — High turnover (121.6) was a major fitness drag; extending the smoothing window improves signal persistence. The 60-day component diversifies the signal away from pure short-term noise, which should stabilize RankIC.
2. **Normalized trend components using Parkinson-range volatility.** — Scaling by volatility ensures that the signal does not over-react in regimes where the price noise (dispersion) is high, making the strategy more robust across market cycles.


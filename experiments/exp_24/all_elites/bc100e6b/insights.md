# Factor `bc100e6b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a90f8b8`; explore=`628f8741`; inspirations=`6ec6ba8e`, `ca907563`

## Why this mutation
This mutation preserves the robust Parkinson-volatility dampener while introducing a volume-price interaction mechanism (abnormal turnover) to reduce style correlation with price-only momentum. By extending the decay windows and refining the regime mask, we stabilize the factor signals and lower signal churn to improve turnover-adjusted fitness.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]
- [policy_bias_optimization][fragile][medium]

## Concrete changes from the parent
1. **Integration of abnormal turnover as a microstructure alpha component.** — Incorporating turnover (volume/shares outstanding) relative to its moving average captures liquidity shocks and institutional flow information, which are distinct from price-only momentum and help reduce style correlation.
2. **Increased signal decay windows and smoothed regime mask transition.** — Expanding decay to 360 days and using a more conservative regime filter reduces high-frequency churn (signal turnover) and provides a more persistent alpha signal, directly addressing the turnover penalty.


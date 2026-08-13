# Factor `738eddf3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a9bdc3aa`; explore=`01f41464`; inspirations=`41b2adb7`, `92d5fa2c`

## Why this mutation
Increased the smoothing horizon to stabilize signal decay and reduce turnover, while introducing a Parkinson-range vol filter to condition the alpha on regime volatility. This balances the need for liquidity-based signal persistence with better noise suppression in high-volatility environments.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [turnover_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Increased EMA window for smoothing from 10 to 40 days.** — Extending the smoothing window suppresses high-frequency noise inherent in the spread estimate, directly addressing the excessive turnover (89.9) and helping stabilize the signal decay horizon.
2. **Integrated Parkinson range volatility as a regime-gating filter.** — Conditioning the alpha on realized volatility helps dampen signal exposure during high-noise, low-predictability regimes, improving the sortino ratio by avoiding periods of unreliable price discovery.


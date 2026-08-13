# Factor `c282a884` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`fbfb025b`; explore=`b0fa8e9e`; inspirations=`5b4a34a7`, `c82649ca`

## Why this mutation
Replaced the saturated, high-turnover RSI momentum mechanism with a microstructure-based price-volume divergence indicator. By combining volume-corrected price pressure with a Parkinson-volatility dampener, we target institutional execution inefficiencies while drastically reducing churn through increased smoothing.

## Insights used
- [strategy_mutation][harmful][high]: The current factor is a standard RSI (momentum/reversal hybrid). With style_max_corr 0.868, it is a near-clone of existing momentum factors.
- [turnover_optimization][beneficial][high]: High turnover (114.4) leads to high costs and low fitness.
- [new_mechanism][neutral][high]: Incorporate intraday risk components like Parkinson range (high-low)... to diversify away from simple close-to-close returns.

## Concrete changes from the parent
1. **Implemented a microstructure-based alpha factor using VWAP-close divergence scaled by Parkinson volatility.** — This moves the strategy away from saturated close-to-close momentum into microstructure-informed liquidity execution analysis, which is less crowded and offers better persistence.
2. **Increased signal smoothing from 6 bars to a 60-bar DECAYLINEAR to reduce turnover regularizer impact.** — High turnover was the primary drag on fitness; lengthening the memory window forces the model to focus on persistent trends rather than noise.


# Factor `2c63a429` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6788978b`; explore=`775c3483`; inspirations=`c3c2984d`, `a1b6756c`

## Why this mutation
I am combining the microstructure pressure insights from the high-performing parent with a new, robust liquidity-volatility signal inspired by the explorations of the underrepresented parent. By incorporating Parkinson range volatility and volume-based liquidity, I aim to improve the alpha predictive power while maintaining the stability and low-turnover benefits observed in the refined lineage.

## Insights used
- [strategy_mutation][beneficial][high]
- [turnover_reduction][beneficial][medium]
- [mechanism_innovation][beneficial][high]

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity-volatility ratio to differentiate the alpha signal from crowded momentum clones.** — Incorporating liquidity friction proxies (Amihud) relative to price volatility (Parkinson) adds a structural alpha component that is less crowded than standard price-only momentum, which was previously a failure mode.
2. **Replaced the high-churn RSI momentum with a volume-weighted VWAP deviation smoothed by a 60-bar DECAYLINEAR filter.** — This change reduces the signal turnover (which is a primary component of the fitness penalty) while preserving the microstructure alpha, effectively extending the information decay horizon beyond the previously fragile 1.0-bar signals.


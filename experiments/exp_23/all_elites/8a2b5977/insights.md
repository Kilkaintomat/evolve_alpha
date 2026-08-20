# Factor `8a2b5977` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`775da7c4`; explore=`28d7400d`; inspirations=`dab3bc2a`, `ff1bde0a`

## Why this mutation
I am combining the volatility-regime conditioning of the current factor with the liquidity-informed volume-price interaction strategy proven in the population. By replacing the unstable squared-volatility term with a liquidity-conditioned trend signal and adding DECAYLINEAR smoothing, I expect to improve RankIC stability and lower the Martin Recency bias.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced squared-volatility ranking with a liquidity-conditioned price trend signal.** — The original squared term caused extreme outlier sensitivity and poor Martin Recency scores; shifting to a sign-preserving liquidity-weighted trend provides a more robust signal for relative performance.
2. **Integrated DECAYLINEAR(60) time-series smoothing on the primary signal.** — High signal turnover and poor performance stability across time blocks indicated a need for greater persistence; 60-day linear decay helps to filter noise and align the signal horizon with typical MOEX regime shifts.


# Factor `c633c803` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`d6dca84c`; explore=`c021bc42`; inspirations=`8fefb0b8`, `9f790892`

## Why this mutation
I am combining the strong Amihud liquidity-adjustment mechanism from the high-fitness parent with a new volatility-normalized momentum signal to address poor tail-risk management (martin_recency) and high turnover. By incorporating a volatility-based suppression mechanism and tuning the decay window, I expect to stabilize the factor and reduce the turnover-regularizer impact while improving rank-based predictability.

## Insights used
- [strategy_mutation][beneficial][high]: The factor relies on simple momentum, which suffers from high style correlation (0.887). Introduce a macro-conditioned tilt.
- [strategy_mutation][fragile][high]: The negative martin_recency (-2.257) suggests poor tail-risk management. Incorporate a volatility-scaling mechanism.
- [threshold_tuning][rigid][medium]: The factor is too stable (autocorr 0.994), leading to lower RankICIR (0.110). Reduce the DECAYLINEAR smoothing window to 20.

## Concrete changes from the parent
1. **Introduced volatility scaling by dividing momentum signals by the trailing 20-day standard deviation of returns.** — This dampens signal intensity during high-volatility regimes, directly addressing the negative Martin ratio by reducing exposure to volatile, low-quality moves.
2. **Reduced the DECAYLINEAR horizon from 40 to 20 days and introduced a USDRUB-based macro tilt.** — Shorter decay allows for faster adaptation to regime shifts, while the USDRUB interaction breaks style correlation with pure momentum, diversifying the alpha source.


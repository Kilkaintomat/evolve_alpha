# Factor `267b0b97` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`ab439848`; explore=`286e54e2`; inspirations=`92c58a5c`, `d4c1eb03`

## Why this mutation
The signal components are robust, but the signal turnover is dangerously high (109.5) and the recency performance is poor (-5.03). I am replacing the weak 5-bar smoothing with a more robust 40-bar WMA and introducing a volatility-normalized Amihud liquidity filter to prune noisy signals and stabilize the ranking.

## Insights used
- [strategy_mutation][beneficial][high]: High turnover (109.5) and poor recency performance (martin_recency: -5.03) suggest the signal is too noisy. Increase the smoothing decay (e.g., from 5 to 20) to suppress high-frequency noise.
- [strategy_mutation][beneficial][high]: Introduce an Amihud illiquidity factor as a conditional volume filter. Current volume normalization is simple; conditioning on liquidity states improves robustness against microstructure noise in smaller caps.

## Concrete changes from the parent
1. **Increased signal smoothing from a 5-bar DECAYLINEAR to a 40-bar WMA_CN to reduce volatility and transaction costs.** — High signal turnover (109.5) was drastically penalizing fitness. A 40-bar WMA provides a more stable ranking that is persistent enough to survive the T+1 fill lag while significantly reducing annual turnover.
2. **Added an Amihud illiquidity filter as a condition for signal strength.** — Integrating Amihud illiquidity allows the factor to downweight noise in less liquid names, which previously caused ranking instability and poor recency performance.


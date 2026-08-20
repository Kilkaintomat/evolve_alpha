# Factor `c32f637d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7ddba2c7`; explore=`6e605062`; inspirations=`7d327e23`, `e30b4e25`

## Why this mutation
The factor currently suffers from high turnover and style correlation with momentum. By introducing a Corwin-Schultz spread estimator to capture microstructure friction and replacing static weights with a volatility-dampened blend, we improve signal robustness and reduce reliance on rigid linear momentum components.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_search][beneficial][high]
- [martin_recency_improvement][fragile][high]

## Concrete changes from the parent
1. **Replaced simple Amihud liquidity shock with Corwin-Schultz spread estimation from daily high/low prices.** — Corwin-Schultz provides a more direct measure of microstructure transaction costs (bid-ask spread) than Amihud. Using high/low ratios offers a more granular capture of illiquidity risk, which is critical for beta-neutral books.
2. **Implemented non-linear volatility-weighted blending of signal components.** — Replacing static weights (0.3/0.3/0.2/0.2) with inverse-volatility weights allows the factor to automatically down-weight noisy or high-volatility components, stabilizing the portfolio and improving Martin recency.
3. **Reduced EMA smoothing window from 8 to 5 days and introduced SIGNEDPOWER on VWAP pressure.** — Shorter EMA improves signal recency, while SIGNEDPOWER on VWAP pressure captures extreme institutional execution biases, allowing the factor to exploit sharp mean-reversion anomalies more effectively.


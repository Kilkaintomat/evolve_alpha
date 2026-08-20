# Factor `4ec097d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6a7b2efe`; explore=`6d411e1d`; inspirations=`7f4d7f07`, `3560185a`

## Why this mutation
I am introducing a regime-dependent volatility filter and a logistic liquidity tilt to improve signal consistency during high-market-stress regimes as identified by the poor martin_recency. These adjustments maintain the proven overnight-intraday drift mechanism while refining the signal's robustness via non-linear scaling.

## Insights used
- [strategy_mutation][beneficial][high]: Introduce a new mechanism: incorporate cross-sectional lead-lag coefficients by correlating past sector or index performance with individual name returns to capture hidden structural dependencies missing from current residuals.
- [strategy_mutation][beneficial][high]: The martin_recency (-1.436) is poor, indicating inconsistent performance across blocks. Implement a volatility-regime filter (e.g., TS_STD(mkt) threshold) to abstain from trading during high-market-stress regimes.

## Concrete changes from the parent
1. **Implemented a regime-dependent volatility filter using a 20-bar market return standard deviation to scale down signals during high-stress market regimes.** — This filter protects the capital during volatile periods by reducing the alpha magnitude when market-wide uncertainty is high, effectively improving risk-adjusted performance (Martin score) and reducing exposure to market-regime-specific noise.
2. **Replaced rank-based Amihud liquidity filtering with a logistic-like activation function.** — This allows for a smoother differentiation between liquidity states, preventing small changes in Amihud rankings from causing large signal swings, which helps stabilize signal behavior across the universe.


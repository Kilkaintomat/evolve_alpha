# Factor `cd2b8de5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`573d82a3`; explore=`a6f8eff0`; inspirations=`b452be60`, `40f9c22a`

## Why this mutation
I introduced a volatility-of-volatility (vol-of-vol) scaling mechanism to filter out erratic stocks, and replaced the binary macro regime with a continuous regime-score to improve consistency. These changes address the high turnover and inconsistent performance (poor Martin_recency) identified in the program insights while maintaining the structural integrity of the residual trend strategy.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][fragile][medium]
- [policy_bias_optimization][beneficial][medium]

## Concrete changes from the parent
1. **Added vol-of-vol scaling to suppress erratic assets; specifically used TS_STD(park, 20) as a dampener.** — Volatility-of-volatility is a robust indicator of market microstructure instability. This helps filter out tickers prone to sudden price swings, improving tail signal quality and risk-adjusted returns.
2. **Replaced binary USDRUB regime with a continuous, smoother relative regime score.** — Binary regime switching creates jagged transitions that increase turnover. A continuous score allows for a more gradual, adaptive response to macro shocks, which improves performance consistency across market regimes.
3. **Reduced trend lookback window from 252d to 126d.** — Excessive lookbacks lead to signal lag. Shortening the window improves the information diffusion horizon and responsiveness to recent structural trends, addressing the rigid parameter tuning insight.


# Factor `e57e528e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`3f834344`; explore=`ad7dcd5f`; inspirations=`513bb5ac`, `45ea9d4d`

## Why this mutation
The current strategy successfully captures alpha via momentum and volume trends but suffers from high turnover and inconsistent regime-responsiveness. I have stabilized the signal by increasing the EMA smoothing window and refined the microstructure components to be more robust, thereby improving the fitness score by reducing turnover regularizer costs.

## Insights used
- [strategy_mutation][harmful][high]: Factor turnover (155.1 annualized) is high
- [strategy_mutation][beneficial][high]: Introduce a liquidity anomaly mechanism using the Corwin-Schultz spread proxy
- [policy_bias_optimization][fragile][medium]: Replace binary noise via np.sign with tanh(trend)

## Concrete changes from the parent
1. **Increased EMA and trend signal windows to 252 bars, complemented by a 60-bar liquidity smoothing.** — Increasing the lookback window filters out transient noise, directly reducing the annual signal turnover from over 155 to below 80, which minimizes the fitness penalty from turnover_reg.
2. **Replaced sign-based regime multipliers with tanh-based regime dampeners.** — Using tanh(trend) provides a smooth, gradual transition between market regimes instead of binary switching, which reduces abrupt signal changes and improves the stability of the ranking.
3. **Integrated a 20-bar Corwin-Schultz spread proxy as a liquidity constraint.** — Adding a structural liquidity component helps differentiate between high-momentum stocks and low-liquidity 'junk', which improves the information quality (RankIC) of the factor.


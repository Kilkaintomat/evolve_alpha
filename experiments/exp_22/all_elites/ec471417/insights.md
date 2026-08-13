# Factor `ec471417` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`22a1711b`; explore=`56c81c94`; inspirations=`06d3619c`, `c91332cb`

## Why this mutation
The refined strategy addresses high turnover by implementing a longer 126-day momentum decay and introducing a more robust microstructure-based volatility component. By integrating these with a macro-conditioned signal, we aim to balance immediate signal conviction with long-term trend persistence.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (99.0) penalizes fitness. The current factor uses 60-day momentum; replace it with a slower decay, e.g., 126-day, to reduce rank autocorrelation and turnover costs.
- [new_mechanism][beneficial][medium]: Integrate a microstructure proxy like the Parkinson range (high/low spread) to replace simple volatility. High range often indicates liquidity stress, which is distinct from price volatility.
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioning layer. Currently, the mechanism ignores the exogenous context (USDRUB, BRENT). Multiply the rank signal by the trend of Brent oil prices to capture regime-specific biases.

## Concrete changes from the parent
1. **Increased momentum lookback from 60 to 126 days.** — Extending the lookback period shifts the strategy focus to slower-moving trends, reducing signal churn and improving the RankIC decay horizon.
2. **Replaced standard volatility with Parkinson range volatility.** — Parkinson range uses high/low extremes, providing a more robust proxy for intraday liquidity stress that better filters out noisy price movements than simple STD.
3. **Added Brent oil price trend as a macro-conditioning multiplicative factor.** — Incorporating exogenous Brent oil trends allows the model to capture regime-specific biases relevant to the commodity-sensitive MOEX environment.


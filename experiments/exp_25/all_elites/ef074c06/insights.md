# Factor `ef074c06` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f308e0d1`; explore=`a5ddfb12`; inspirations=`2f52a0ce`, `339eab03`

## Why this mutation
I integrated Amihud illiquidity to refine the microstructure signal and shifted to a more responsive EMA decay to improve signal latency based on the provided insights. The macro-regime conditioning was transformed from a direct multiplier to a sign-based regime mask to improve signal stability while retaining macro relevance.

## Insights used
- [microstructure_refinement][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Replaced the range-based spread estimator with an Amihud illiquidity proxy (abs_ret / turnover) to better capture price-impact costs.** — Amihud illiquidity is a theoretically grounded measure of market impact that is more robust than range-based estimators, providing a cleaner signal for liquidity-based anomalies.
2. **Transitioned from linear decay to exponential smoothing (EMA) and reduced the window size.** — EMA provides a more natural recursive update for microstructure events, and reducing the window improves responsiveness to microstructure-driven liquidity shocks.
3. **Transformed the macro-trend conditioning from a raw multiplier to a sign-based regime mask.** — Direct multiplication by a trend series introduces excessive volatility and noise; using the sign of the trend creates a clean regime-switch that stabilizes the signal across different macro environments.


# Factor `db30e52a` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ff58441d`; explore=`b1c7bf58`; inspirations=`e6e8cf89`, `f145e0c5`

## Why this mutation
I am combining the robust residual momentum mechanism with improved signal stabilization. By extending the decay window and introducing a volatility-weighted macro-tilt, I aim to lower turnover costs while maintaining the structural alpha captured by the Parkinson range and residual returns.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (56.3) is high, dragging fitness due to regularizer. Increase decay window of DECAYLINEAR from 30 to 60+ to stabilize rank autocorrelation and reduce turnover costs.
- [strategy_mutation][beneficial][medium]: Regime modulation by USDRUB trend shows potential but might be noisy. Introduce a volatility-scaling term to the USD_trend (e.g., RANK(usd_trend) / TS_STD(usdrub, 252)) to dampen impact during low-FX volatility regimes.

## Concrete changes from the parent
1. **Increased decay window for the signal smoothing function (DECAYLINEAR) from 30 to 90 bars.** — This change directly addresses the high turnover penalty observed in the parent program, smoothing the alpha signal to reduce churn while preserving persistent momentum trends.
2. **Normalized the USDRUB trend modulation by the rolling 252-day standard deviation of the currency pair.** — This prevents the macro-tilt from overreacting during periods of low absolute volatility in the USDRUB, providing a more stable regime-aware weighting factor.


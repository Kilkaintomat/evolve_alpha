# Factor `73a66489` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`61c9ee8e`; explore=`b51463ef`; inspirations=`91914eac`, `0fb9cc0e`

## Why this mutation
Increased signal smoothing and introduced a volatility-term structure feature to address extreme churn and drawdowns while leveraging the microstructure-residual synergy found in successful parents. The new Parkinson-range term structure filter dynamically throttles exposure during volatile periods, improving risk-adjusted performance.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover is high (92.3). The current autocorrelation penalty (subtracting 0.2*RANK(TS_CORR)) is insufficient. Increase the weight of the signal smoothing or use a more persistent decay mechanism to reduce churn.
- [strategy_mutation][beneficial][high]: The Martin ratio is negative, implying drawdown risk. Integrate a volatility-term structure feature (e.g., ratio of short-term to long-term Parkinson range) to dynamically throttle signal exposure.

## Concrete changes from the parent
1. **Replaced simple signal EMA with a longer DECAYLINEAR smoothing window and boosted the autocorrelation penalty weight.** — High turnover (92.3) was bloating the regularizer penalty; stronger smoothing forces the factor to capture persistent price-range trends rather than intraday noise.
2. **Integrated a volatility-term structure filter using the ratio of short-term vs long-term Parkinson volatility.** — By scaling signal exposure by the ratio of 5-day to 40-day Parkinson range, the factor naturally reduces position size when short-term volatility spikes relative to the long-term regime, directly addressing the negative Martin ratio.


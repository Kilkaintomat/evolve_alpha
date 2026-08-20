# Factor `1d81cbd8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`687dfccb`; explore=`4d52d89c`; inspirations=`98ee55d0`, `99f1ce15`

## Why this mutation
I addressed high autocorrelation and turnover by replacing the 20-day EMA with a 60-day DECAYLINEAR, which significantly smooths the factor and reduces churn. To improve signal quality and style differentiation, I replaced the simple return momentum with a liquidity-adjusted measure using the Amihud-inspired (1 - (c-vwap)/c) ratio, while preserving the macro-regime conditioning.

## Insights used
- turnover_regularization
- strategy_mutation
- parameter_tuning

## Concrete changes from the parent
1. **Replaced the EMA smoothing (20-day) with a longer-term DECAYLINEAR (60-day) to reduce signal churn and institutionalize the factor horizon.** — High turnover metrics (signal_turnover_ann) penalize fitness; lengthening the information horizon through decay-weighting improves persistence and reduces the turnover penalty.
2. **Integrated an Amihud-like price-vwap divergence component to replace simple returns.** — Moving from pure price-return momentum to microstructure-based inefficiency signals captures stock-specific liquidity anomalies, which are historically more persistent and less prone to market-beta noise.


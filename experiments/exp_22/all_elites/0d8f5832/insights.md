# Factor `0d8f5832` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`80fee45f`; explore=`b4a4e35f`; inspirations=`ce84ef55`, `b3ad48b7`

## Why this mutation
I am shifting from a pure volatility-scaled liquidity momentum to a more robust, regime-aware framework. By expanding the volatility normalization window to 120 bars and using the log of volume, I significantly reduce sensitivity to noise and extreme liquidity spikes while maintaining the core structural anomaly.

## Insights used
- turnover_optimization
- mechanism_expansion
- parameter_tuning

## Concrete changes from the parent
1. **Expanded volatility normalization and smoothing windows to 120 days from 20/60 days.** — Increasing the window for volatility normalization and volume smoothing stabilizes the denominator and base intensity, reducing signal churn and mitigating the excessive turnover noted in the parent.
2. **Replaced raw volume ratio with log-transformed volume intensity.** — Log transformation acts as a natural compressor for extreme volume outliers, preventing idiosyncratic liquidity spikes from inducing high-turnover noise into the ranking.


# Factor `6d4e5626` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`4a9668af`; explore=`93ce58da`; inspirations=`64e7c772`, `65233e62`

## Why this mutation
This model abandons the saturated momentum path of Parent 1 and the high-turnover jitter of Parent 2 in favor of an Amihud-liquidity-weighted microstructure signal. By scaling a 21-day return reversal (a proven short-memory anomaly) by the log-ratio of daily turnover to 60-day median turnover, we isolate price moves that occur on abnormal liquidity, capturing order-flow friction in a way distinct from pure price trends.

## Insights used
- mechanism_saturation
- new_mechanism
- strategy_mutation

## Concrete changes from the parent
1. **Implemented an Amihud-inspired liquidity-weighted reversal mechanism, combining short-term price return flips with relative turnover intensity.** — This replaces momentum-based slope features with a microstructure-sensitive signal. By conditioning price reversals on turnover spikes, we filter for meaningful liquidity-demanding trades, which are generally more informative than pure price-trend signals.
2. **Added a 60-day median turnover scaling factor to normalize the liquidity impact across different market regimes.** — Scaling by rolling window metrics prevents the model from becoming rigid (parameter bias) and ensures the signal adapts to varying market depth over time, improving the robustness of the ranking.


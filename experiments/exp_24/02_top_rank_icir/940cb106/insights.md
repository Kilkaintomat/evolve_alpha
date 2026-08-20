# Factor `940cb106` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`33b7e603`; explore=`c1c587ea`; inspirations=`5b11679a`, `c414b52e`

## Why this mutation
The factor shows extreme rank autocorrelation (0.999) from excessive smoothing, which dampens agility. I am refining the smoothing mechanism by reducing the dual-EMA windows and introducing volatility-normalization for the idiosyncratic return to improve tail robustness and Martin ratio as per insights.

## Insights used
- [strategy_mutation][beneficial][high]: The dual-EMA (20, 80) smoothing creates extreme rank autocorrelation (0.999). While this lowers turnover, it sacrifices signal agility. Reduce EMA windows to increase responsiveness and improve IC decay horizon.
- [policy_bias_optimization][harmful][high]: The negative martin_recency (-3.572) indicates poor risk-adjusted returns during drawdowns. Incorporate a trailing volatility-adjustment (e.g., divide by TS_STD) to penalize high-volatility regimes.

## Concrete changes from the parent
1. **Refined smoothing mechanism by reducing dual-EMA windows from (20, 80) to (10, 40) and normalizing the signal with trailing volatility.** — Reducing EMA windows directly addresses the extreme rank autocorrelation issue causing sluggish signals. Normalizing by volatility (TS_STD) helps mitigate the negative recency-weighted Martin ratio by reducing factor weight during high-volatility regimes.


# Factor `2637fe20` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a1227964`; explore=`8be3a719`; inspirations=`5efe6a39`, `c3c07f08`

## Why this mutation
I integrated Parkinson range volatility to replace the unstable macro-trend interaction, which was a source of negative RankICIR. By utilizing cross-sectional RANK for all components, I enforced robustness against scale-varying outliers while maintaining the low-churn benefits of the EMA smoothing.

## Insights used
- [strategy_mutation][beneficial][high]
- [policy_bias_optimization][harmful][high]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Replaced the unstable USDRUB macro interaction with a cross-sectional Parkinson-volatility-normalized momentum signal.** — Parkinson volatility (high/low) provides a stable intraday range measure that effectively captures low-volatility regimes; this replaces the overly volatile currency trend which was causing style congestion and negative RankICIR.
2. **Implemented pure RANK-based cross-sectional normalization for all signal components.** — Normalizing components via RANK before combination ensures that no single outlier or scale-discrepancy (common in volume/price data) dominates the signal, improving the stability of the final cross-sectional ranking.


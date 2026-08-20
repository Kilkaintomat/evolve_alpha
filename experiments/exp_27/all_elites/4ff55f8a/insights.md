# Factor `4ff55f8a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d7fb19ef`; explore=`3dd5907b`; inspirations=`e9adc88b`, `6b830db3`

## Why this mutation
This mutation preserves the volatility-scaled intraday pressure mechanism but replaces the high-turnover EMA(60) with a more responsive DECAYLINEAR to reduce churn. Furthermore, it introduces a relative volume component to improve liquidity conditioning, addressing the over-restrictive nature of the previous Amihud filter.

## Insights used
- turnover_optimization
- mechanism_tuning
- policy_bias

## Concrete changes from the parent
1. **Replaced EMA(60) smoothing with a faster DECAYLINEAR(20) to reduce signal lag and churn.** — High factor_autocorr_raw and signal_turnover_ann were penalizing fitness; a faster decay improves responsiveness and reduces turnover costs.
2. **Replaced the restrictive Amihud filter with a Relative Volume (rel_vol) interaction.** — Relative volume (trading volume relative to its 60-day median) provides a cleaner liquidity metric than Amihud, allowing the alpha to persist during normal liquidity conditions while filtering out extreme low-liquidity noise.


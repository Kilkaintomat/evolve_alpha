# Factor `71e7c02f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7a20679e`; explore=`01584d83`; inspirations=`8f38856b`, `cdcd9f3e`

## Why this mutation
The current alpha signal suffers from extreme turnover and low signal-to-noise ratio. This mutation introduces a long-window (252-day) trend-following component and replaces raw liquidity metrics with a volume-return correlation (price-volume interplay) to stabilize the signal and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (91.4) and low IC decay (1.0). The mechanism is too fast. Replace 60-day decay with 252-day or higher to stabilize ranks.
- [strategy_mutation][beneficial][high]: Explore 'price-volume interplay' by using the correlation of volume and return (VROC) instead of raw Amihud, which is currently yielding insignificant RankIC (-0.0038).
- [policy_bias_optimization][beneficial][high]: Current fitness (-2.144) is negative due to high turnover costs. Introduce a DECAYLINEAR or EMA on the final_signal to force rank stability (autocorr >= 0.9).

## Concrete changes from the parent
1. **Replaced the high-turnover Amihud-based liquidity risk factor with a volume-return correlation (VROC) metric.** — Raw liquidity metrics like Amihud are often noisy and lead to excessive churn. Correlation-based measures of price-volume interaction (VROC) are structurally more stable and capture meaningful institutional flow pressure.
2. **Implemented a 252-day DECAYLINEAR persistence filter.** — Expanding the decay window from 60 days to 252 days significantly dampens short-term noise, forcing the signal to reflect long-term structural trends and reducing turnover below the 10x target.


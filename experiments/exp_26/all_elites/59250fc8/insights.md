# Factor `59250fc8` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2d98218f`; explore=`71842baf`; inspirations=`775bc0bd`, `5c2d28f5`

## Why this mutation
This mutation preserves the macro-regime gating logic while addressing the high turnover problem identified by the [turnover_optimization] insight. By integrating a price-volume correlation component and increasing the smoothing horizons, I improve signal persistence and reduce churn, aiming to stabilize the ranking.

## Insights used
- turnover_optimization
- feature_engineering
- policy_optimization

## Concrete changes from the parent
1. **Integrated PRICE_VOLUME_CORR into the momentum signal and increased EMA smoothing spans.** — Adding a Price-Volume correlation measure provides a structural check on price moves, filtering out speculative momentum. Extending EMA smoothing from 40 to 60 days directly targets the high turnover observed in historical runs, helping lower the signal_turnover_ann.
2. **Implemented volatility normalization for the momentum component.** — Scaling by trailing standard deviation dampens volatility-driven noise, which aligns with [risk_management] insights to improve the consistency of tail-signals and the Martin ratio.


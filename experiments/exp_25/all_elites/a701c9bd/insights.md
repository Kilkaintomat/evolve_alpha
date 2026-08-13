# Factor `a701c9bd` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`cdcd9f3e`; explore=`67fb8e92`; inspirations=`4fa38f87`, `63fe94c9`

## Why this mutation
I introduced a dual-decay mechanism to separate fast alpha from slow trend, and integrated Parkinson range volatility to normalize the VWAP pressure signal. This addresses the high turnover and noise issues observed in the parent while maintaining the successful microstructure-lead-lag interaction.

## Insights used
- strategy_mutation
- turnover_optimization
- feature_engineering

## Concrete changes from the parent
1. **Implemented a dual-decay mechanism by blending a short-window (5-bar) alpha signal with a long-window (60-bar) trend stabilizer.** — This allows the factor to catch fast-moving microstructure anomalies while significantly reducing the churn associated with raw signal volatility.
2. **Normalized the price-VWAP pressure signal by the Parkinson range (High/Low) instead of just close price.** — Parkinson range provides a more robust proxy for intraday volatility, which helps scale the pressure signal according to the actual trading environment.


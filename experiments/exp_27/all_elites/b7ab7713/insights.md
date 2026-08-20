# Factor `b7ab7713` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d0303cbe`; explore=`38afef1f`; inspirations=`39d632d2`, `b4e2197c`

## Why this mutation
I addressed the excessive turnover penalty by increasing the EMA smoothing span from 10 to 60, directly targeting the identified harmful signal instability. I also refined the signal construction by isolating the flow conviction component and incorporating a more robust volatility normalization, which should stabilize the ranking for the beta-neutral book.

## Insights used
- [strategy_mutation][harmful][high]: Turnover is excessive (105.4), triggering a 0.263 regularizer penalty. The EMA span=10 is too short for a stable signal. Increase EMA span to 40-60 to reduce churn and improve fitness.
- [feature_engineering][neutral][medium]: The signal uses (vwap_pressure + gap) * flow_conviction. Combining additive pressure with multiplicative flow creates noise. Isolate flow conviction as a separate alpha source or use it as a weight for the signal.
- [logic_refinement][fragile][medium]: Parkinson volatility scaling (60 bars) is robust but currently applied after multiplying components. Move volatility normalization inside the component construction to prevent spikes in the signal from outlier instruments.

## Concrete changes from the parent
1. **Increased signal smoothing span from 10 to 60 using EMA.** — Reducing turnover is critical for fitness in this regime; a longer EMA span effectively filters high-frequency noise, which previously penalized the strategy via the 0.263 turnover regularizer.
2. **Normalized components by 60-bar Parkinson volatility individually before signal combination.** — Applying normalization early prevents volatile instruments from dominating the cross-sectional ranking; this stabilizes the factor distribution and makes it more robust to outliers.
3. **Refactored signal construction to treat flow conviction as a multiplicative weight.** — Isolating the conviction component allows the signal to scale appropriately based on institutional flow strength, reducing noise compared to a simple additive structure.


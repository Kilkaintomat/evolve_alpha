# Factor `9752f129` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8a49ffde`; explore=`4f4f2a0d`; inspirations=`77a86814`, `8f448826`

## Why this mutation
This mutation preserves the macro-regime interaction of Parent 1 while addressing the severe turnover issues identified in the lineage statistics. By replacing binary logic with continuous spread ranking and incorporating volatility-adaptive smoothing, the mechanism reduces signal churn and improves information persistence.

## Insights used
- turnover_optimization
- strategy_mutation
- mechanism_design

## Concrete changes from the parent
1. **Replace binary threshold signaling with continuous Z-scored spread normalization.** — Binary triggers cause high signal turnover (106.1 annual) and low decay horizons; normalization creates a continuous gradient that allows for smoother ranking and lower daily churn.
2. **Adaptive smoothing using an exponential moving average (EMA) filter on the factor output.** — Applying a decay-weighted filter to the final factor reduces the signal sensitivity to transient noise, directly targeting the high turnover regularizer penalty.
3. **Incorporate a volatility-adaptive scaling factor using the range (High-Low) / Close.** — Using a range-based volatility metric anchors the factor in current microstructure conditions, which slows signal decay and improves the RankICIR.


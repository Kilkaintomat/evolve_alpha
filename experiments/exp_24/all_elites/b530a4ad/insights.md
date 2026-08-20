# Factor `b530a4ad` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`98a6f4be`; explore=`642be03c`; inspirations=`7cf4b230`, `af7c81a8`

## Why this mutation
The model suffers from high turnover and poor consistency; I am introducing a rank-based volume scaling to eliminate extreme outliers and replacing the brittle EMA window with a more adaptive, regime-aware decay structure. These changes target the identified 'turnover_optimization' and 'signal_scaling' insights while incorporating a more robust idiosyncratic signal.

## Insights used
- turnover_optimization
- signal_scaling
- strategy_mutation

## Concrete changes from the parent
1. **Replaced raw volume normalization with a rank-based volume scaling ratio.** — Normalizing by TS_MEAN(v, 20) introduces extreme outliers during high-volatility events, which inflates turnover. Using RANK-based scaling bounds the factor influence, leading to more stable long-only book weights.
2. **Transitioned from a static EMA(130) to a two-stage adaptive smoothing structure.** — Combining DECAYLINEAR (short-term response) with a shorter EMA (medium-term stability) allows the signal to react to microstructure shocks without the excessive lag of the 130-day window, correcting the high signal_turnover_ann.


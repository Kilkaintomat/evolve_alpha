# Factor `38ddea99` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`722270d6`; explore=`23c4b61f`; inspirations=`68688d90`, `f73c7282`

## Why this mutation
This mutation preserves the multi-factor structure of the parent while introducing a robust, liquidity-weighted mechanism (Amihud-style) and extending the decay horizon to further reduce turnover. By normalizing components before combination, we address the rigid equal-weighting issue and improve cross-sectional stability.

## Insights used
- turnover_optimization
- mechanism_design
- threshold_tuning

## Concrete changes from the parent
1. **Introduced a liquidity-adjusted price-impact metric and replaced raw signal combination with ZSCORE-normalized ranking.** — Normalizing components before sum aggregation prevents high-variance signals from dominating the alpha and reduces style crowding. Liquidity-weighting (via Amihud-like turnover proxy) helps focus the signal on reliable price discovery.
2. **Increased the DECAYLINEAR window from 120 to 250 bars.** — Expanding the decay window significantly reduces rank churn (turnover), which is essential for improving fitness by lowering the turnover regularizer penalty.


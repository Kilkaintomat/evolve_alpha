# Factor `2f18fde5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`82c0bb36`; explore=`b5e442a2`; inspirations=`8d485223`, `5da4b2fc`

## Why this mutation
The prior factor suffers from high turnover and style overlap. I introduced an exogenous macro-tilt (USDRUB return) to reduce canonical style correlation and implemented a non-linear scaling of components to dampen noise, aiming to stabilize the rank IC while keeping turnover manageable.

## Insights used
- mechanism_diversification
- signal_refinement
- parameter_tuning

## Concrete changes from the parent
1. **Integrated exogenous macro-conditioning by incorporating USDRUB returns as a signed signal component.** — Adding macro-context, such as currency fluctuations, helps diversify the alpha signal away from purely price-based momentum/reversal, reducing style_max_corr and potentially capturing regime-specific anomalies.
2. **Replaced linear summation with rank-based non-linear scaling of signal components.** — Summing raw signals often allows high-variance components to dominate the ranking. Using cross-sectional ranks for each component before combination ensures equal contribution and reduces signal noise.
3. **Adjusted the time-series correlation and reversal windows to 20 and 3 bars respectively.** — Shorter windows decouple the signal from crowded medium-term momentum bands and improve responsiveness to immediate microstructure changes, addressing the high turnover and signal lag.


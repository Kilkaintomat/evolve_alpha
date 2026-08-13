# Factor `7262a24e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f128b542`; explore=`ff1b2fa1`; inspirations=`fcc75cf5`, `558fb34b`

## Why this mutation
This model integrates volume-price interaction and macro-contextual regime-filtering to improve the signal's information horizon and reduce reliance on static price-only momentum. By replacing the brittle 10-day lag with a longer, decay-smoothed window and incorporating USDRUB dynamics, we stabilize the ranking while directly addressing the poor recency performance observed in the parent lineage.

## Insights used
- strategy_mutation
- mechanism_diversification
- policy_bias_optimization
- turnover_reduction

## Concrete changes from the parent
1. **Incorporated macro-regime filtering by multiplying the core signal with the sign of the 20-day USDRUB return.** — Integrating exogenous macro trends (FX) helps adapt the internal ranking to the broader market regime, improving the rank_ic by aligning the signal with relevant volatility or risk-off episodes.
2. **Enhanced signal persistence by replacing short-window price-only signals with a volume-weighted, decay-smoothed operator.** — By incorporating turnover-weighted price dynamics and DECAYLINEAR smoothing, we reduce daily volatility, lower turnover, and better align the information horizon with realistic execution constraints.


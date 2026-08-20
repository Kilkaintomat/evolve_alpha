# Factor `b4a85371` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`83d67d60`; explore=`e4acf3d0`; inspirations=`91914eac`, `22a15158`

## Why this mutation
I am introducing a VWAP-close deviation component to capture intraday microstructure pressures, as suggested by the 'new_mechanism' insight. To mitigate the high signal turnover and improve the recency-weighted Martin ratio, I am increasing the EMA smoothing window and shortening lookbacks for microstructure components to improve responsiveness without excessive churn.

## Insights used
- turnover_optimization
- mechanism_design
- new_mechanism
- signal_refinement

## Concrete changes from the parent
1. **Integrated a VWAP-close deviation component (ZSCORE((c - vwap) / c)) to capture intraday liquidity absorption pressures.** — This adds a direct microstructure signal that complements the Corwin-Schultz and Amihud ratios, diversifying the alpha source and potentially improving execution-related predictability.
2. **Shortened the lookback periods for microstructure proxies (Corwin-Schultz and Amihud) from 60 to 20 days.** — This increases sensitivity to recent microstructure shifts, allowing the alpha to react faster to transient liquidity changes which often drive short-term price reversals.
3. **Increased the EMA smoothing window from 30 to 45 days and replaced the linear regime filter with a tanh function scaled by 5.0.** — Increasing the smoothing window directly addresses the high signal_turnover_ann and factor_autocorr_raw, while the tanh-based regime filter provides a more stable, non-saturated participation mechanism.


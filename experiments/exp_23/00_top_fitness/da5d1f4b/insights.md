# Factor `da5d1f4b` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`8c148e5c`; explore=`e33e220b`; inspirations=`ba275127`, `ead5b795`

## Why this mutation
The current model suffers from high turnover and signal churn despite strong PnL performance. I am refining the signal integration by increasing the final smoothing window to reduce turnover and adding a dividend-yield component to improve fundamental signal quality.

## Insights used
- turnover_optimization: High factor_autocorr_raw (0.955) and signal_turnover_ann (56.2) suggest excessive rebalancing costs. The EMA(10) smoothing is too aggressive; increasing the EMA window will reduce turnover and improve net fitness.
- new_mechanism: Integrate a 'dividend-seasonality' component using the div_yield field shifted by 252 bars. This exploits structural payout patterns without adding high-frequency noise or turnover.

## Concrete changes from the parent
1. **Increase final EMA smoothing window from 10 to 20 days.** — Increasing the smoothing window reduces the sensitivity to daily noise, thereby decreasing signal turnover and improving the net fitness by reducing the turnover regularizer penalty.
2. **Add a lagged dividend yield component to the signal.** — Integrating dividend yield (shifted by 252 days to avoid lookahead) adds a structural, low-turnover fundamental anchor to the signal, which helps diversify the alpha sources and improve signal persistence.


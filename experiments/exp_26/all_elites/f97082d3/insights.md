# Factor `f97082d3` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`118a7db1`; explore=`ff05fe68`; inspirations=`31e8b761`, `892fab0c`

## Why this mutation
The previous implementation suffered from excessive turnover due to a high-frequency microstructure signal without sufficient smoothing or decay-based persistence. This revision introduces a 20-day EMA to replace the 5-day TS_MEAN, adds a Parkinson volatility dampener to improve stability during high-volatility regimes, and uses ZSCORE normalization to align component contributions. These changes target the identified trade-off between microstructure signal capture and turnover-related fitness decay.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (276) significantly penalizes fitness via turnover_reg (0.69). Strategy currently lacks sufficient smoothing. Apply DECAYLINEAR or EMA to the final factor to reduce churn and improve net PnL.
- [mechanism_expansion][beneficial][high]: The current factor combines VWAP pressure and 1-day reversal. Introduce a new mechanism like 'Parkinson range volatility' or 'High-Low spread' to capture regime-dependent microstructure effects, reducing correlation with existing components.
- [parameter_optimization][rigid][medium]: The factor uses a hardcoded 0.5 multiplier for the reversal component. This arbitrary weighting ignores cross-sectional variance. Use ZSCORE on individual components before summation to ensure balanced contribution from pressure and reversal.

## Concrete changes from the parent
1. **Replaced the 5-bar TS_MEAN pressure smoother with a 20-bar EMA to enforce signal persistence and reduce turnover cost.** — High turnover (276.1) was eroding fitness via the regularizer. A longer-span EMA provides smoother signal updates, essential for reducing daily reshuffling and preserving fitness.
2. **Integrated a Parkinson volatility dampener (High/Low range) to scale signals during high-volatility regimes.** — Microstructure signals are often drowned out by noise during high volatility; dampening the factor by the rolling range improves signal quality and consistency (Martin ratio).
3. **Normalized all signal components using ZSCORE before combining them to balance contributions.** — Hardcoded weights failed to account for cross-sectional variance. Normalizing components ensures that neither the pressure signal nor the reversal signal dominates purely due to scaling differences.


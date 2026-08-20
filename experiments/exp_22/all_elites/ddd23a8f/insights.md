# Factor `ddd23a8f` — how the LLM arrived at it

**Mutation archetype:** Hybrid: Guided Innovation and Refinement

**Parents:** exploit=`c6b6217f`; explore=`27333dbc`; inspirations=`c13bf00c`, `ea750b00`

## Why this mutation
The current factor is too slow and heavily penalized by turnover costs, despite strong t-stats; I am replacing the redundant 252-day high anchor with a more responsive Amihud-style liquidity proxy and applying a regime-aware volatility filter to improve performance consistency across epochs.

## Insights used
- [strategy_mutation][harmful][high]: Factor is overly slow (autocorr 0.967) and penalized by turnover_reg (0.118). Reduce EMA window or use shorter-term components to decrease signal lag and improve sensitivity.
- [strategy_mutation][beneficial][high]: Introduce a macro-conditioned tilt by multiplying signal components by recent Brent or USDRUB returns to capture regime-specific cross-sectional behaviors.

## Concrete changes from the parent
1. **Replaced the redundant 252-day high anchor with a liquidity-based Amihud-style proxy.** — High style correlation (0.698) suggests signal redundancy; liquidity-based factors provide an independent alpha source that reduces total portfolio correlation.
2. **Applied dynamic volatility scaling using a shorter lookback window combined with USDRUB macro-conditioning.** — Static scaling fails during regime shifts; macro-conditioning the signal with FX trends captures behavioral sensitivity to market-wide risk, improving consistency across epochs.
3. **Optimized smoothing windows by shifting from a 90-day decay to a faster 45-day adaptive window.** — Excessive smoothing was creating an overly slow signal (autocorr 0.967) that incurred high turnover penalties; shortening the decay horizon improves sensitivity without collapsing the signal into noise.


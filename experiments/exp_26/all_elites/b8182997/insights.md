# Factor `b8182997` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`03562906`; explore=`63e90003`; inspirations=`17228ac6`, `361b3515`

## Why this mutation
This mutation targets turnover and signal freshness by reducing the EMA smoothing window and enhancing the microstructure component with Amihud-weighted reversion. By incorporating a more robust regime-aware macro filter, the model gains structural adaptability and reduces reliance on stale momentum dynamics.

## Insights used
- [strategy_mutation][beneficial][medium]: The macro_gate (RANK of USD/RUB trend) effectively reduces signal exposure during FX volatility, but relies on a simple 60-day window. Integrate Brent or RUONIA trends to improve regime-switching robustness.
- [strategy_mutation][beneficial][medium]: The micro_reversion (close/vwap - 1) is a standard mean-reversion signal. Introduce an Amihud liquidity interaction term to weight this signal by how easily the price can be pushed away from VWAP.
- [threshold_tuning][fragile][medium]: Factor autocorrelation (0.919) is high, indicating slow turnover but potential stagnation. Reduce the EMA smoothing window of the final rank from 5 to 3 to increase signal freshness.

## Concrete changes from the parent
1. **Integrated Brent crude price trend into the macro-regime gate.** — Diversifying macro conditioning beyond just USDRUB provides better regime identification, helping the model scale exposure during periods of high commodity sensitivity, which is critical for the MOEX environment.
2. **Weighted microstructure mean-reversion with an Amihud liquidity interaction term.** — Weighting the close-to-VWAP mean-reversion by liquidity (Amihud) ensures that price deviations are only traded when they represent meaningful institutional friction rather than noise, improving signal reliability.
3. **Reduced final rank EMA smoothing window from 5 to 3.** — Shortening the smoothing window improves signal freshness and reduces the stagnation implied by the high factor autocorrelation, allowing the model to adapt more quickly to recent cross-sectional shifts.


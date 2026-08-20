# Factor `0f3cfc30` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f128b542`; explore=`558fb34b`; inspirations=`fcc75cf5`, `4a47e48d`

## Why this mutation
This model addresses high turnover and poor beta-neutral performance by incorporating VWAP-price divergence and macro-risk conditioning. By replacing triple-smoothed SMA with a decay-weighted liquidity-adjusted signal, we improve both responsiveness and stability.

## Insights used
- Introduce a macro-conditioned tilt using 'usdrub' or 'brent' changes.
- Incorporate VWAP-based price pressure (close vs VWAP) to capture intraday execution friction.
- Introduce DECAYLINEAR or EMA to smooth the ranking and improve path stability.

## Concrete changes from the parent
1. **Integration of VWAP-price divergence as a microstructure signal.** — VWAP divergence captures intraday liquidity imbalances better than raw volume rank, providing a structural alpha source that is less crowded than standard momentum.
2. **Macro-conditioning via USDRUB trend.** — Integrating exogenous FX context helps neutralize sector-level biases and improves the factor's alignment with market-wide risk regimes.
3. **Implementation of DECAYLINEAR for signal smoothing.** — Reduces turnover by dampening noise, shifting from high-frequency churn to a more stable, information-rich ranking.


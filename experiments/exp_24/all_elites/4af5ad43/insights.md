# Factor `4af5ad43` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`752dd0fe`; explore=`8a90f8b8`; inspirations=`f6b662a2`, `0c297c49`

## Why this mutation
This model synthesizes a microstructure-based price divergence signal with regime-aware macro-conditioning to move beyond the highly correlated momentum style of the parent. By incorporating USDRUB-trend residuals and volume-acceleration, we aim to capture macro-driven liquidity shifts while reducing the turnover penalty through EMA smoothing.

## Insights used
- High factor_autocorr_raw (0.950) vs manual turnover (58.7) indicates the signal is too slow, wasting PnL on costs. Reduce the 20-day smoothing window (TS_MEAN) to increase signal responsiveness.
- The negative b2_net_pnl (-0.0983) suggests the raw divergence signal struggles with market residuals. Residualize the 'divergence' factor by subtracting a market-beta adjustment using REGBETA.
- Market-residual return is key. Integrate macro-conditioning (USDRUB or Brent trends) to create a regime-aware factor that moves beyond simple price-based momentum.

## Concrete changes from the parent
1. **Implemented market and FX-beta residualization for the divergence signal using REGBETA.** — Residualizing the signal against both market returns and USDRUB changes isolates stock-specific alpha from macro-beta exposure, which historically improved book performance and reduced style correlation.
2. **Replaced simple mean-based smoothing with EMA and added volume-acceleration to identify liquidity-driven price reversals.** — EMA improves signal responsiveness to recent price shocks, while the volume-acceleration term helps filter out trend exhaustion, reducing reliance on long-lookback windows that lead to high turnover costs.


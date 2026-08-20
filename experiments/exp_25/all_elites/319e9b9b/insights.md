# Factor `319e9b9b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`2b6d91ef`; explore=`a5c24f59`; inspirations=`d2521ab1`, `cd906b01`

## Why this mutation
I am replacing the liquidity-conditional residualization with a more responsive mechanism based on Parkinson volatility and short-term price pressure. This addresses the sluggishness (high autocorrelation) and poor short-term responsiveness identified in the parent metrics, while maintaining the volatility-adjusted risk management.

## Insights used
- [strategy_mutation][beneficial][high]: The current mechanism uses turnover to residualize returns. Since turnover is a liquidity proxy, try replacing REGBETA(ret, turnover) with a volatility-adjusted momentum factor using high/low range (Parkinson vol).
- [threshold_tuning][fragile][medium]: Factor autocorrelation is 0.948, indicating extreme stability but sluggishness. Reducing the EMA window from 20 to 5-10 bars will increase sensitivity and improve the RankIC decay horizon.
- [strategy_mutation][beneficial][high]: Turnover regularizer is high (significantly impacts fitness). Shift from liquidity-based residualization to macro-conditioned tilts (e.g., USDRUB sensitivity) to provide signal diversity and reduce turnover-related penalties.

## Concrete changes from the parent
1. **Replaced REGBETA residualization with a combined Parkinson-volatility-scaled momentum and price-pressure signal.** — Residualizing on turnover was effectively creating noise or sluggishness; replacing it with Parkinson range volatility (high/low) provides a more robust intraday risk-estimate that captures order-flow exhaustion, reducing reliance on turnover-dependent metrics.
2. **Decreased EMA and rolling window lengths from 20 to 10.** — Lowering the window length increases signal responsiveness to capture short-term alpha, directly addressing the high autocorrelation and sluggish RankIC decay observed in the parent.
3. **Introduced USDRUB trend as a macro-conditioning factor.** — Integrating exogenous macro data helps diversify the signal beyond pure microstructure anomalies, reducing style correlation and potentially improving the fitness by providing a unique regime-sensitive component.


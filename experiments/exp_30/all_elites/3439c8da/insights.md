# Factor `3439c8da` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f409f5c4`; explore=`5d94029f`; inspirations=`82579af3`, `0e908435`

## Why this mutation
This model shifts from simple price-volume correlation to a structural microstructure mechanism (VWAP vs Close divergence) to capture liquidity-driven alpha while incorporating decay to reduce signal churn. By integrating market-neutralization via IMOEX return subtraction, the factor addresses the high turnover and beta sensitivity issues identified in the parent programs.

## Insights used
- Current signal turnover (1942) is excessively high, causing a 4.85 penalty. Introduce DECAYLINEAR or EMA to smooth the factor and lower autocorrelation, reducing transaction cost drag.
- Consider volume-weighted price residuals (VWAP vs close) instead of correlation. VWAP-based signals often capture institutional liquidity pressure, providing a structurally different alpha source.
- Integrate market-wide context (IMOEX/RUONIA) to neutralize the factor's beta sensitivity, as current b2_net_pnl (-0.76) indicates failure to isolate pure stock-specific alpha.

## Concrete changes from the parent
1. **Implemented a liquidity-driven VWAP-to-Close deviation factor with exponential smoothing to enhance signal persistence.** — VWAP-to-Close deviation captures institutional execution pressure, which is a structural anomaly distinct from simple momentum; smoothing reduces turnover costs by filtering noise.
2. **Applied market-residualization by subtracting the beta-weighted IMOEX return from the asset return dynamics.** — Neutralizing market beta is essential to ensure the factor captures stock-specific alpha, improving the RankIC profile and isolation of the target residual return.


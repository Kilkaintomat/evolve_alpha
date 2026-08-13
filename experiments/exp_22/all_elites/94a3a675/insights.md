# Factor `94a3a675` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`50543880`; explore=`ac1318de`; inspirations=`15279d1a`, `924066da`

## Why this mutation
This model synthesizes the high-conviction abnormal volume mechanism from Parent 1 with the intraday price-range dynamics of Parent 2, while incorporating beta-neutral residualization to improve idiosyncratic signal capture. The introduction of a 20-day decay window and ZSCORE normalization addresses the turnover and noise issues identified in the lineage, fostering a more robust, stable mechanism.

## Insights used
- strategy_mutation [harmful] [high]: High factor_autocorr_raw (0.976) indicates extreme persistence. The alpha is too slow to react to microstructure shifts. Reduce the DECAYLINEAR window or replace with a faster responsive operator.
- mechanism_design [beneficial] [high]: Current mechanism is a reversal-momentum hybrid that churns excessively (factor_autocorr_raw=0.021). Introduce a volume-weighted mechanism (e.g., VWAP vs Close) to capture institutional flow accumulation.
- strategy_mutation [harmful] [high]: The negative b2_net_pnl (-0.36) suggests the factor fails to capture idiosyncratic alpha. Introduce a beta-residualized term using the mkt_ret provided in the input to improve orthogonality.

## Concrete changes from the parent
1. **Implemented a beta-residualized return component using trailing OLS OLS regression.** — Residualizing returns against market returns removes systemic beta exposure, forcing the alpha to capture stock-specific idiosyncratic signals, which directly addresses the negative B2_net_pnl performance in the lineage.
2. **Replaced simple price range ratios with ZSCORE-normalized volume-weighted microstructure indicators.** — ZSCORE normalization limits the influence of outliers in price ranges and turnover, ensuring the signal is more robust over time; volume-weighting the liquidity indicators helps separate institutional flow from retail noise.
3. **Adjusted temporal smoothing using DECAYLINEAR(20) to balance signal responsiveness with turnover reduction.** — A 20-day window provides enough memory to suppress intraday volatility while remaining responsive enough to microstructure regime shifts, reducing the churn that plagued previous iterations.


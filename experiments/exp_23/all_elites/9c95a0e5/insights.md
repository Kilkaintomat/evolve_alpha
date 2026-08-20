# Factor `9c95a0e5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`59f63c06`; explore=`0a29ef8a`; inspirations=`9e3f0d53`, `baec2f44`

## Why this mutation
I synthesized the robust recency logic of the high-price IMAX mechanism with liquidity-conditional filtering and beta-residualization to improve both alpha quality and turnover stability. This hybrid approach addresses the high-churn failure of the second parent while leveraging the structural reliability observed in the first.

## Insights used
- Factor uses high-price recency (IMAX), resulting in high autocorrelation (0.944). Introduce volatility-adjustment by scaling with TS_STD(high, 60) to capture regimes where high-price breakouts carry more informational weight.
- The current factor relies on simple intraday price-volume pressure (GTJA#111). While style_max_corr is low (0.039), the signal_turnover_ann is too high (203.5), causing a massive turnover penalty. Replace intraday pressure with longer-horizon liquidity-beta interactions.
- B2_net_pnl (-0.1799) is negative, indicating the factor fails to capture non-market risk-adjusted returns effectively. Incorporate residualizing against IMOEX returns using REGBETA to isolate idiosyncratic alpha.

## Concrete changes from the parent
1. **Integrated a volatility-adjusted breakout signal using IMAX normalized by TS_STD, and residualized against market returns.** — Normalizing the high-price recency by volatility ensures that signals are not just capturing noise in high-volatility regimes, while REGBETA-based residualization removes undesirable market exposure, improving the beta-neutral book performance.
2. **Introduced liquidity-weighting using daily turnover ratios to filter out microstructure noise and prioritize robust price signals.** — By scaling the signal by relative volume, we focus alpha generation on names where price action is validated by institutional flow, effectively reducing the noise that plagued previous high-turnover iterations.


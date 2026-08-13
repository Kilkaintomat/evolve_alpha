# Factor `5f609327` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`59f63c06`; explore=`4375fe88`; inspirations=`9e3f0d53`, `baec2f44`

## Why this mutation
I synthesized the robust IMAX-based recency mechanism from Parent 1 with the price-volume interplay suggested by Parent 2's insights. By combining a normalized recency signal with a volume-weighted pressure proxy and applying exponential smoothing, I expect to improve both rank stability and risk-adjusted PnL.

## Insights used
- strategy_mutation[beneficial][high]: Factor uses high-price recency (IMAX), resulting in high autocorrelation (0.944). Introduce volatility-adjustment by scaling with TS_STD(high, 60) to capture regimes where high-price breakouts carry more informational weight.
- mechanism_design[beneficial][high]: Incorporate price-volume divergence by comparing the closing price to the VWAP directly.
- strategy_mutation[beneficial][medium]: Current price-high logic ignores relative momentum context.

## Concrete changes from the parent
1. **Integrated a volatility-adjusted recency signal using IMAX and TS_STD.** — Normalizing the high-price recency by rolling volatility prevents the factor from over-reacting to stable, low-volatility regimes and emphasizes breakout regimes where informational signal is stronger.
2. **Incorporated price-volume divergence via relative close-to-vwap pressure.** — Adding (close/vwap - 1) captures intraday execution pressure, acting as a structural complement to the long-term price recency.
3. **Applied EMA smoothing to the final factor.** — Smoothing the output reduces daily rank churn, lowering turnover costs and improving the rank autocorrelation towards the target >0.9 range.


# Factor `8a7cf311` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8e5c9d38`; explore=`0a29ef8a`; inspirations=`59f63c06`, `baec2f44`

## Why this mutation
This evolution synthesizes the price-volume interplay mechanism from Parent 2 with the robust residual momentum framework of Parent 1. We introduce a VWAP-deviation signal conditioned by a liquidity-weighted volatility cap, effectively reducing turnover and improving signal stability in accordance with program insights.

## Insights used
- [strategy_mutation][beneficial][high]: Diversify by introducing a price-volume interplay mechanism like VWAP-deviation (close/vwap) to capture microstructure inefficiencies
- [turnover_optimization][fragile][high]: Shift to a slower mechanism using decaying averages over 20-60 bars to reduce signal churn.
- [strategy_mutation][beneficial][high]: Incorporate a rank-based smoothing or an EMA on the final factor output to stabilize positions and lower transaction costs

## Concrete changes from the parent
1. **Integrated a VWAP-deviation mechanism with decay-linear smoothing to capture microstructure inefficiencies.** — Replacing fixed-window price dispersion with a price-to-VWAP ratio captures intraday pressure dynamics, while decay-linear smoothing suppresses noisy high-frequency churn, leading to lower signal turnover.
2. **Implemented cross-sectional liquidity-beta volatility normalization.** — Scaling the factor by idiosyncratic volatility (estimated via residualization) prevents outlier-driven turnover and stabilizes the ranking, which is critical for maintaining consistency in long-only book construction.


# Factor `6bce7b3f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fe15c2c0`; explore=`76d0f5c9`; inspirations=`cc7bf032`, `420f72f4`

## Why this mutation
The proposed factor synthesizes a price-volume interplay mechanism by calculating the deviation of close price from VWAP and smoothing this signal with an EMA to reduce turnover, replacing the high-churn, cap-weighted momentum logic found in parents. This approach integrates liquidity-conditioned anomaly detection while leveraging macro-context through a trailing correlation with USDRUB, aiming for structural persistence over mere price-trend exploitation.

## Insights used
- High signal turnover (157.2) is severely penalizing fitness (turnover_reg: 0.393). Use DECAYLINEAR or EMA on the factor output to smooth the signal and reduce daily portfolio churn.
- The current mechanism uses `r * cap`, which is a market-cap weighting of returns. This is likely causing the high turnover. Replace `cap` with `volume` or `turnover` to capture liquidity-based anomalies instead.
- Explore price-volume interplay by utilizing `vwap` deviation (`close/vwap - 1`) instead of raw returns to isolate intraday pressure signals which are less prone to style-crowding.

## Concrete changes from the parent
1. **Replaced short-term price-max momentum with a VWAP-deviation momentum factor smoothed by EMA.** — VWAP deviation captures relative price pressure and microstructure inefficiencies better than raw price-max windows. Smoothing with EMA preserves signal persistence while significantly curbing excessive turnover.
2. **Introduced liquidity-weighting using volume-turnover interaction instead of market-cap.** — Market-cap weighting often leads to volatility and style-crowded portfolio structures. Liquidity-based scaling ensures the factor prioritizes names where volume-price signals are most reliable.


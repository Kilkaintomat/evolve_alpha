# Factor `b12ab16d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a71762e7`; explore=`20a3793c`; inspirations=`cc7bf032`, `fe15c2c0`

## Why this mutation
This model blends the structural price-range approach of Parent 1 with the volume-price interplay mechanism from Parent 2, while incorporating a VWAP-based intraday pressure signal to improve market-residual RankIC. We apply a 20-day smoothing window to reduce excessive signal turnover and enhance the information decay horizon, effectively addressing the style crowding and fragility noted in the parent metrics.

## Insights used
- The current factor acts as an Aroon-like volatility range indicator (autocorr 0.93). The high autocorrelation is crowding style niches. Introduce non-linear price-volume interplay to improve the information decay horizon (currently 40 bars).
- The factor ignores intraday microstructure. Use (close - vwap) / vwap to capture potential intraday price pressure, which provides a different anomalous source than the 30-day range high/low.
- The factor ignores 'vwap' and 'turnover' ratios. Incorporating VWAP-to-close deviation could provide a more robust proxy for intraday price pressure than H/V correlation alone.

## Concrete changes from the parent
1. **Introduced a hybrid signal combining price-range volatility with intraday price-to-VWAP deviation.** — By combining structural range information (high-low) with micro-level price pressure (vwap-close), we create a composite factor that captures both slow momentum and short-term mean reversion, reducing sensitivity to purely volatility-based regimes.
2. **Added a 20-day smoothing window (EMA) to the final factor calculation.** — Excessive turnover in parent models often stemmed from high-frequency noise in raw indicators. Smoothing the signal stabilizes the ranking and reduces transaction costs, which improves net fitness after regularizers.


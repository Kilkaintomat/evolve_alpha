# Factor `c8d95462` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e3f0d53`; explore=`4375fe88`; inspirations=`59f63c06`, `8e5c9d38`

## Why this mutation
This model blends the persistent channel-based structure of Parent 1 with the price-volume interplay mechanism derived from Parent 2. To address the identified high style correlation and excessive turnover, I introduced a liquidity-normalized VWAP-price divergence metric, smoothed with a decay function to improve rank persistence.

## Insights used
- [strategy_mutation][beneficial][high]: The 30-bar channel logic is a common reversal/momentum blend. Replace with a liquidity-aware mechanism, like the Amihud ratio (abs_ret / value) to capture microstructure-driven risk premia.
- [threshold_tuning][beneficial][medium]: Current factor_autocorr_raw (0.893) is too high, leading to excessive turnover costs (84.8 ann turnover). Introduce a smoothing EMA or DECAYLINEAR to improve persistence and reduce churn.
- [mechanism_design][beneficial][high]: Incorporate price-volume divergence by comparing the closing price to the VWAP directly. Ratioing (close / vwap) - 1 can act as a pressure proxy, potentially outperforming pure correlation.

## Concrete changes from the parent
1. **Implemented a liquidity-normalized VWAP-price pressure signal, replacing the simple price channel.** — Using (Close/VWAP) - 1 captures immediate market microstructure pressure. Normalizing this by a volume-based denominator makes the signal more robust across different liquidity regimes, directly addressing the style correlation issue.
2. **Applied DECAYLINEAR smoothing to the final signal calculation.** — The original model suffered from high signal turnover. Applying a 10-bar linear decay to the cross-sectional score forces a smoother transition between bars, increasing rank autocorrelation and reducing daily execution costs.


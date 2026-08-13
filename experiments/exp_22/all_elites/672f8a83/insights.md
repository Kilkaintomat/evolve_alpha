# Factor `672f8a83` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`420f72f4`; explore=`cc7bf032`; inspirations=`a71762e7`, `63e56bc4`

## Why this mutation
I am replacing a purely binary price-based factor with a liquidity-conditioned, volatility-normalized microstructure signal. By combining volume-weighted momentum with risk normalization, the factor shifts away from generic style clusters while improving responsiveness to recent regime changes.

## Insights used
- The current factor (low/close) is too volatile and churns excessively (turnover_ann=269.6). Use a time-series smoother like EMA or DECAYLINEAR to reduce signal noise and turnover.
- Incorporate volume-weighting. Use 'value' or 'volume' data to condition the 'low/close' ratio, focusing on liquidity-validated price movements to avoid trading at spurious price levels.
- Introduce a volatility normalization (e.g., divide by TS_STD) to scale the signal by risk, improving consistency across regimes.

## Concrete changes from the parent
1. **Integration of liquidity-conditioned price signals with volatility scaling.** — Using Volume/Value as a denominator weights the price action by market conviction, and dividing by trailing volatility ensures that the factor does not over-allocate to high-volatility, low-quality regimes.
2. **Application of a 20-day decay-weighted moving average for noise reduction.** — Replacing raw daily ratios with smoothed, decay-weighted signals drastically reduces turnover and improves signal persistence, directly addressing the churn identified in Parent 1.


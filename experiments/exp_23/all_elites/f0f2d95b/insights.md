# Factor `f0f2d95b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e3f0d53`; explore=`d1435f29`; inspirations=`59f63c06`, `8e5c9d38`

## Why this mutation
This mutation transitions from a high-turnover, price-only IMAX mechanism to a smoothed, volume-integrated signal. By incorporating VWAP deviation and applying DECAYLINEAR smoothing, we reduce churn and improve structural robustness to address the high turnover regularizer identified in Parent 2.

## Insights used
- strategy_mutation
- threshold_tuning

## Concrete changes from the parent
1. **Integration of price-volume interaction by scaling IMAX-derived signal with VWAP deviation.** — Volume-weighted anomalies help distinguish between genuine liquidity-driven moves and noise; adding (close/vwap - 1) provides a microstructure-aware signal component.
2. **Application of time-series decay to smooth signal outputs over a longer horizon.** — Using DECAYLINEAR smoothing replaces the brittle, high-churn IMAX window, increasing persistence and lowering turnover costs.


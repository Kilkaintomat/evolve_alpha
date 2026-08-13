# Factor `be08b9aa` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`412d13d1`; explore=`66798ee6`; inspirations=`3e2c0f94`, `9e17db4e`

## Why this mutation
The existing factor suffers from excessive persistence (autocorrelation 0.989) and style crowding. This mutation introduces an independent liquidity-adjusted intraday pressure signal (VWAP deviation) and a volatility-scaled momentum component to break the current style-crowding while increasing responsiveness.

## Insights used
- strategy_mutation [beneficial] [high]: High factor_autocorr_raw (0.989) indicates excessive persistence.
- style_diversification [harmful] [high]: Style_max_corr (0.894) is high, suggesting the factor is a momentum-liquidity hybrid clone.
- new_mechanism [beneficial] [high]: Integrate volume-weighted average price (VWAP) deviation from close as a proxy for intraday pressure.

## Concrete changes from the parent
1. **Integrated an intraday pressure signal based on the deviation of close price from VWAP.** — Adding a microstructure-based pressure signal helps diversify away from pure price-momentum trends, reducing the style-max correlation and capturing transient liquidity-driven alpha.
2. **Replaced the high-autocorrelation EWM smoothing with a more responsive 5-day decay window.** — Shortening the decay window forces the factor to discard stale information faster, reducing autocorrelation and improving the responsiveness to short-term market regime shifts.
3. **Added risk-parity scaling using an inverse 20-day Parkinson Volatility denominator.** — By scaling signals by the inverse of their realized volatility, we prioritize stable trends and reduce exposure to high-volatility lottery stocks which are prone to drawdown.


# Factor `3950e125` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`96cf0863`; explore=`d84ffe63`; inspirations=`b0bd85d0`, `cd906b01`

## Why this mutation
The current factor suffers from high autocorrelation (0.979) and high signal stagnation, leading to excessive turnover-driven penalties. By tightening the smoothing window and introducing Parkinson volatility-range normalization as a filter, we increase signal responsiveness and risk-adjusted ranking accuracy.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.979, indicating excessive stagnation.
- [strategy_mutation][beneficial][high]: Signal relies on simple close/vwap divergence. Strategy: incorporate high-low range (Parkinson vol) to measure intraday volatility pressure as a predictor of mean reversion.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 20 to 10 to improve signal responsiveness.** — High autocorrelation prevents the signal from reflecting recent regime shifts. Reducing the window forces the signal to discard outdated information faster, lowering the stagnation penalty.
2. **Replaced simple price-pressure with a volatility-normalized component using the daily high-low range (Parkinson volatility).** — Simple mean reversion to VWAP is prone to noise. Normalizing by the daily range captures intraday volatility scaling, effectively filtering out low-conviction movements.


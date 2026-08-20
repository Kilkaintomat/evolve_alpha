# Factor `2d9b0ded` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`96cf0863`; explore=`d84ffe63`; inspirations=`b0bd85d0`, `8723f1ad`

## Why this mutation
I am introducing a volatility-normalized reversal signal that uses Parkinson range volatility instead of simple VWAP divergence to better capture intraday pressure. This replaces the noisy signal with a robust range-based measure, while simultaneously applying a non-linear log transform to the Amihud liquidity filter to improve signal quality.

## Insights used
- Factor autocorrelation is 0.979, indicating excessive stagnation. Strategy: reduce DECAYLINEAR window below 20 or replace with a faster moving average to improve responsiveness and signal decay.
- Liquidity weighting using Amihud ratio (1.0 / (1.0 + mean(amihud))) is currently dominant. Strategy: try non-linear transformations like LOG(1+amihud) to better isolate liquidity premium from noise.
- Signal relies on simple close/vwap divergence. Strategy: incorporate high-low range (Parkinson vol) to measure intraday volatility pressure as a predictor of mean reversion, replacing simple vwap divergence.

## Concrete changes from the parent
1. **Replaced simple VWAP divergence with Parkinson range-based volatility normalization; specifically calculated (log(high/low)^2) scaled by intraday trend.** — Parkinson volatility is a more efficient estimate of intraday price range than simple close-vwap deviations, reducing noise and better identifying regime-dependent mean reversion opportunities.
2. **Applied logarithmic dampening to the Amihud liquidity filter; specifically replaced 1.0/(1.0+amihud) with 1.0/log(1.0 + 1000*amihud).** — Standard inverse Amihud weighting often over-penalizes moderate liquidity deviations; a log-transform smooths the impact, allowing the alpha to maintain higher coverage without succumbing to noise.
3. **Reduced smoothing decay window; specifically decreased DECAYLINEAR from 20 to 12 bars.** — Reducing the decay window lowers signal autocorrelation below the 0.9 stall threshold, forcing the model to capture more transient alpha while reducing the stagnation penalty.


# Factor `286e54e2` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e337585`; explore=`a7f8ebad`; inspirations=`a8dac2d4`, `a663b3c6`

## Why this mutation
The current factor suffers from extreme style crowding and high turnover-related costs due to over-reliance on trend-following signals. I am reinventing the microstructure component by replacing simple gap and trend quality with a Parkinson-based range volatility divergence and a turnover-filtered gap-fill mechanism to better isolate microstructure alpha from style-crowded beta.

## Insights used
- The signal has high rank autocorrelation (0.962) and high turnover-related cost (0.124). The current DECAYLINEAR(10) is too slow; mutation should reduce the decay window or introduce a faster reversal component.
- Style correlation (0.896) indicates the factor is a near-clone of existing momentum/reversal strategies. Mutation must replace the linear combination with a non-linear interaction or a new liquidity-based feature.
- The trend_quality component uses a simple 20-day mean/std ratio. Replacing this with the Parkinson range volatility (high/low) may offer a more robust measure of path quality and microstructure efficiency.

## Concrete changes from the parent
1. **Replaced simple trend-following components with a Parkinson-range volatility divergence signal.** — Simple trends contribute to style crowding. Using the relative difference between short-term and long-term Parkinson volatility (range-based) isolates idiosyncratic path quality without being a direct clone of momentum.
2. **Introduced a turnover-conditioned gap-fill logic for overnight sentiment.** — Filtering overnight gaps by the prior day's turnover prevents retail noise from dominating the signal, improving the information-to-noise ratio in microstructure anomalies.
3. **Reduced the DECAYLINEAR smoothing window to 5 bars.** — The previous 10-bar window was too slow for the alpha horizon, leading to high autocorrelation and IC decay. A 5-bar window forces faster turnover but captures more meaningful intraday alpha.


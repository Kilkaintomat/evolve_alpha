# Factor `56d2ed3c` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`71884152`; explore=`d1e10707`; inspirations=`7d7e9a87`, `59ea35d9`

## Why this mutation
This evolution synthesizes high-fitness price-volume divergence mechanisms with liquidity-adjusted normalization to improve turnover and tail performance. By replacing raw price momentum with volume-weighted VWAP-close divergence, we improve the signal's information quality while reducing its reliance on redundant price-only markers.

## Insights used
- The current factor has high signal turnover (138.3). Replace short-term TS_RANK windows (3-15) with longer-horizon decays and slower trend-following indicators to reduce turnover and improve turnover-adjusted fitness.
- Shift from pure price/volume rank-correlations to volume-price divergence signals, such as VWAP versus close price.
- Introduce a volatility-scaling term (e.g., divide by TS_STD) to stabilize the signal's output.

## Concrete changes from the parent
1. **Replaced short-term rank-based signal with a volume-weighted VWAP-close divergeance metric, smoothed by a longer-horizon decay.** — This change shifts the alpha mechanism from noise-prone short-term price ranks to a structural indicator of execution pressure (VWAP vs close) weighted by volume, which historically improves RankIC stability and reduces signal turnover.
2. **Incorporated a volatility-based stabilizer by dividing the signal by a trailing 20-day standard deviation.** — Volatility-scaling reduces the impact of extreme price spikes and stabilizes the signal in varied regimes, directly addressing the negative Martin ratio and improving tail performance.


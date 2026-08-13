# Factor `e46cd16f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5e18336`; explore=`b304dd98`; inspirations=`8c375afa`, `06010277`

## Why this mutation
The signal was sluggish and overfit to static autocorrelation. By introducing a path-quality measure (Parkinson range volatility) and sharpening the flow-liquidity interaction, we create a more responsive and regime-aware mechanism that better captures intraday microstructure alpha while reducing the reliance on simplistic mean-reversion.

## Insights used
- The factor has excessive autocorrelation (0.995) and slow IC decay (15.5). This indicates the signal is too sluggish, leading to high turnover costs. Reduce the 40-bar DECAYLINEAR window.
- Integrate a trend-quality measure like 'price range volatility' (High-Low/Close) to condition the flow signal, helping to differentiate between institutional accumulation and noise-driven volatility.
- Introduce a cross-sectional product or non-linear interaction (e.g., pressure * sign(flow)) to capture regime-dependent price dynamics.

## Concrete changes from the parent
1. **Integrated a path-quality volatility measure using Parkinson range to normalize liquidity shocks.** — Parkinson volatility uses daily high/low to measure price dispersion, avoiding potential noise from open/close gaps; this makes the liquidity shock metric more robust to varying volatility regimes.
2. **Implemented a non-linear interaction between VWAP pressure and institutional flow.** — Combining pressure * sign(flow) captures whether institutional accumulation (flow) is aligned with intraday price pressure; this interaction acts as a regime-filter, helping to discard noise-driven volatility.
3. **Shortened the primary DECAYLINEAR smoothing window from 40 to 25 bars.** — Reducing the smoothing window directly addresses the excessive autocorrelation observed in lineage data, forcing the factor to react faster to recent institutional participation shifts.


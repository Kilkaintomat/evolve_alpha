# Factor `0ce3c517` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9e9d7c1d`; explore=`f2cc12a9`; inspirations=`9b364f3d`, `c643b932`

## Why this mutation
This mutation stabilizes the factor ranking by increasing lookback windows to reduce turnover and introduces a continuous institutional volume flow metric to replace the rigid binary momentum filter. By incorporating Parkinson range scaling directly into liquidity-divergence components, we refine the signal-to-noise ratio in high-volatility regimes.

## Insights used
- [turnover_reduction][beneficial][high]
- [strategy_mutation][beneficial][medium]
- [mechanism_expansion][beneficial][high]

## Concrete changes from the parent
1. **Increased EMA lookback windows from 120d to 252d for microstructure and residual trend metrics.** — Extending the window length reduces high-frequency signal noise and improves rank autocorrelation, thereby lowering turnover costs and enhancing the stability of the long-only book.
2. **Replaced binary abs_mom filter with a continuous institutional flow pressure metric.** — Replacing rigid filters with continuous measures preserves information about varying conviction levels, which smooths signal transitions and improves recency-weighted metrics.
3. **Integrated Parkinson range volatility dampening directly into the amihud_divergence calculation.** — Adaptive scaling within sub-components allows the factor to automatically de-prioritize liquidity shocks during volatile market regimes, preventing signal spikes that exacerbate turnover.


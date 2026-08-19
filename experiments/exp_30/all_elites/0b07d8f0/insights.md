# Factor `0b07d8f0` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`88afc093`; explore=`e01d99ff`; inspirations=`cf3b6caa`, `57160801`

## Why this mutation
The current residual momentum and Amihud approaches are suffering from high turnover and low cross-sectional IC. This mutation introduces a Parkinson-range vol-scaled liquidity reversal factor, which uses the high-low range to estimate microstructure noise while using turnover-weighting to ensure liquidity-sensitive execution, directly addressing the turnover and IC decay issues.

## Insights used
- [strategy_mutation][harmful][high]: The current factor uses a 60-bar rolling Amihud combined with FX trend. High turnover (147.4) and low IC (0.0013) suggest the signal-to-noise ratio is poor. Switch from Amihud to a price-volume discrepancy metric.
- [mechanism_design][fragile][medium]: The factor relies on raw residual returns. Incorporate Parkinson range volatility (high/low) to adjust for risk, potentially lowering the style_max_corr and providing a fresh source of alpha.
- [turnover_optimization][harmful][high]: Signal turnover is 553.0, far exceeding the efficient threshold of ~10x. The 60-bar TS_MEAN is failing to constrain churn. Introduce DECAYLINEAR or EMA to smooth ranking weights.

## Concrete changes from the parent
1. **Replaced Amihud with a Parkinson-range volatility-scaled reversal factor.** — Parkinson range (high/low) provides a more robust estimate of microstructure volatility than simple returns, helping to filter out noisy price movements that were previously leading to high turnover and low IC.
2. **Applied DECAYLINEAR smoothing to the signal generation process.** — DECAYLINEAR weighting gives more importance to recent information while providing smoother transitions than simple rolling means, effectively lowering signal turnover and reducing rank autocorrelation.


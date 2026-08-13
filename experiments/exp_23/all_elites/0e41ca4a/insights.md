# Factor `0e41ca4a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b0ef07e3`; explore=`3a7e6b39`; inspirations=`344fed6a`, `ee8aba9c`

## Why this mutation
The signal currently suffers from high turnover and negative Martin recency due to an overly reactive regime filter and gap-alpha weighting. This mutation introduces a non-linear sigmoid penalty for microstructure costs to smooth out illiquidity, and replaces the Parkinson regime gate with a more stable, slower-moving volatility filter to improve performance consistency across regimes.

## Insights used
- strategy_mutation: High turnover (51.1) relative to autocorrelation (0.945) suggests inefficient signal decay. The combination of DECAYLINEAR(21) and high-frequency gap alpha creates churn. Reduce gap alpha weight or increase decay window to 60.
- policy_bias_optimization: Negative martin_recency (-5.574) indicates unstable performance across time. The regime_gate (Parkinson/vol-based) is likely too reactive. Replace ZSCORE(vol_proxy) with a more stable threshold or use a longer window for vol-regime filtering.
- threshold_tuning: The spread_proxy (spread/median_val) is currently a penalty (-0.2 * RANK). Since it captures microstructure costs, use a non-linear sigmoid transform instead of simple RANK to penalize only the most illiquid/costly stocks.

## Concrete changes from the parent
1. **Replaced the linear RANK penalty for microstructure costs with a non-linear sigmoid transformation, applying a 5.0 steepness parameter.** — Linear ranking penalties treat all differences equally, causing unnecessary churn for stocks with minor liquidity variations. A sigmoid penalty targets only the extreme illiquid tail, reducing turnover in the mid-liquidity range.
2. **Increased decay window for gap_alpha and general signal smoothing, and replaced ZSCORE-based regime gate with a sigmoidal threshold.** — The previous ZSCORE-based gating was hypersensitive to volatility spikes, leading to regime instability. Using a sigmoid threshold on rolling volatility provides a smoother, more robust signal dampen-er.


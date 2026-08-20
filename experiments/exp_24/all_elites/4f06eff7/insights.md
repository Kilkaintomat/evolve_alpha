# Factor `4f06eff7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`89bf3595`; explore=`ccf2ccdc`; inspirations=`62849368`, `199b06df`

## Why this mutation
The refined factor integrates microstructure divergence with beta-residual decay smoothing to address high turnover and improve information consistency. By replacing raw divergence with a Z-scored, beta-neutralized, and decay-weighted component, the mechanism becomes both more robust to regime shifts and aligned with the benchmark metric.

## Insights used
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][medium]
- [strategy_mutation][beneficial][medium]

## Concrete changes from the parent
1. **Implemented beta-residualization of intraday price-volume divergence by subtracting the lagged market beta component; specifically used REGBETA to strip index exposure.** — This aligns the alpha signal with the target beta-residual performance metric, ensuring the factor captures specific stock alpha rather than index-tracking momentum.
2. **Standardized the divergence signal using rolling cross-sectional Z-scoring and increased volume-conviction smoothing; replaced raw divergence with ZSCORE(divergence) and applied a 20-bar decay window.** — Z-scoring ensures cross-sectional comparability across different volatility regimes, while the extended decay window curbs the signal turnover (currently penalized by the regularizer) and improves the information horizon.


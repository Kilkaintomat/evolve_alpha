# Factor `13629998` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`926bd9cd`; explore=`ef7179eb`; inspirations=`6225a488`, `1c407a9a`

## Why this mutation
I am combining the low-style-correlation trend-linearity mechanism of Parent 2 with a beta-residualization and volume-weighted confidence filter to stabilize performance and reduce style-crowding. This approach addresses the high turnover of the original mechanism by applying a decay-linear smoother and prioritizes signal quality over raw trend persistence.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_optimization

## Concrete changes from the parent
1. **Introduced beta-residualization of the price trend using the REGBETA op to remove market-wide movements, combined with volume-based trend weighting.** — Residualizing the trend ensures that the factor captures stock-specific price persistence rather than market beta, reducing cross-sectional noise and improving signal specificity.
2. **Applied DECAYLINEAR smoothing to the final factor output and integrated a volatility penalty based on the trailing return standard deviation.** — Smoothing improves the signal's rank autocorrelation, effectively reducing turnover costs, while the volatility penalty penalizes unstable trends in high-risk regimes, improving Martin ratio metrics.


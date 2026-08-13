# Factor `ed4087af` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`e21a63bf`; explore=`1f2a17b6`; inspirations=`f2c5f967`, `16ac3d06`

## Why this mutation
I am introducing a multi-component alpha that combines momentum with microstructure-based liquidity and volatility adjustments to address the negative Martin ratio and high turnover identified in lineage. By using ZSCORE for component normalization and incorporating a regime-aware USDRUB trend filter, the strategy targets both robust IC statistics and better tail-risk management.

## Insights used
- Current signal turnover is too high (48.2) compared to the target (<10), driving a 0.12 turnover tax. Increase smoothing windows in SCALE components to stabilize rank autocorrelation.
- The 20.0 multiplier on the second leg dominates the factor. Use ZSCORE instead of SCALE to normalize the magnitude of the two components and prevent component dominance.
- Include a macro-conditioned tilt using USDRUB or Brent price trends, interacting with existing momentum, to provide regime-dependent alpha that is currently absent in the pure microstructure/momentum blend.

## Concrete changes from the parent
1. **Replaced SCALE-based components with ZSCORE normalization and added regime-dependent macro-conditioning.** — Using ZSCORE prevents single components (like high-volatility price correlations) from dominating the factor magnitude. The USDRUB trend signal adds a macro-regime filter, which helps the factor remain relevant across different market environments.
2. **Increased EMA window to 60 days and introduced a micro-structure component.** — Expanding the smoothing window reduces daily rank churn (improving the signal_turnover_ann), while the inclusion of relative volume-price spread helps capture microstructure alpha, diversifying away from simple price-based momentum.


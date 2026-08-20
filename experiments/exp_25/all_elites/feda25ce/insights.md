# Factor `feda25ce` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`41f7ca9f`; explore=`eb8ece8d`; inspirations=`5c9e672b`, `71e7c02f`

## Why this mutation
I am shifting the factor towards a robust microstructure-volatility framework by replacing the high-churn summation with a non-linear interaction between volatility-adjusted pressure and trend quality. This approach addresses the high style correlation and turnover issues identified in the lineage while leveraging more stable volatility metrics.

## Insights used
- strategy_mutation: The factor has high style_max_corr (0.949), indicating it is a momentum clone.
- microstructure_expansion: Amihud (1-bar) is too noisy. Replace or supplement with Corwin-Schultz spread estimates or Parkinson range volatility (HIGHDAY/LOWDAY) to capture daily microstructure friction more robustly than raw price-value impact.
- macro_conditioning: The factor ignores exogenous context. Integrate USDRUB or BRENT returns as conditioning variables to scale the momentum component, effectively performing regime-switching based on macro-environment volatility.

## Concrete changes from the parent
1. **Replaced simple signal summation with a multiplicative interaction between volatility-adjusted momentum and macro-conditioned microstructure.** — Multiplicative interactions reduce signal washing-out compared to simple addition and allow the macro-regime (USDRUB) to serve as a gain-controller on microstructure pressure, which addresses the low RankIC and high style correlation.
2. **Introduced a Parkinson-range volatility filter to normalize microstructure pressure instead of raw TS_STD.** — Parkinson range volatility (High/Low) provides a more stable estimate of intraday microstructure friction than standard deviation, leading to more robust signal scaling across different market regimes.


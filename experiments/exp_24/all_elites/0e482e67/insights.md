# Factor `0e482e67` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6ec6ba8e`; explore=`921a1e7b`; inspirations=`82651b54`, `61e7879c`

## Why this mutation
I am introducing cross-sectional Z-score normalization for liquidity and microstructure components to stabilize the signal, and augmenting the alpha with a volatility-weighted skewness proxy. This combination addresses the identified fragility in raw signal weights while preserving the successful regime-aware framework.

## Insights used
- turnover_optimization
- regime_tuning
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented cross-sectional ZSCORE normalization on microstructure metrics before alpha aggregation.** — Normalizing components like Corwin-Schultz spread prevents extreme outliers from dominating the cross-sectional rank, which improves rank consistency and robustness against regime shifts.
2. **Integrated a relative volatility-of-volatility term (TS_STD(ret, 20) / TS_STD(ret, 252)) into the alpha calculation.** — This captures term-structure risk premiums and provides a volatility-aware regime context, enhancing the model's ability to differentiate between sustainable trends and unstable volatility-driven paths.
3. **Increased decay window horizons to 60/120 and softened the tanh regime mask gain to 4.5.** — This reduces signal turnover to align with the regularizer limit and prevents aggressive signal loss during market volatility, leading to more consistent participation.


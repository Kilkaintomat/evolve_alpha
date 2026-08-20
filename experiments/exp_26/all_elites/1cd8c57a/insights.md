# Factor `1cd8c57a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f8083eb8`; explore=`93e50340`; inspirations=`776b9f9d`, `53e2ed4b`

## Why this mutation
I am introducing a hybrid mechanism that combines microstructure-based mean reversion with volume-weighted momentum, replacing the rigid and stale EMA-based momentum. By incorporating a non-linear rank-based transformation and adaptive volatility scaling, this approach aims to reduce signal churn while improving the RankIC and consistency.

## Insights used
- strategy_mutation [harmful] [high]
- liquidity_microstructure [beneficial] [medium]
- turnover_optimization [beneficial] [medium]

## Concrete changes from the parent
1. **Replaced raw ZSCORE with a quantile-based cross-sectional mapping (rank(pct=True)) to clip extreme outliers and stabilize the signal.** — Outliers in ZSCORE-transformed signals often drive excessive turnover and portfolio instability; rank normalization provides a bounded distribution that is inherently more robust to transient volatility.
2. **Introduced an adaptive microstructure alpha by combining Corwin-Schultz-style range volatility scaling with volume-weighted price pressure.** — Replacing static EMA trends with liquidity-aware microstructure signals allows the factor to capture alpha where conviction is high, directly addressing the poor recency-weighted ICIR of previous momentum-heavy versions.


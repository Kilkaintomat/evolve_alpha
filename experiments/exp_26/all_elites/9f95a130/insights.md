# Factor `9f95a130` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`f2c5f967`; explore=`4ada76cd`; inspirations=`1cd8c57a`, `a77cbf90`

## Why this mutation
The previous implementation suffered from extreme signal turnover and a very short information horizon, failing to capture persistent microstructure alpha. I am replacing the binary macro-filter with a robust Amihud liquidity-based pressure signal and incorporating long-span rank-based normalization to improve signal persistence and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_regularization][harmful][high]
- [mechanism_selection][beneficial][high]

## Concrete changes from the parent
1. **Replaced short-term price-vwap correlation with a volume-weighted Amihud-style price pressure metric.** — Amihud-based illiquidity measures are robust estimators of institutional flow, which is more persistent than the high-frequency price noise captured by the previous correlation signal.
2. **Switched from ZSCORE to rank-based normalization (rank(pct=True)) for all components.** — Rank-based normalization is inherently more robust to outliers and prevents any single component leg from dominating the cross-section, ensuring a better-balanced multi-factor ensemble.
3. **Increased the smoothing EMA span from 60 to 120 and added a rank-based smoothing step.** — This significantly reduces the raw signal churn and autocorrelation, directly addressing the turnover_reg penalty while preserving the underlying alpha trend.


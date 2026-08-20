# Factor `b6249542` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`776b9f9d`; explore=`93e50340`; inspirations=`19095e48`, `83d9febe`

## Why this mutation
I am combining microstructure-based mean reversion from Parent 2 with a macro-regime interaction factor derived from inspiration 1 to improve the signal's information content. By applying rank-based normalization and increasing the smoothing window, I aim to resolve the high turnover issues identified in the parent while capturing regime-dependent momentum.

## Insights used
- turnover_optimization
- mechanism_expansion
- liquidity_microstructure

## Concrete changes from the parent
1. **Integrated a macro-regime tilt by interacting a USDRUB-based trend with the core momentum component; specifically using a 10-day lookback macro trend.** — Adding macro factors helps decorrelate the strategy from pure equity momentum, potentially stabilizing performance during market-wide regimes.
2. **Replaced ZSCORE with quantile-based ranking (rank(axis=1)) for cross-sectional normalization.** — Quantile normalization is more robust to outliers and transient volatility than ZSCORE, which is crucial for reducing turnover in the beta-neutral harness.
3. **Increased the signal smoothing EMA window to 60 days.** — Lengthening the smoothing window addresses the identified high-turnover/high-autocorr issue, aiming to bring the signal closer to the 10x turnover target for slow rankings.


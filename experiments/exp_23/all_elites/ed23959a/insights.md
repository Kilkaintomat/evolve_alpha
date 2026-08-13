# Factor `ed23959a` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`0a3e9f35`; explore=`803d3fd0`; inspirations=`e6e8cf89`, `15ba0d23`

## Why this mutation
To improve the signal turnover and martin_recency, I replaced the static momentum/gap signal with a microstructure-focused mechanism. By incorporating a Corwin-Schultz spread estimator and an EMA-smoothed volatility denominator, the alpha becomes more robust to low-liquidity regimes and better differentiated from common momentum clones.

## Insights used
- [strategy_mutation][beneficial][high]
- [matrix_reinitialization][beneficial][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Integrated a Corwin-Schultz spread proxy based on daily high/low price ratios to capture microstructural liquidity frictions.** — This adds a novel, low-correlation signal component that explicitly measures market friction, addressing the 'style_max_corr' issue while improving signal diversity.
2. **Replaced the volatile range denominator with an EMA-smoothed volatility measure to stabilize cross-sectional scores.** — Smoothing the denominator prevents erratic spikes in the factor during high-volatility, low-liquidity periods, reducing turnover and improving signal stability.
3. **Increased the primary signal smoothing window to 120 days using EMA.** — Aggressive smoothing targets the high signal turnover observed in the parent, forcing the alpha to prioritize persistent regime-based structural anomalies over noise.


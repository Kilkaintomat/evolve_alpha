# Factor `79e71138` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`9de92bd4`; explore=`9c2184e4`; inspirations=`8253c0c7`, `baf48999`

## Why this mutation
The new mechanism combines a liquidity-sensitive price-volume interplay with an intraday return component to address redundant momentum and high turnover issues. By normalizing with volatility (TS_STD) and scaling turnover, the factor targets more robust, risk-adjusted alpha sources.

## Insights used
- [mechanism_expansion][beneficial][high]
- [strategy_mutation][fragile][medium]
- [threshold_tuning][rigid][medium]

## Concrete changes from the parent
1. **Integrated turnover-weighted relative price change with an intraday component.** — Replacing pure directional movement with turnover-weighted price shifts captures liquidity-driven anomalies, while adding the (close-open) component incorporates microstructure information to diversify beyond standard momentum.
2. **Implemented volatility-based scaling to normalize cross-sectional inputs.** — Scaling by TS_STD suppresses the impact of high-variance assets that disproportionately contribute to drawdown, directly addressing the observed high MDD.
3. **Applied cross-sectional ZSCORE to stabilize ranking.** — Rank-based normalization reduces the impact of extreme outliers and improves the stability of daily portfolio weights, reducing unnecessary churn.


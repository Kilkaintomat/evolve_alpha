# Factor `7d9df2b6` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`41f17b6f`; explore=`2f11b1b9`; inspirations=`3f7be14a`, `232e72b3`

## Why this mutation
The parent programs were heavily correlated with momentum, leading to style-clone rejection and high turnover costs. I replaced the price-trend mechanism with a microstructure-based approach combining volume-price pressure (close/vwap) and Amihud-style illiquidity, which are less correlated with standard momentum primitives.

## Insights used
- [mechanism_design][beneficial][high]
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced price-trend slope with a dual-component microstructure signal: VWAP-relative price pressure and Amihud illiquidity.** — Simple price-trend features are highly correlated with momentum clones (style_max_corr > 0.9). Using microstructure signals like relative-to-VWAP pressure and illiquidity creates a more robust, low-correlation alpha.
2. **Implemented normalization using cross-sectional RANK to stabilize the signal and reduce turnover.** — Standardizing signal components prevents extreme outliers from dominating the ranking, improving the information decay horizon and reducing unnecessary turnover.


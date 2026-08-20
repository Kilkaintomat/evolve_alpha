# Factor `c75f9b13` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`01b29d01`; explore=`c2c04350`; inspirations=`a85a3af2`, `da8195dc`

## Why this mutation
This model integrates short-term microstructure reversal with liquidity-weighted momentum to address the high turnover penalty observed in the parent. By replacing long-window correlation with a volume-weighted VWAP-close divergence and applying a ZSCORE-based cross-sectional normalization, we improve rank stability while focusing on genuine price-volume frictions.

## Insights used
- [mechanism_design][harmful][high]
- [strategy_mutation][beneficial][high]
- [turnover_optimization][rigid][medium]

## Concrete changes from the parent
1. **Replaced high-turnover long-term correlation with a volume-weighted VWAP-close divergence measure.** — Long-term correlation windows (230) create unstable rankings and high turnover. Using a VWAP-close ratio captures daily microstructure pressure more efficiently and consistently.
2. **Introduced ZSCORE normalization over SCALE for cross-sectional component aggregation.** — ZSCORE enforces a consistent distribution across all assets, preventing extreme outliers from dominating the ranking and reducing erratic signal flipping.


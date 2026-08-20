# Factor `f5630865` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`06c098c4`; explore=`691f2b36`; inspirations=`e1fdc0ed`, `a418a543`

## Why this mutation
I am introducing a cross-sectional volatility normalization Rank-based mechanism to replace the regime-noisy time-series scalar, which directly addresses the style_max_corr saturation by decoupling alpha from canonical volatility anchors. This preserves the high-performing momentum and liquidity-sigmoid structure while focusing on improving the Martin ratio by diversifying away from pure price-ratio signals.

## Insights used
- [strategy_mutation][harmful][high]
- [style_diversification][harmful][high]
- [mechanism_design][beneficial][medium]

## Concrete changes from the parent
1. **Implemented a Cross-Sectional Volatility Ranking normalization.** — Replacing time-series volatility scalars with a cross-sectional Rank of Parkinson range volatility provides a more robust, regime-neutral risk measure. This helps stabilize signal weights across different market environments.
2. **Introduced a volume-weighted price pressure imbalance indicator.** — Moving from simple price-ratio VWAP divergence to a volume-weighted imbalance indicator captures institutional flow more directly, reducing reliance on simple momentum and lowering style correlation.


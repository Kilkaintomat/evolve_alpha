# Factor `789d4dd6` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`75aa5809`; explore=`74041b42`; inspirations=`0a3de27e`, `d199cb3a`

## Why this mutation
The previous MAX20/close factor was redundant and suffered from high turnover and negative RankIC. I replaced this with a two-component mechanism: a liquidity-sensitive VWAP deviation and a macro-conditioned volatility-range ratio, providing structural independence and better alignment with market-residual returns.

## Insights used
- strategy_mutation
- turnover_regularization
- mechanism_expansion

## Concrete changes from the parent
1. **Implemented a dual-component signal combining microstructure VWAP-price divergence and macro-sensitive volatility range.** — Moving away from simple price-channel indicators to price-volume interactions captures liquidity-based anomalies that avoid style crowding. This structure is more robust as it filters out low-liquidity noise while highlighting genuine price discovery phases.
2. **Applied cross-sectional ZSCORE to signal components.** — Normalizing components across the cross-section ensures equal influence and stabilizes the ranking against outlier-heavy market regimes, which helps in reducing the turnover regularizer penalty.


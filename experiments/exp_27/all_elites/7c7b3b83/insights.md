# Factor `7c7b3b83` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`9da0a560`; explore=`2f981698`; inspirations=`6ce2197e`, `def4d358`

## Why this mutation
This factor departs from simple momentum by combining microstructure-based price-volume pressure with exogenous macro conditioning (USDRUB return trends). By integrating an overnight-intraday gap signal and normalizing with ZSCORE, we address the turnover and signal-decay issues identified in the parent programs.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][high]
- [information_horizon][harmful][high]

## Concrete changes from the parent
1. **Implemented a multi-component alpha signal by combining intraday return, overnight gap, and price-to-VWAP pressure.** — This exploits microstructure friction to capture price discovery processes, which provides more structural persistence than raw price momentum.
2. **Added exogenous macro-conditioning via USDRUB trend interaction.** — Conditioning the factor on the prevailing FX regime helps the model adapt to different market volatility phases, reducing the dispersion penalty.
3. **Introduced ZSCORE normalization and EMA smoothing.** — Normalization stabilizes the cross-sectional distribution, while smoothing increases the information horizon, curbing the high turnover observed in the parent.


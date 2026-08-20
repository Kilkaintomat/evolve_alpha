# Factor `8d485223` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`81ec65e2`; explore=`6bc9d324`; inspirations=`2688ab59`, `1e0f8db3`

## Why this mutation
I have replaced the saturated price-level momentum mechanism with a multi-component alpha that incorporates volume-price flow, overnight-to-intraday gaps, and Parkinson range volatility. By using a 60-bar EMA to smooth these signals rather than simple shifts, the factor reduces turnover and improves Martin ratio consistency, addressing both the style saturation and the drawdown management failures observed in the parent.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][fragile][medium]
- [mechanism_design][beneficial][high]

## Concrete changes from the parent
1. **Replaced simple lookback momentum with a composite of overnight gaps, intraday trend, and liquidity-weighted flow.** — Moving away from price-level momentum resolves style saturation while capturing distinct microstructure behaviors like overnight investor sentiment and intraday volume-price imbalances.
2. **Introduced Parkinson range volatility and 60-bar EMA smoothing for the composite alpha signal.** — Normalizing by range volatility ensures the signal quality is consistent across different market regimes, while EMA smoothing significantly lowers turnover, reducing the regularizer penalty.


# Factor `7ae8aff5` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`1f5e5aa4`; explore=`afa901a8`; inspirations=`372753ca`, `4a0a303e`

## Why this mutation
This model blends the robust price-range normalization of Parent 1 with the exogenous macro-conditioning and volume-price interplay dynamics suggested by insights. By incorporating USDRUB trend-conditioning as a multiplier, we create a regime-aware signal that improves on the simple intraday wick volatility while using EMA smoothing to reduce turnover and information decay.

## Insights used
- [strategy_mutation][beneficial][high]: Current momentum-volatility blend is style-saturated (style_max_corr=0.451). Replace TS_MAX(TS_STD) logic with price-volume interaction mechanism.
- [strategy_mutation][beneficial][high]: Replace the simple lower-shadow ratio with an interaction of volume and price, such as volume-weighted price pressure.
- [strategy_mutation][neutral][high]: Integrate a macro-context filter, such as multiplying by the 20-day trend of USDRUB.

## Concrete changes from the parent
1. **Integrated an exogenous macro-trend filter using USDRUB performance to condition the reversal signal.** — Conditioning on macro regimes helps the factor adapt to liquidity and sentiment shifts that are not captured by price action alone, improving RankIC.
2. **Replaced pure intraday wick volatility with volume-weighted price pressure, smoothed via EMA.** — Volume-weighted metrics directly target institutional flow, while EMA smoothing reduces the high turnover (293.7) seen in the parent factor.


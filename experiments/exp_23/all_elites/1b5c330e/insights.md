# Factor `1b5c330e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b93973d2`; explore=`24f691f5`; inspirations=`1701fb4e`, `88b7a847`

## Why this mutation
This model integrates volume-price divergence, risk-adjusted volatility, and macro-conditioning to address the signal turnover and drawdown issues present in the lineage. By combining a price-VWAP inefficiency proxy with regime-switching macro-tilts (USDRUB) and reducing the decay window to improve responsiveness, we aim to capture idiosyncratic alpha more efficiently while maintaining cross-sectional stability via RANK.

## Insights used
- strategy_mutation
- policy_bias
- parameter_tuning

## Concrete changes from the parent
1. **Implemented price-VWAP deviation as a structural inefficiency proxy.** — Price-VWAP spreads capture short-term microstructure pressure more effectively than raw momentum, providing a more stable target for idiosyncratic alpha extraction.
2. **Incorporated macro-conditioning via 20-day USDRUB trend.** — Integrating exogenous macro trends allows the signal to switch regimes based on FX-driven liquidity, reducing sensitivity to market-wide beta noise.
3. **Reduced smoothing decay from 40 to 20 bars.** — The previous 40-bar decay was too lagging; reducing it improves responsiveness to microstructure shifts while maintaining sufficient signal stability.


# Factor `8463c9f7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3f82ccbd`; explore=`f2cb7e3e`

## Why this mutation
The mutation shifts from a redundant volatility-style factor to a microstructure-based price-volume interaction mechanism, addressing the 'mechanism_redundancy' insight. By incorporating a VWAP-deviation metric, we capture liquidity-related information while smoothing the signal with EMA to mitigate the 'turnover_optimization' issues observed in parental lineage.

## Insights used
- mechanism_redundancy
- turnover_optimization
- feature_engineering

## Concrete changes from the parent
1. **Implemented a VWAP-relative price deviation metric to capture intraday microstructure signals.** — Comparing daily closing prices to the VWAP provides a measure of intra-day relative strength and liquidity pressure. This is a distinct mechanism from simple volatility or return-based momentum, avoiding style-clone saturation.
2. **Applied an Exponential Moving Average (EMA) to the signal to stabilize rank-order and reduce turnover.** — High turnover metrics in previous factors indicate excessive noise. Using EMA creates a more persistent signal, improving the rank autocorrelation and reducing the turnover regularizer penalty.


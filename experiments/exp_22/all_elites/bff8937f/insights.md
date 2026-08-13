# Factor `bff8937f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8905b1ba`; explore=`49b30c7e`; inspirations=`1870ab1e`, `79ab49bb`

## Why this mutation
This mutation preserves the macro-conditioned trend-liquidity framework while addressing the high turnover and information decay observed in previous generations. By introducing VWAP-based price pressure and refining the volatility dampener, the mechanism gains better microstructure sensitivity without compromising the structural trend signal.

## Insights used
- [strategy_mutation][beneficial][high]: The signal turnover is high (64.2 annual), dragging on fitness via turnover_reg. The factor autocorrelation (0.825) suggests excessive churn. Add a DECAYLINEAR or stronger EMA on the raw_signal before final ranking to stabilize positions.
- [mechanism_expansion][beneficial][high]: Add a measure of 'price pressure' by comparing current close to 20d vwap. This microstructure-based momentum often complements long-term residual trends and improves signal diversity.
- [policy_bias][fragile][medium]: The volatility dampener uses a 120d EMA. Given high MDD (0.4894), consider replacing the simple EMA with a faster-responding measure like Parkinson range over a 20d window to capture localized stress regimes.

## Concrete changes from the parent
1. **Integrated a 20-day VWAP-based price pressure signal to capture microstructure alpha.** — Comparing the current price to a 20-day VWAP provides a measure of short-term institutional pressure, which complements the longer-term residual trend signals and improves signal diversity.
2. **Refined the volatility dampener from a 120-day EMA to a 20-day Parkinson range measure.** — The 120-day window was too slow to react to localized risk regimes; shifting to a 20-day window allows the factor to dampen exposure more aggressively during periods of heightened intraday volatility.
3. **Added a 10-day DECAYLINEAR smoothing to the final raw signal.** — This reduces annual churn (signal turnover) and stabilizes the factor's cross-sectional ranking against daily microstructure noise, improving the overall RankICIR.


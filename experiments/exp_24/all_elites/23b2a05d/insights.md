# Factor `23b2a05d` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`78b292fa`; explore=`699b8d04`; inspirations=`cad0125d`, `0665c989`

## Why this mutation
I am combining precision optimization (increasing smoothing windows to reduce turnover regularizer impact) with targeted innovation (introducing a robust overnight gap component to capture microstructure inefficiencies). This hybrid strategy addresses the high turnover and liquidity-drag issues observed in the lineage while maintaining the core idiosyncratic alpha mechanism.

## Insights used
- [strategy_mutation][harmful][high]: High signal turnover (120.6) significantly penalizes fitness. Strategy currently uses 60-day EMA and volatility-based signaling which churns too much. Mutation: Increase EMA window to 120-180 days to reduce turnover.
- [strategy_mutation][beneficial][high]: The signal combines momentum and volume without accounting for overnight/intraday splits. Mutation: Introduce an overnight gap component (open/close) to capture microstructure inefficiencies that outperform daily momentum.

## Concrete changes from the parent
1. **Increased signal smoothing horizon by raising the EMA window from 60 to 180 days to lower signal churn.** — High turnover generates a significant regularizer penalty on fitness; extending the smoothing window forces the signal to capture persistent rather than transient regime components.
2. **Integrated an overnight gap return component into the signal synthesis.** — Microstructure inefficiencies often manifest in the open/close gap, providing a distinct return source that complements momentum and helps de-correlate from raw price drift.


# Factor `1746a7be` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`823a1c29`; explore=`6d66dec4`; inspirations=`19a19c92`, `5238e2ef`

## Why this mutation
The current overnight-gap strategy is plagued by excessive inertia and noise, as shown by high autocorrelation and poor rank IC. By incorporating a path-quality mechanism using the Parkinson range and shifting to a more responsive 20-day decay, I am replacing the brittle gap-mean-reversion with a more robust flow-informed liquidity model.

## Insights used
- strategy_mutation: The signal decay (EMA 63) is too slow for intraday gap reversion, resulting in poor IC (rank_ic -0.0038).
- feature_engineering: Incorporate relative volume or liquidity-adjusted returns (Amihud) to filter out noise in the gap signal, as volatility normalization alone is insufficient.
- mechanism_shift: Shift to a 'path quality' mechanism by including the ratio of intraday range to total daily return (Parkinson range) to improve risk-adjusted returns.

## Concrete changes from the parent
1. **Replaced the static overnight-gap interaction with a path-quality mechanism using the Parkinson range and relative volume.** — The original model relied on a slow, brittle gap-mean-reversion signal. Integrating the Parkinson range (volatility proxy) and relative volume (liquidity flow) creates a more robust measure of intraday microstructure dynamics that works better across regimes.
2. **Reduced smoothing horizon from 63 to 20 days and replaced EMA with a faster decay to improve signal responsiveness.** — High autocorrelation and turnover indicated that the signal was lagging significantly behind regime changes. Shortening the window improves the information horizon (IC decay) and responsiveness to market moves.


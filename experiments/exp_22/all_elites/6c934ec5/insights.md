# Factor `6c934ec5` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`6e337585`; explore=`d2c0c9c6`; inspirations=`513bb5ac`, `ab7fe42e`

## Why this mutation
The current signal is plagued by excessive smoothing and stale macro-regime filters that lack responsiveness. I am replacing the rigid EMA smoothing and static FX macro-conditioning with a dynamic volatility-adjusted trend mechanism and a fresh Amihud-liquidity shock component to better capture idiosyncratic alpha.

## Insights used
- [strategy_mutation][harmful][high]
- [strategy_mutation][beneficial][high]
- [strategy_mutation][harmful][medium]

## Concrete changes from the parent
1. **Replaced static EMA smoothing with a shorter-horizon decay structure and removed rigid macro-regime filtering.** — High autocorrelation (0.995) signals extreme stagnation; by reducing the smoothing window and removing the binary FX-sign regime filter, the signal preserves more local information and adapts faster to market shifts.
2. **Introduced an Amihud-liquidity shock component to replace the stale VWAP-based friction.** — Amihud shocks provide a structural measure of liquidity risk that is less prone to stale price-noise than VWAP-based pressure metrics, improving the alpha's uniqueness and responsiveness.


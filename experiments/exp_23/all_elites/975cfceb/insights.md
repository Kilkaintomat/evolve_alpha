# Factor `975cfceb` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`95de52fc`; explore=`30e9fde4`; inspirations=`55b0ac6f`, `b88f83eb`

## Why this mutation
Increased signal smoothing (EMA 16) and softened the liquidity gate to reduce excessive turnover (91.0) and improve signal stability. Introduced a distance-to-high contrarian filter to dampen overextended momentum and improve the Martin Recency ratio.

## Insights used
- [strategy_mutation][beneficial][high]: Turnover (91.0) is excessive. The signal_turnover_ann is significantly higher than the 10x target. Use stronger smoothing or longer decay windows for the final RANK(EMA) to reduce churn.
- [threshold_tuning][rigid][medium]: The liquidity_gate using 8.0 slope for Amihud_rel is aggressive. Soften the gate (lower 8.0 to 4.0) to allow more stable coverage in moderate volume regimes.
- [strategy_mutation][beneficial][medium]: Include a 'distance-to-high' component (e.g., close/TS_MAX(high, 252)) as a contrarian filter to momentum, which may improve the low martin_recency by tempering over-extended trends.

## Concrete changes from the parent
1. **Increased the signal smoothing EMA window from 8 to 16 bars and softened the liquidity gate slope from 8.0 to 4.0.** — Higher smoothing reduces signal churn and turnover-related costs, while a softer liquidity gate ensures broader, more stable coverage across varying market volume regimes.
2. **Added a distance-to-high contrarian filter (close / TS_MAX(high, 252)) as a dampener for momentum signals.** — Counteracts momentum exhaustion at historical peaks, improving performance consistency (Martin Recency) by filtering out overextended, potentially mean-reverting trends.


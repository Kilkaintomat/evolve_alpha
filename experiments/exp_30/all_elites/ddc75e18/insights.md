# Factor `ddc75e18` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`c0574e5b`; explore=`cee72b8c`; inspirations=`82579af3`, `0ab675f1`

## Why this mutation
I am combining the volatility-aware mechanism from Parent 1 with the liquidity-pressure insights derived from volume-weighted deviations. By introducing beta-neutralization and smoothing the signal with a decay function, I address the high turnover penalty observed in both parents while improving cross-sectional stability.

## Insights used
- [strategy_mutation][harmful][high]: The signal lacks beta-neutralization. The fitness core is positive but the beta-neutral book (b2_sharpe) is strongly negative. Subtract REGBETA(ret, mkt_ret, 250) * mkt_ret from the input price series.
- [turnover_optimization][fragile][medium]: High turnover (823.9) signals excessive reactivity. Apply a decay function (DECAYLINEAR) to the final output to retain more persistence in the rankings and lower the turnover regularizer.
- [strategy_mutation][beneficial][high]: Incorporate a price-volume interaction by using VWAP-to-close deviation, which captures intraday liquidity pressure and is less prone to extreme turnover than volume-only factors.

## Concrete changes from the parent
1. **Beta-neutralized the price series using a 250-bar rolling beta estimate.** — Subtracting the market component (REGBETA * mkt_ret) reduces exposure to index movements, ensuring that the factor ranks stocks based on idiosyncratic performance as requested by the fitness function.
2. **Integrated VWAP-to-close liquidity pressure with a DECAYLINEAR smoothing filter.** — VWAP-to-close deviations capture intraday liquidity stress more effectively than pure volume metrics, while DECAYLINEAR reduces signal churn, directly addressing the turnover regularizer penalty.


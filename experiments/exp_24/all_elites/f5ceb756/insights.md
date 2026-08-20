# Factor `f5ceb756` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6c99b1f0`; explore=`67b81d7c`; inspirations=`ee1e5806`, `8899a0df`

## Why this mutation
The parent program suffers from excessive turnover and high lag due to overly long smoothing windows. I introduced a shorter-window decay-linear trend, incorporated a beta-residual correction to improve market-neutral performance, and replaced the rigid tanh regime filter with a more responsive volume-based adaptive scaling.

## Insights used
- [strategy_mutation][beneficial][high]: High signal turnover (48.4) compared to the 0.944 autocorrelation suggests excessive sensitivity to intraday noise. Replace the raw-signal summation with a DECAYLINEAR to smooth the entry/exit points.
- [strategy_mutation][beneficial][high]: The negative b2_net_pnl suggests the factor performs poorly in market-neutral settings. Introduce a beta-residual correction using REGBETA(c, mkt_ret, 252) to isolate alpha from index exposure.
- [strategy_mutation][fragile][high]: The factor relies on raw prices; these often contain structural drift. Use daily returns (ret) for all components instead of raw levels to ensure stationarity across different price scales.

## Concrete changes from the parent
1. **Replaced raw price-level calculations with log-return based components; specifically updated gap and execution pressure to use percentage-based returns.** — Raw price levels often contain structural drift which can create non-stationary signals. Switching to returns ensures better statistical properties across different price regimes.
2. **Introduced a beta-residual correction using a 252-day REGBETA estimation.** — The original factor had a poor beta-neutral PnL. Residualizing against the market return isolates idiosyncratic alpha, which is critical for long-short performance.
3. **Shifted from long smoothing windows (252+) to a 60-day DECAYLINEAR trend.** — Historical performance showed that excessive smoothing increased signal lag and negatively impacted the recency-weighted RankICIR. A 60-day window provides a better balance between signal persistence and responsiveness.


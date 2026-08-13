# Factor `b9119a58` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`b877c6b3`; explore=`8c965426`; inspirations=`8f00e908`, `55cb871a`

## Why this mutation
I am addressing the high turnover penalty (turnover_reg=0.229) and poor path quality (martin_recency=-6.371) by replacing the short 5-day reversal window with a 21-day decay-weighted momentum-reversal hybrid. By introducing daily turnover ratio as a liquidity filter and applying residualization to the combined signal, I expect to improve beta-neutral performance and reduce unnecessary market noise.

## Insights used
- turnover_optimization
- signal_integration
- threshold_tuning

## Concrete changes from the parent
1. **Increased signal smoothing from 5-day rolling mean to 21-day decay-weighted window (DECAYLINEAR).** — Extending the lookback period shifts the focus from noisy, high-frequency microstructure to more persistent mean-reversion trends, reducing signal churn and improving the RankICIR.
2. **Introduced liquidity-aware signal weighting using the daily turnover ratio (turnover = volume / shares_outstanding).** — Scaling idiosyncratic signals by volume-based liquidity prevents over-allocating to illiquid names that suffer from high execution costs, directly targeting the turnover penalty.
3. **Applied REGBETA residualization to the final combined alpha signal.** — Residualizing the final factor ensures that the ranking is beta-neutral by design, which improves the beta-neutral book (B2) metrics and stabilizes performance across market regimes.


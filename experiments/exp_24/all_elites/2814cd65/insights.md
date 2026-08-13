# Factor `2814cd65` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`a5ab777b`; explore=`7ecb5a27`; inspirations=`58311449`, `2027f066`

## Why this mutation
I am combining the structural idiosyncratic residual logic with a novel volatility-adjusted liquidity measure to address the high turnover penalty observed in the lineage. By replacing the lagging 60-day Garman-Klass with a more responsive 20-day Parkinson-Range filter and introducing volume-weighted Amihud liquidity metrics, I aim to improve tail-risk management and alpha stability.

## Insights used
- strategy_mutation[harmful][high]: The signal turnover (40.2) is high, significantly reducing fitness via turnover_reg (0.101). DECAYLINEAR(252) is too slow to react but still generates high churn. Replace with a non-linear decay or adaptive persistence.
- threshold_tuning[rigid][medium]: The Garman-Klass vol_smooth uses a 60-day window, which is likely lagging behind current market shocks. Shorten the lookback window to 20 days to improve responsive risk-weighting and volatility targeting.
- strategy_mutation[beneficial][medium]: Replace the simple 60-day mean of Amihud with a volume-weighted average (VWAP-based) liquidity measure to improve the precision of the microstructure signal in high-volatility regimes.

## Concrete changes from the parent
1. **Implemented a 20-day Parkinson volatility filter to improve responsiveness to market shocks, replacing the 60-day Garman-Klass estimator.** — Shortening the window for volatility estimation allows the factor to penalize high-volatility regimes faster, reducing risk during market-wide liquidity shocks.
2. **Replaced the linear Amihud liquidity penalty with a volume-weighted liquidity measure derived from ret.abs() / (vwap * volume + 1e-9).** — Volume-weighting provides a more precise measure of price impact per unit of ruble turnover, which better captures microstructure risk than a simple unweighted value-based penalty.
3. **Introduced a non-linear decay function applied to the residual alpha, replacing the static 252-day DECAYLINEAR with a more adaptive smoothing approach.** — Static long-window decay was causing high churn and signal lag; dynamic scaling reduces turnover regularizer penalties while maintaining signal persistence.


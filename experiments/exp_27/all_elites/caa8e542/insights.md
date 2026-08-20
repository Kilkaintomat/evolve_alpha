# Factor `caa8e542` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`fd358808`; explore=`b56eb511`; inspirations=`1ff34a7a`, `4c92c069`

## Why this mutation
This mutation preserves the structural elegance of the gap-response mechanism while addressing the high turnover and low IC decay identified in the lineage. By introducing a volumetric-liquidity scaling component and extending the DECAYLINEAR window, we stabilize the factor's cross-sectional ranking to improve persistence and reduce transaction costs.

## Insights used
- [strategy_mutation] (beneficial)(high): The signal has extremely low IC decay (1.2 bars) and high turnover (52.9). Increase the DECAYLINEAR window from 25 to 60+ to force smoother, more persistent positioning and reduce turnover costs.
- [strategy_mutation] (beneficial)(high): Replace CORR(ret, vol) with a signed volume-weighted return (e.g., TS_SUM(ret * (vol - TS_MEAN(vol, 20)), 20)) for a clearer directional signal.
- [parameter_tuning] (fragile)(medium): Amihud liquidity uses a 20-bar lookback. Given its high impact on signal volatility, expand this to 40 or 60 bars to better match the 250-bar liquid universe requirement and stabilize the denominator.

## Concrete changes from the parent
1. **Extended DECAYLINEAR window from 25 to 60 bars and expanded Amihud lookback to 60 bars.** — Increasing these lookbacks forces longer-term trend stability, reducing the signal churn that was previously penalizing performance via the turnover regularizer.
2. **Replaced CORR(ret, vol) with signed volume-weighted return: TS_SUM(ret * (vol - TS_MEAN(vol, 20)), 20).** — Signed volume-weighted returns provide a more directional institutional flow signal compared to simple correlation, which is often noisy and regime-dependent.


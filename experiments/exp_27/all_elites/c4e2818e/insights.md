# Factor `c4e2818e` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`8c375afa`; explore=`cd6c843f`; inspirations=`598c0f6a`, `e8386fe8`

## Why this mutation
Combining microstructure liquidity signals with regime-aware macro conditioning to reduce style crowding while maintaining signal persistence. By replacing raw price slope with an Amihud-based liquidity residual, we move away from saturated momentum strategies and toward idiosyncratic microstructure anomalies.

## Insights used
- [mechanism_shift][beneficial][high]
- [strategy_mutation][fragile][medium]
- [strategy_mutation][harmful][high]

## Concrete changes from the parent
1. **Implemented a residualized liquidity metric using Amihud (abs_ret / value) normalized by market beta to isolate idiosyncratic liquidity shocks.** — Residualizing against market returns removes beta-driven liquidity fluctuations, focusing the factor on company-specific microstructure frictions which are less crowded than raw momentum.
2. **Introduced a regime-conditioning multiplier based on the rolling trend of RUONIA (risk-free rate proxy).** — Liquidity risk premia are often regime-dependent; scaling the alpha by the macro environment helps the factor adapt to shifting market conditions and improves IC stability.
3. **Applied a 60-bar DECAYLINEAR smoothing to the final alpha signal to improve autocorrelation.** — Increasing the smoothing window reduces high-frequency noise and lowers total book turnover, directly mitigating the heavy turnover regularizer penalizing shorter-term signals.


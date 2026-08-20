# Factor `84d83e63` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`bc3d1b37`; explore=`c9870845`; inspirations=`b3939a5e`, `75fb3333`

## Why this mutation
I am combining the structural robustness of the price-volume trade intensity mechanism from parent 1 with the liquidity-sensitive microstructure insights identified in parent 2. By replacing the high-churn raw ratio with a regime-aware liquidity-adjusted pressure signal and applying heavy DECAYLINEAR smoothing, I expect to significantly lower turnover while capturing persistent idiosyncratic alpha.

## Insights used
- turnover_reduction
- mechanism_expansion
- strategy_mutation

## Concrete changes from the parent
1. **Integrated a liquidity-weighted price pressure factor, specifically calculating (close/vwap - 1) * (1 / (turnover + 1e-4)).** — This change transitions the simple OHLC ratio towards an execution-style pressure signal. By adjusting for turnover, we filter for meaningful price moves that are not simply the result of liquidity noise, which is a powerful way to enhance alpha persistence.
2. **Applied DECAYLINEAR smoothing (window 126) to the raw signal to increase rank autocorrelation.** — High turnover (269.6 in parent 2) was the main fitness detractor. Lowering turnover costs via multi-month decay smoothing aligns the signal with the objective function's penalty structure and rewards longer-term predictive persistence.
3. **Introduced volatility scaling using (high-low)/close as a denominator.** — Vol-normalizing the signal ensures that movements in highly volatile (and thus unreliable) names are attenuated relative to stable performers, improving the overall rank stability and signal-to-noise ratio.


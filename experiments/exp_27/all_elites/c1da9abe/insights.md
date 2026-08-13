# Factor `c1da9abe` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`acd4a731`; explore=`0adb6ea6`; inspirations=`31a21ff8`, `b56eb511`

## Why this mutation
The signal was suffering from excessive turnover due to a responsive but noisy 15-bar decay and sensitive macro-conditioning. By increasing the decay window to 60 bars (to lower turnover) and replacing the erratic USDRUB macro-conditioning with a more robust Amihud-based liquidity filter, the factor will stabilize its ranking and reduce turnover costs.

## Insights used
- turnover_reduction
- mechanism_design
- strategy_mutation

## Concrete changes from the parent
1. **Increased the temporal smoothing window from 15 bars to 60 bars using DECAYLINEAR to improve autocorrelation and reduce turnover costs.** — High autocorrelation and turnover (signal_turnover_ann ~50) were penalizing fitness. A longer decay window stabilizes the cross-sectional ranking and aligns better with the Martin ratio objective by reducing trading costs.
2. **Replaced the volatile USDRUB-trending macro-condition with an Amihud-based liquidity filter.** — Amihud liquidity (ret / value) provides a structural proxy for market impact, gating signals away from illiquid regimes where slippage dominates, which is more robust than directional FX trends.


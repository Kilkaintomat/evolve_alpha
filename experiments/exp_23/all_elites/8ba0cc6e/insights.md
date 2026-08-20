# Factor `8ba0cc6e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`e0bb385b`; explore=`e28456c9`; inspirations=`9377f032`, `b00463ca`

## Why this mutation
The signal suffers from high turnover and poor regime consistency. I am introducing a volatility-dependent regime modulation to dampen signals when market instability spikes, alongside a gap-based component to diversify the microstructure signal beyond simple VWAP divergence.

## Insights used
- The signal has high turnover (147.7) and low autocorrelation (0.67), hurting fitness via the turnover penalty. Increase the decay of the final signal or introduce momentum-based smoothing to enforce persistence.
- Martin recency (-4.02) indicates poor consistency across time regimes despite positive net PnL. The strategy is likely regime-dependent. Incorporate macro-conditional weights (e.g., USDRUB or Brent trends) to modulate signal strength.
- To lower style correlation (0.698), introduce a 'gap' component (open/close ratio) to capture overnight information leakages, as the current model is purely intraday/residual-based.

## Concrete changes from the parent
1. **Introduced a volatility-regime modulation layer using a rolling Parkinson-to-range ratio as a signal dampener.** — By scaling the signal strength against high-volatility regimes, we prevent the model from taking large, high-beta positions during market turbulence, likely improving the Martin ratio and drawdown consistency.
2. **Incorporated an overnight gap component (open/close ratio) relative to the prior day's movement.** — This diversifies the microstructure signal, reducing dependence on pure intraday VWAP divergence and lowering style correlation with standard intraday momentum.
3. **Extended the DECAYLINEAR signal smoothing window from 120 bars to 180 bars.** — This increases signal persistence and directly targets the high turnover penalty by enforcing a slower, more stable ranking.


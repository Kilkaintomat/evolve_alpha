# Factor `ff08e68d` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`cdcd9f3e`; explore=`e613d833`; inspirations=`0b6eb808`, `fbc06123`

## Why this mutation
The signal turnover is currently penalized (60.1). I am introducing a volume-weighted volatility gate to filter noise and move from simple price-vwap divergence to a more robust liquidity-exhaustion proxy, while reducing the smoothing window to improve sensitivity to immediate microstructure shifts.

## Insights used
- [strategy_mutation][harmful][high]
- [matrix_reinitialization][fragile][medium]
- [strategy_mutation][beneficial][high]

## Concrete changes from the parent
1. **Introduced a volume-weighted liquidity exhaustion gate by incorporating turnover into the pressure signal.** — By multiplying the price-vwap divergence by relative turnover, we prioritize high-conviction microstructure moves and filter out low-volume, noisy price deviations that often lead to inefficient churn.
2. **Reduced DECAYLINEAR smoothing from 30 to 12 bars.** — Lowering the smoothing window increases responsiveness to rapid microstructure changes, aiming to improve the information horizon and reduce the stale-signal autocorrelation that penalized previous iterations.


# Factor `a5af477b` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`6b0a8eb3`; explore=`c60b8228`; inspirations=`342929e0`, `ae3b3b6a`

## Why this mutation
The signal suffers from high turnover and autocorrelation (0.911) despite being responsive enough to capture PnL, as evidenced by the high turnover_reg impact on fitness. I am refining the microstructure component by replacing the generic EMA spread proxy with a turnover-relative metric and introducing dynamic Amihud thresholding to improve execution efficiency, thereby addressing the high turnover costs.

## Insights used
- [strategy_mutation][beneficial][high]: High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- [strategy_mutation][beneficial][medium]: The gap_alpha (overnight vs intraday) currently has a small weight (0.2). Given liquidity-gating, consider non-linearly weighting the gap component to capture mean-reversion in overnight gaps more effectively.
- [strategy_mutation][beneficial][high]: The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Implemented dynamic Amihud liquidity thresholding using a 252-day rolling percentile, replacing static parameterization.** — Static liquidity gates often fail during regime shifts when market-wide volume fluctuates; dynamic thresholding ensures the filter adapts to the current market environment, preventing unnecessary turnover in high-liquidity phases.
2. **Replaced EMA spread proxy with a relative turnover-to-spread ratio and introduced non-linear weighting for gap alpha.** — Microstructure frictions are relative to current trading activity; scaling by turnover makes the spread proxy more robust, and non-linear gap weighting allows for sharper responses to overnight mean-reversion anomalies.


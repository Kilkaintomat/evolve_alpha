# Factor `ed5b6142` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`ae3b3b6a`; explore=`c60b8228`; inspirations=`6b0a8eb3`, `c3c0e53e`

## Why this mutation
I am refining the momentum-liquidity balance and turnover profile. By replacing the static sigmoid liquidity gate with a dynamic percentile threshold and tightening signal smoothing to reduce churn, I expect to improve RankICIR and reduce the signal turnover regularizer penalty.

## Insights used
- strategy_mutation[beneficial][high]: High factor_autocorr_raw (0.911) and signal_turnover_ann (80.9) indicate the signal is too slow, incurring high turnover costs. Reduce EMA smoothing window (currently 5) to increase responsiveness to regime shifts.
- strategy_mutation[beneficial][high]: Residual momentum (60-day) is a crowded style (style_max_corr 0.744). Replace or augment this with an Amihud liquidity-beta interaction to differentiate the mechanism from pure momentum clones.
- strategy_mutation[beneficial][medium]: The current liq_gate (sigmoid) is static. Introduce a dynamic thresholding based on the 252-day trailing percentile of the amihud_rel to better adapt to changing market-wide liquidity regimes.

## Concrete changes from the parent
1. **Replaced the static sigmoid liquidity gate with a dynamic threshold based on the 252-day trailing percentile of relative Amihud liquidity.** — Static thresholds fail when market-wide liquidity regimes shift. Using a trailing percentile adapts to the local liquidity environment, ensuring the gate remains informative across different volatility regimes.
2. **Augmented residual momentum with an interaction term between the idiosyncratic return and the liquidity-beta sensitivity.** — Pure momentum is a saturated style. Multiplying the momentum signal by exposure to liquidity-beta shifts the mechanism toward a more idiosyncratic 'liquidity-demand' alpha, increasing diversity from momentum clones.
3. **Fine-tuned the EMA smoothing window from 5 to 6 bars to optimize the trade-off between signal churn and responsiveness.** — A minor adjustment in smoothing targets the high signal turnover observed in the parent, aiming to lower the turnover regularizer without destroying the information horizon.


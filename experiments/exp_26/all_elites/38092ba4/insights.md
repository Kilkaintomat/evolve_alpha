# Factor `38092ba4` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`eb40344a`; explore=`3db17860`; inspirations=`b64be66d`, `44c94f0c`

## Why this mutation
I am combining the structural robustness of momentum-based filters with a new, responsive microstructure mechanism to address the turnover penalty. By increasing the smoothing window to reduce signal churn and replacing volatile liquidity multipliers with a rank-based measure, I target the high signal turnover and poor net PnL observed in the parent.

## Insights used
- [turnover_reduction]
- [liquidity_tuning]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Increased signal smoothing window from 10 to 40 bars.** — High signal turnover (130.7) and low autocorrelation (0.762) indicate the signal is too noisy. Increasing the smoothing window (DECAYLINEAR) directly reduces signal turnover, lowering the turnover regularizer and improving net PnL.
2. **Replaced multiplicative liquidity gate with a rank-based liquidity filter.** — Multiplicative gates (like multiplying by val/adv60) often amplify noise spikes in volatile regimes, which hurts Sharpe. Using RANK on liquidity metrics provides more stable cross-sectional controls.
3. **Incorporated Parkinson range volatility (max/min) to normalize intraday pressure.** — Parkinson range vol provides a more stable measure of intraday noise than simple standard deviations or raw price ranges, allowing for more robust normalization of the intraday microstructure alpha.


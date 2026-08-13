# Factor `397f9531` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`53e4ac03`; explore=`d7afff91`; inspirations=`cf1fd631`, `a0d9fd2c`

## Why this mutation
I am combining the robust trend-linearity mechanism with a volume-weighted liquidity measure and a longer-term mean-reversion component to balance alpha generation and turnover. This approach addresses the high signal churn observed in recent generations while incorporating structural microstructure insights to refine the ranking signal.

## Insights used
- [strategy_mutation][beneficial][high]: The signal currently uses an additive combination of 30d trend linearity and a 5d reversal. The low IC and poor Sharpe suggest these components conflict; introduce a nonlinearity using SIGNEDPOWER or EXP.
- [threshold_tuning][fragile][medium]: Factor turnover (122.0) is too high given the fitness regularizer (0.305). Increase the lookback window for the reversal component from 5 bars to 10 or 21 to reduce churn.
- [strategy_mutation][beneficial][medium]: The current liquidity-weighting ('vol_weight') is a simple ranking of volume. Replace this with a relative liquidity measure like Amihud (return/value) to better capture the noise-to-signal ratio per security.

## Concrete changes from the parent
1. **Integrated Amihud liquidity measure to replace raw volume rank, providing a more robust risk-adjusted liquidity assessment.** — Simple volume ranks ignore the return volatility per unit of turnover. Using Amihud (abs_ret/value) captures the actual price impact of trading, improving the quality of the signal's liquidity filter.
2. **Increased reversal window from 5 to 21 bars and applied a non-linear scaling via SIGNEDPOWER.** — Short-window reversals often capture noise and drive excess turnover. Lengthening the window to 21 bars smooths the signal, while SIGNEDPOWER allows for a more flexible mapping of the reversal intensity.


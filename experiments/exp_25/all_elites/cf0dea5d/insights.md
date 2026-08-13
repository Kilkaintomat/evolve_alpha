# Factor `cf0dea5d` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`c378ab0c`; explore=`405e1bdf`; inspirations=`c3c2984d`, `7a2e97e7`

## Why this mutation
The current factor suffers from high turnover and noise due to excessive sensitivity in the V/VWAP interaction. By applying a log-transform to value to stabilize liquidity weights and increasing EMA smoothing, we improve rank persistence and align with the low-churn (autocorr > 0.9) goal.

## Insights used
- [strategy_mutation][harmful][high]: Current signal turnover is excessive (91.1 vs target <10). Reduce churn by replacing short-window EMA (5) and linear decay (120) with a longer-term, stability-focused trend capture mechanism.
- [threshold_tuning][fragile][medium]: The liquidity adjustment (v / turnover_ma) is noisy. Replace with a rank-based liquidity filter or use log-transformed value to prevent outliers from distorting the price pressure magnitude.
- [policy_bias_optimization][rigid][medium]: Factor autocorrelation (0.833) is below the 0.9 threshold for low-churn. Increase the smoothing weight of the DECAYLINEAR component to improve consistency and lower turnover penalties.

## Concrete changes from the parent
1. **Log-transformed volume metrics and increased smoothing windows.** — Applying log(v + 1) dampens outliers in traded value that cause spikey liquidity adjustments, while shifting from 5-day EMA to 20-day EMA significantly increases rank autocorrelation to meet the <10x turnover target.
2. **Macro-conditioned tilt replacement.** — Replaced the redundant lagged-market interaction with a USDRUB-trend tilt to capture market-sensitive risk premia, decorrelating the signal from pure price-pressure momentum.


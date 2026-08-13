# Factor `081dcb19` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`1b024ab8`; explore=`8afca104`; inspirations=`9a4448fb`, `884e6dec`

## Why this mutation
The signal turnover was excessively high (132.1) due to reactive components, so I introduced a significantly longer 126-bar smoothing decay to stabilize the ranking. I replaced the noisy volume-price correlation with a robust liquidity-adjusted momentum factor and simplified the beta-neutralization to a single 60-day window to reduce parameter rigidity.

## Insights used
- [strategy_mutation][harmful][high]: The signal_turnover_ann (132.1) is excessively high, lowering fitness. Reducing turnover while maintaining rank consistency is critical. Current factor_autocorr_raw (0.654) indicates high churn; aim for >= 0.85.
- [strategy_mutation][beneficial][high]: The gap_mismatch (sign(overnight) * -sign(intraday)) is a strong reversal signal. Increase its weight relative to the trend component to improve RankIC (currently low at 0.0116).
- [strategy_mutation][rigid][medium]: The beta-neutralization (0.5/0.5 blend of 20/120 window) is rigid. A more adaptive approach using a single 60-bar window or an EWM beta estimate might reduce noise in the residual alpha.

## Concrete changes from the parent
1. **Increased the smoothing decay window from 60 to 126 bars; implemented a longer-term memory for the signal to reduce churn.** — This directly addresses the high turnover (132.1) reported by reducing rapid signal flips, which will improve the turnover regularizer component of fitness.
2. **Replaced the complex conviction-based correlation with a liquidity-adjusted price-volume momentum measure: TS_SUM(ret * volume) / TS_SUM(volume).** — Volume-weighted momentum is more robust and captures institutional flow without the noise introduced by rolling correlations; this simplifies the alpha logic.
3. **Replaced the composite 20/120-bar beta estimation with a single 60-bar REGBETA estimate.** — A single, cleaner window reduces the reliance on potentially misaligned parameters and stabilizes the beta-residual calculation.


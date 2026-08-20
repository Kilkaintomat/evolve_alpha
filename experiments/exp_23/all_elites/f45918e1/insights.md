# Factor `f45918e1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`0c594d75`; explore=`d7d27044`; inspirations=`ceae14c8`, `0ab1d5f2`

## Why this mutation
The current model suffers from high turnover and sensitivity to noise due to an aggressive 60-bar EMA and simplistic interaction. By incorporating a more responsive 21-bar EMA, a shorter 60-bar trailing beta window, and an abnormal volume-liquidity filter, we improve signal stability and alpha capture while maintaining the successful Parkinson volatility scaling.

## Insights used
- [strategy_mutation][harmful][high]: The residualization step (step 4) uses a 252-bar beta, which is likely outdated compared to the 60-bar EMA signal smoothing. Use a shorter REGBETA window to match the signal horizon.
- [parameter_tuning][beneficial][medium]: The 60-bar EMA smoothing is too aggressive, resulting in a high rank autocorrelation (0.910). Reduce the EMA window to ~20-30 bars to improve sensitivity and capture more alpha.
- [policy_bias_optimization][beneficial][medium]: Replace with a 60-day relative volume (abnormal volume) to better capture liquidity shifts, as mandated by the 60-day liquid universe constraint.

## Concrete changes from the parent
1. **Adjusted signal smoothing and residualization windows to match the predictive horizon; specifically reduced EMA from 60 to 21 bars and REGBETA window from 252 to 60 bars.** — Alignment of signal decay and beta-estimation windows prevents the 'lagging signal' problem that contributes to high turnover and poor RankICIR in volatile regimes.
2. **Integrated an abnormal volume filter (volume / 60-day mean) to augment the microstructure signal.** — Abnormal volume acts as a proxy for liquidity shocks and institutional activity, which provides a more robust signal than raw price-VWAP deviations alone.


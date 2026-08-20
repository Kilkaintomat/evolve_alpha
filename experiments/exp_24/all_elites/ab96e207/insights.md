# Factor `ab96e207` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f5bb2227`; explore=`4c9321b0`; inspirations=`36fa4cd4`, `658445df`

## Why this mutation
I addressed the turnover penalty by replacing the aggressive DECAYLINEAR smoothing with a longer-horizon EMA (60-day), which stabilizes the signal and improves autocorrelation. To boost the information horizon and signal quality, I introduced an overnight-intraday decomposition, shifting the focus toward more persistent structural anomalies.

## Insights used
- strategy_mutation
- mechanism_expansion
- policy_bias_optimization

## Concrete changes from the parent
1. **Replaced short-window DECAYLINEAR with a 60-day EMA for signal smoothing.** — This increases signal stability (rank autocorrelation) and reduces excessive churn, lowering the turnover regularizer penalty that was negatively impacting fitness.
2. **Introduced intraday-overnight return decomposition.** — Separating returns into open-to-close and close-to-open legs identifies structural anomalies that are more persistent than raw returns, directly improving the signal-to-noise ratio.
3. **Parametrized the regime mask with a volatility-weighted market momentum.** — Refining the regime filter to account for volatility prevents the signal from being dampened during low-volatility, high-trend regimes, improving Sharpe and net PnL.


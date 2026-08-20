# Factor `286ad8c7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d887e8f7`; explore=`d7d27044`; inspirations=`ceae14c8`, `0ab1d5f2`

## Why this mutation
This mutation improves responsiveness by reducing the signal smoothing window and replaces the rigid beta-residualization with a more dynamic, horizon-matched window. These changes address the high rank autocorrelation and improve Sharpe/Calmar ratios by better capturing idiosyncratic alpha regimes.

## Insights used
- [strategy_mutation][harmful][high]
- [parameter_tuning][beneficial][medium]

## Concrete changes from the parent
1. **Reduced EMA smoothing window from 60 to 30 bars to improve signal reactivity.** — High rank autocorrelation (0.910) suggests the signal is excessively sluggish; a 30-bar EMA better balances turnover costs with current market information.
2. **Shortened the REGBETA window for idiosyncratic return calculation from 252 to 60 bars.** — Matching the beta estimation window to the signal smoothing window ensures residuals are relevant to the same time scale, reducing noise in the alpha calculation.


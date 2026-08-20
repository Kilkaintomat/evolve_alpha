# Factor `20812a68` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`6b830db3`; explore=`2a281b7a`; inspirations=`d9e84b37`, `08577401`

## Why this mutation
This evolution combines mechanism expansion with turnover optimization by replacing the brittle RSQUARE_T linear trend indicator with a multi-window liquidity-adjusted flow mechanism. By incorporating volume-price interaction and Parkinson volatility scaling, the factor targets microstructure frictions and risk-premia, while the increased smoothing ensures alignment with the beta-neutral book constraints.

## Insights used
- mechanism_expansion
- turnover_optimization
- strategy_mutation

## Concrete changes from the parent
1. **Replaced the simple linear RSQUARE_T trend with a multi-window liquidity-adjusted flow component capturing return-volume correlation and VWAP-price deviations.** — The original trend indicator lacked predictive power in the beta-neutral space. By shifting to microstructure-based flow signals, the model better isolates institutional conviction and price pressure, which are more robust predictors of residual returns.
2. **Introduced volatility scaling using Parkinson range volatility to penalize high-volatility, low-alpha regimes.** — Including a volatility-contextual term improves the Martin ratio by filtering out noisy, high-volatility days where signals are less reliable, directly addressing the observed poor performance in the beta-neutral book B2.
3. **Increased temporal smoothing using a 126-bar WMA to replace the short-lived RSQUARE_T/EMA signals.** — The original signal suffered from excessive turnover and immediate decay. Lengthening the smoothing window aligns the signal churn with the 126-bar block structure of the fitness metric, reducing turnover regularizer drag.


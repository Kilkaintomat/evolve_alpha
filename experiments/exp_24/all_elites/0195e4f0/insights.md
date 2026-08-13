# Factor `0195e4f0` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`aed4bbf9`; explore=`3ad597cd`; inspirations=`d1731c40`, `f447400e`

## Why this mutation
This model addresses the high turnover and negative Martin ratio of the parent by introducing a volatility-of-volatility dampener and a structural dividend-seasonality filter. I've switched to a 30-day EWM beta estimate to improve responsiveness to recent regime shifts, while the new dividend-yield anchor provides a stable macro-anchor to lower style correlation.

## Insights used
- strategy_mutation[beneficial][high]: The current alpha uses Amihud-adjusted idiosyncratic returns. While effective, the signal turnover (50.3) is high, dampening net fitness. Mutation should shift towards lower-frequency identifiers to reduce turnover costs.
- threshold_tuning[fragile][medium]: The 63-day REGBETA window is rigid. Given the market regime changes, parameterizing this window or using a dynamic decay logic would improve beta-neutral stability and reduce drawdown risks.
- strategy_mutation[beneficial][high]: The martin_recency is negative (-2.829), suggesting poor drawdown management. Introducing a volatility-of-volatility penalty or a mean-reversion filter for the smoothed trend would likely improve risk-adjusted returns.

## Concrete changes from the parent
1. **Replaced the 63-day rigid beta estimation window with a 30-day EWM window.** — This increases responsiveness to evolving market correlations, which is crucial given the high turnover regularizer, and prevents stale beta estimates from distorting the residual return during market shifts.
2. **Integrated a volatility-of-volatility (vol_of_vol) dampener based on the trailing std of the Parkinson range.** — This directly targets the negative Martin_recency by suppressing positions with unstable, volatile price paths, effectively pruning 'lottery' or 'junk' names that hurt drawdown consistency.
3. **Added a dividend-yield seasonality filter by comparing trailing 252-day yield to its 60-day moving average.** — This introduces a structural macro-anchor that is independent of price momentum, lowering the factor's high style_max_corr and providing a stabilizing effect on the ranking during non-trending markets.


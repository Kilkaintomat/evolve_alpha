# Factor `b1fd50d2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`c01f37c0`; explore=`3033a7e3`; inspirations=`72be62d8`, `584d3ae3`

## Why this mutation
I am introducing a robust Amihud-style liquidity proxy and an abnormal turnover signal to address microstructure inefficiencies while replacing the stale, high-autocorrelation signal logic. This hybrid approach preserves the market-neutral intent while shifting to a more responsive, volume-sensitive mechanism to improve information decay and reduce turnover costs.

## Insights used
- [strategy_mutation][harmful][high]: Factor autocorrelation is 0.995 (very slow), causing high signal staleness. Reduce the 20-day EMA smoothing factor to 5-10 days to improve responsiveness and reduce IC decay.
- [strategy_mutation][beneficial][medium]: Combine the residual-momentum signal with an 'abnormal turnover' factor (turnover / TS_MEAN(turnover, 60)) to capture institutional liquidity shocks which are currently ignored.
- [strategy_mutation][fragile][medium]: Price pressure (vwap-close)/turnover is a strong microstructure signal but dominated by outliers. Apply a robust scaling like rank/zscore to the denominator turnover before division.

## Concrete changes from the parent
1. **Replaced the high-autocorrelation signal with an abnormal turnover-weighted microstructure signal; specifically used (VWAP-Close) / ZSCORE(Turnover, 60) multiplied by (Turnover / TS_MEAN(Turnover, 60)).** — This change introduces a more responsive microstructure signal that captures institutional liquidity shocks via abnormal turnover while mitigating the impact of turnover outliers through ZSCORE normalization. It directly addresses the staleness of the previous factor.
2. **Reduced the smoothing EMA window from 20 bars to 8 bars to improve signal responsiveness.** — Shortening the EMA window decreases signal lag, which historical lineage suggests is necessary for this strategy to capture short-term alpha without being masked by excessive smoothing.


# Factor `de8d595e` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`81b0bf6e`; explore=`62f79f00`; inspirations=`d0c8082d`, `8549a8a1`

## Why this mutation
The factor currently suffers from excessive rank autocorrelation (0.998), making it too slow to adapt. By reducing the smoothing window and introducing an intraday reversal component, we aim to increase responsiveness and diversify the alpha sources while keeping turnover cost-effective.

## Insights used
- [strategy_mutation][harmful][high]: The current factor is too slow (autocorr 0.998), leading to high signal turnover penalty. Reduce the final EMA(40) window to 10-20 to increase responsiveness and improve ICIR.
- [strategy_mutation][beneficial][high]: The factor captures little turnover alpha. Add an intraday component like (open - close) / close to exploit overnight-intraday reversals, which are distinct from the current daily microstructure signals.

## Concrete changes from the parent
1. **Reduced the final rank smoothing window from EMA(40) to EMA(15) to increase signal responsiveness.** — High rank autocorrelation indicates that the factor is too rigid and slow to capture new alpha, leading to suboptimal performance in shifting regimes. A shorter EMA window allows for faster adjustment to cross-sectional shifts.
2. **Added an intraday reversal component (close - open) / open to the raw signal composite.** — Intraday reversals represent a microstructure anomaly distinct from trend-following and liquidity measures, helping to diversify the factor's mechanism and improve net alpha.


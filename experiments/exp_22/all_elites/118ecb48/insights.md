# Factor `118ecb48` — how the LLM arrived at it

**Mutation archetype:** Precision Optimization

**Parents:** exploit=`d7b8784c`; explore=`c09ca2de`; inspirations=`d8871087`, `3d54fa63`

## Why this mutation
The current factor suffers from extreme signal persistence (0.996 autocorr) and high turnover costs, leading to poor Martin ratio performance. By replacing the simple 20-bar EMA with a more responsive 10-bar DECAYLINEAR decay and introducing a Parkinson range volatility component to capture intraday noise, we expect to improve signal sensitivity and reduce turnover.

## Insights used
- [strategy_mutation][harmful][high]: The factor has an extremely high rank autocorrelation (0.996), leading to excessive signal persistence and poor Martin ratio. Introduce a faster-moving component or reduce the EMA window (currently 20) to increase signal responsiveness.
- [turnover_optimization][fragile][medium]: Annual signal turnover is 15.7, exceeding the threshold for optimal turnover costs (~10). Reducing the persistence of the EMA or adding mean-reversion components will lower turnover and improve net fitness.
- [strategy_mutation][beneficial][medium]: The current microstructure proxy (vw / c) - 1.0 is additive to the trend signal. Replace or complement this with a more robust micro-measure like Amihud illiquidity or Parkinson range volatility to enhance unique information.

## Concrete changes from the parent
1. **Replaced the 20-bar EMA smoothing with a 10-bar DECAYLINEAR to increase signal responsiveness and reduce autocorrelation.** — High factor autocorrelation leads to excessive signal persistence and poor responsiveness to new information, which is penalized by the fitness function. A shorter DECAYLINEAR window improves responsiveness and lowers turnover.
2. **Replaced the (vw/c)-1 microstructure proxy with a Parkinson Range volatility signal.** — Parkinson Range (log(high/low)^2) is a more robust estimator of intraday volatility and microstructure friction than a simple VWAP/Close ratio, providing a better noise filter in cross-sectional ranking.


# Factor `ae5329f3` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`a372184d`; explore=`db9206d5`; inspirations=`51d9f814`, `46a6932f`

## Why this mutation
The previous RSI-based momentum clone was rejected due to high style correlation and excessive turnover. I replaced the return-based logic with a VWAP-deviation mechanism conditioned by Parkinson range volatility to target microstructure inefficiencies, using a longer decay window to significantly lower signal churn.

## Insights used
- [strategy_mutation][harmful][high]
- [turnover_optimization][rigid][high]
- [new_mechanism][beneficial][high]

## Concrete changes from the parent
1. **Replaced return-based RSI momentum with a microstructure-sensitive VWAP deviation signal.** — Return-based signals are saturated and highly correlated; shifting to the gap between price and average volume-weighted execution provides a more robust microstructure-based signal.
2. **Introduced Parkinson volatility as a structural path-quality normalizer.** — Normalizing the signal by the high-low range (Parkinson volatility) effectively filters for regimes of high structural noise, preventing signal spikes during low-liquidity periods.
3. **Applied long-window DECAYLINEAR to enforce persistence.** — The original RSI factor had excessive churn (725.4 annual turnover). By smoothing with a 60-bar linear decay, we reduce daily ranking reshuffles and the associated turnover penalty.


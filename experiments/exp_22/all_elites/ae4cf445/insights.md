# Factor `ae4cf445` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`db9e0467`; explore=`5918b46f`; inspirations=`1b718871`, `7b871320`

## Why this mutation
The signal currently suffers from high turnover and noise. By introducing an Amihud lead-lag factor and a regime-based volatility dampener, we aim to improve signal quality and reduce unnecessary churn in the long-only book.

## Insights used
- [strategy_mutation][harmful][high]: The signal has high turnover (126.8) and low factor_autocorr_raw (0.768). The model relies heavily on momentum (40% weight). Introduce a slower, decay-based signal to reduce churn.
- [mechanism_expansion][beneficial][medium]: The Amihud illiquidity shock is underutilized. Incorporate a lead-lag interaction by multiplying the Amihud shock with the lagged market return to capture liquidity-sensitive market regime transitions.

## Concrete changes from the parent
1. **Introduced a volatility-scaled Amihud lead-lag mechanism; specifically, multiplied the Amihud shock by the lagged market return (mkt_ret.shift(1)) and normalized by rolling volatility.** — This targets regime-dependent liquidity risk, helping the factor distinguish between systemic and liquidity-driven price movements, which should improve the rank_icir.
2. **Replaced the fast, reactive momentum signal with a smoothed 60-day decay-based trend; specifically, applied DECAYLINEAR to the residual return.** — Reducing signal noise and increasing autocorrelation through linear decay directly addresses the high signal_turnover_ann and improves the factor's stability.


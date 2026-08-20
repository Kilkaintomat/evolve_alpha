# Factor `13eae233` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9d3a1c6f`; explore=`96cd7f30`; inspirations=`9513518b`, `32f7d33e`

## Why this mutation
The current signal has high turnover and relies on volatile components. I introduced a volume-weighted conviction scaler and volatility normalization to the microstructure pressure signal, and extended the decay window to stabilize the ranking.

## Insights used
- [strategy_mutation][beneficial][high]: High signal_turnover_ann (49.9) vs low autocorr-driven turnover target (~10) hurts fitness. Combine signals differently or increase DECAYLINEAR window to reduce churn and turnover penalty.
- [strategy_mutation][fragile][medium]: pressure (c/vwap - 1) is a microstructure signal. Introduce a volatility-normalization term by dividing by TS_STD(ret, 20) to ensure scaling is consistent across regime shifts.
- [new_mechanism][beneficial][high]: Incorporate intraday liquidity by adding a term based on volume/turnover shocks (e.g., volume/TS_MEAN(volume, 60)) to weight signal conviction by traded volume.

## Concrete changes from the parent
1. **Normalized microstructure pressure by 20-day return volatility and scaled by relative volume.** — Volatility normalization prevents signal spikes during high-volatility regimes, while volume-weighting ensures conviction is aligned with liquidity, reducing the impact of low-volume noise.
2. **Increased DECAYLINEAR smoothing window from 30 to 90 bars.** — Lengthening the smoothing window significantly reduces signal turnover, lowering the turnover regularizer penalty and improving the Martin ratio stability of the long-only book.


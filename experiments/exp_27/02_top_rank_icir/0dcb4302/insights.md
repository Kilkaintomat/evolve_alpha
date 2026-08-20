# Factor `0dcb4302` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`acd4a731`; explore=`1a71c15c`; inspirations=`775f0ce7`, `70e7d9ce`

## Why this mutation
The current signal is too persistent (autocorr 0.997), causing high turnover penalty and slow adaptation. I am introducing a more responsive mechanism that combines daily return reversal (mean reversion) with a volatility-weighted pressure signal, replacing the sluggish DECAYLINEAR(60) with a shorter, more adaptive structure.

## Insights used
- strategy_mutation[[beneficial]][high]: Factor is overly stable (autocorr 0.997), causing high turnover penalty (14.0). Mutation should reduce the DECAYLINEAR(60) window to 10-20 to improve adaptability and lower the rankIC decay horizon.
- strategy_mutation[[beneficial]][high]: The overnight_gap logic (open_p/close.shift(1)-1) ignores intraday trend reversal. Integrate a daily return reversal component TS_RANK(ret, 5) to capture short-term mean reversion.

## Concrete changes from the parent
1. **Replaced the sluggish 60-bar decay window with a 15-bar window and integrated a short-term reversal factor.** — Reducing the decay window makes the strategy more responsive to recent price changes, which is necessary to lower the extreme autocorrelation (0.997) and capture short-term mean reversion alpha.
2. **Integrated a 5-day return rank reversal component.** — Short-term mean reversion is a powerful anomaly in MOEX; combining this with microstructure pressure helps differentiate between alpha and noise.


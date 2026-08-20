# Factor `40d5d1a4` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3b15289a`; explore=`328fe90e`; inspirations=`38a9a6fb`, `7d20f279`

## Why this mutation
This mutation preserves the robust beta-residual structure while introducing a Parkinson volatility normalizer and replacing the noisy PV correlation with a cleaner, volume-weighted idiosyncratic return residual. These changes directly target the high signal turnover and poor beta-neutral performance identified in the lineage.

## Insights used
- [strategy_mutation][beneficial][high]: Current signal turnover (62.7) is inefficiently high... Reduce the 45-bar DECAYLINEAR smoothing window to 20-30 bars to increase signal agility and reduce lag-induced costs.
- [strategy_mutation][beneficial][high]: The Parkinson volatility normalizer is static. Multiply by (1 / (1 + TS_RANK(parkinson_vol, 60))) to emphasize signals during low-volatility regimes.
- [strategy_mutation][beneficial][medium]: Intraday pressure (c/v - 1) is currently a simple ratio. Consider using (close - vwap)/vwap to better capture institutional execution pressure.

## Concrete changes from the parent
1. **Reduced the DECAYLINEAR smoothing window from 45 to 25 bars.** — To decrease signal latency and combat the high turnover penalty, this change increases signal agility, allowing the factor to capture idiosyncratic alpha reversals more promptly.
2. **Replaced static volatility normalization with a relative rank-based Parkinson volatility penalty.** — Normalizing by the rank of the Parkinson range (high/low) focuses the signal on stable-regime mean reversion, improving the consistency of the alpha ranking.
3. **Refined intraday microstructure pressure to (close - vwap) / vwap.** — This metric better isolates execution-driven price deviations from the volume-weighted average, providing a cleaner signal of liquidity pressure than a simple price-to-vwap ratio.


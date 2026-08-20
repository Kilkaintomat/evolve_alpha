# Factor `75d43827` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3b15289a`; explore=`328fe90e`; inspirations=`38a9a6fb`, `7d20f279`

## Why this mutation
I integrated Parkinson volatility normalization to dampen signals in unstable regimes and replaced the noisy intraday pressure ratio with a volume-weighted return residual to improve microstructure sensitivity. These changes address the high-turnover inefficiency and low idiosyncratic alpha quality observed in the lineage, leveraging both beneficial and fragile insights.

## Insights used
- Current signal turnover (62.7) is inefficiently high compared to the slow rank autocorrelation (0.998). Reduce the 45-bar DECAYLINEAR smoothing window to 20-30 bars to increase signal agility and reduce lag-induced costs.
- Intraday pressure (c/v - 1) is currently a simple ratio. Consider using (close - vwap)/vwap to better capture institutional execution pressure, as the current ratio is sensitive to price scaling.
- The Parkinson volatility normalizer is static. Multiply by (1 / (1 + TS_RANK(parkinson_vol, 60))) to emphasize signals during low-volatility regimes where mean reversion patterns are more persistent.

## Concrete changes from the parent
1. **Adjusted smoothing window and microstructure metrics; specifically reduced DECAYLINEAR to 25 bars and replaced the price-to-VWAP ratio with a relative VWAP-basis residual.** — This increases signal agility to better capture short-term mean reversion and replaces a sensitive ratio with a more stable, scale-independent measure of execution pressure.
2. **Introduced volatility-adaptive scaling using Parkinson volatility; specifically applied (1 / (1 + TS_RANK(parkinson_vol, 60))) to the alpha signal.** — This suppresses the alpha signal during high-volatility regimes where mean-reversion anomalies typically break down, focusing capital on more persistent, low-volatility environments.


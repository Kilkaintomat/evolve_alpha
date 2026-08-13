# Factor `ca2abb1f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`9dd86ecb`; explore=`9325500d`; inspirations=`97245536`, `41af55b2`

## Why this mutation
The current strategy suffers from excessive signal autocorrelation (0.989) and poor path consistency (Martin recency -0.553). To improve, I am replacing the static EMA(30) smoothing with a volatile-adaptive smoothing layer and integrating a novel overnight-gap-vs-intraday-drift mechanism to better exploit microstructure inefficiencies.

## Insights used
- The signal combines vol-adjusted momentum, intraday pressure, and a liquidity gate. While effective, the high factor_autocorr_raw (0.989) indicates excessive smoothness; reduce EMA lag to improve responsiveness.
- Introduce a regime-dependent weighting using the USDRUB or brent trend to modulate signal intensity during market stress.
- The model lacks an overnight gap reversal signal. Incorporate a component that exploits the difference between open-to-close returns and overnight gaps to capture microstructure inefficiencies.

## Concrete changes from the parent
1. **Replaced static signal smoothing with a volatility-adaptive EMA, where the smoothing factor decays with trailing return volatility to improve responsiveness.** — High signal autocorrelation suggests the factor is too slow to react; by using a dynamic EMA, the factor becomes more responsive during volatile periods while remaining stable during quiet regimes, addressing the high factor_autocorr_raw.
2. **Integrated a macro-regime modulator based on USDRUB and Brent price trends to scale raw signals during heightened macro stress.** — The negative Martin recency highlights poor performance during specific regimes; modulating signal intensity by macro trends helps dampen the strategy during unfavorable environments, potentially improving path stability.
3. **Added an overnight-vs-intraday drift component to the intraday pressure mechanism to capture microstructure inefficiencies.** — This exploits the well-documented discrepancy between overnight gaps and subsequent intraday mean reversion, adding a new source of alpha independent of the pure trend signal.


# Factor `c765ff0f` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`539448df`; explore=`a5c24f59`; inspirations=`d2521ab1`, `7a2e97e7`

## Why this mutation
The current mechanism is suffering from high signal turnover due to an overly simplistic linear residualization. I am replacing the rigid 20-bar beta-residualization with a Parkinson-volatility-scaled microstructure pressure factor to capture regime-dependent mean reversion, and reducing the smoothing window to improve the information horizon as indicated by the IC decay metrics.

## Insights used
- [turnover_optimization][harmful][high]
- [strategy_mutation][beneficial][high]
- [threshold_tuning][fragile][medium]

## Concrete changes from the parent
1. **Replaced return-on-turnover residualization with a volatility-weighted microstructure pressure factor using high-low range (Parkinson volatility).** — Residualizing returns against turnover is conceptually noisy; using the Parkinson range (high/low) to normalize microstructure divergence captures liquidity-exhaustion anomalies more directly, which should improve the RankIC while remaining robust to volume spikes.
2. **Reduced the EMA smoothing window from 20 bars to 8 bars.** — The previous 20-bar EMA created excessive lag, resulting in an autocorrelation of 0.948 and poor short-term signal capture; a shorter window increases sensitivity to recent microstructure shifts, helping to align the information horizon with our T+1 execution constraints.


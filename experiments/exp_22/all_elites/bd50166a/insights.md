# Factor `bd50166a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`a5fa1a6c`; explore=`e6a2a78b`; inspirations=`b835550b`, `90e9050d`

## Why this mutation
This mutation transitions from a slow-moving price-channel factor to a hybrid microstructure-liquidity signal. By incorporating a volatility-normalized Z-score of volume and a longer-window spread proxy, we aim to reduce the excessive signal turnover identified in the lineage while maintaining the diversity benefits of a liquidity-focused mechanism.

## Insights used
- [strategy_mutation][harmful][high]
- [mechanism_shift][beneficial][high]
- [parameter_tuning][fragile][medium]

## Concrete changes from the parent
1. **Integrated a Z-score normalized volume shock measure and a 20-day spread proxy to replace the single-feature IMAX(60) approach.** — Moving from a single-asset price feature to a cross-sectional liquidity-interaction feature reduces style correlation with simple momentum and captures microstructure frictions that are less crowded.
2. **Increased signal smoothing to a 20-bar EMA and incorporated volatility-scaling (1/TS_STD).** — This directly addresses the high signal churn (autocorr 0.944) and the sensitivity to high-volatility, low-quality stocks, improving the RankICIR and turnover profile.


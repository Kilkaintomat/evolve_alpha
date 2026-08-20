# Factor `58311449` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`791e5f0d`; explore=`aed4bbf9`; inspirations=`d1731c40`, `196e217c`

## Why this mutation
The factor exhibits high rank autocorrelation and inconsistent performance during drawdowns. I am reducing the smoothing window to increase responsiveness, replacing the static FX dampener with a dynamic, sign-aware interaction, and introducing a volatility-of-volatility penalty to discard names with unstable, lottery-like price paths.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_innovation [beneficial] [high]
- threshold_tuning [beneficial] [high]

## Concrete changes from the parent
1. **Reduced smoothing window from 30 to 15 days.** — High rank autocorrelation (0.998) suggests the signal is too static; reducing the EMA window increases sensitivity to recent market regimes.
2. **Integrated volatility-of-volatility (vol_of_vol) penalty.** — Penalizes names with unstable, lottery-like price paths, which should improve the Martin_recency metric and suppress drawdowns.
3. **Replaced additive FX conviction with multiplicative scaling.** — FX regime strength acts as a multiplier on alpha conviction rather than an arbitrary bias, allowing for more nuanced signal modulation during high-volatility macro periods.


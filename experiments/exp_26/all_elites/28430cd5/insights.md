# Factor `28430cd5` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`4f3dfe47`; explore=`689d4df7`; inspirations=`64f9e0b9`, `0d4469f4`

## Why this mutation
The factor currently suffers from extreme persistence (autocorrelation 0.997) and slow signal decay. I am replacing the 60-day EMA with a 15-day EMA to improve responsiveness and incorporating an overnight gap signal to capture liquidity friction anomalies more effectively.

## Insights used
- [strategy_mutation][beneficial][high]
- [mechanism_expansion][beneficial][medium]

## Concrete changes from the parent
1. **Shortened the signal smoothing window from 60 days to 15 days.** — High autocorrelation (0.997) indicates the signal is too sluggish, missing short-term alpha. A 15-day window improves signal agility and recency.
2. **Integrated an overnight gap component (open/close ratio) into the liquidity friction estimation.** — Corwin-Schultz spreads alone miss information contained in overnight price jumps. Combining this with friction proxies helps isolate transient anomalies better.
3. **Switched from ZSCORE to RANK for the final signal cross-sectional normalization.** — RANK is more robust to outliers and ensures a uniform cross-sectional distribution, which helps improve RankICIR in MOEX, where tail risks are significant.


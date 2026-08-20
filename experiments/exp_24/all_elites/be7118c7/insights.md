# Factor `be7118c7` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`ca907563`; explore=`628f8741`; inspirations=`6ec6ba8e`, `8a90f8b8`

## Why this mutation
Increased signal decay windows to 360 days to stabilize turnover and leverage the benefits of longer-term persistence, while introducing a volume-to-turnover ratio anomaly to capture microstructure liquidity signals. These changes address the high signal turnover and missing liquidity anomalies observed in the lineage, targeting an improvement in fitness through reduced costs and enhanced signal diversity.

## Insights used
- High signal turnover (37.1) penalizes fitness. Current mechanism combines gap and trend with 240-day decay. Increasing decay window to 360+ or using adaptive decay could lower turnover and improve net fitness.
- The factor ignores volume-based anomalies. Incorporating 'turnover' (volume/shares outstanding) or 'vwap' deviation as a conditioning factor could capture microstructure alpha distinct from the current price-only logic.

## Concrete changes from the parent
1. **Increased decay window for signal synthesis from 240 days to 360 days.** — Extending the decay window stabilizes the signal by reducing high-frequency noise, which lowers signal turnover and the associated penalty, directly addressing the lineage insight regarding excessive turnover.
2. **Integrated an abnormal turnover liquidity anomaly as a conditioning factor.** — By incorporating a ratio of current turnover to its 20-day mean, the factor captures liquidity-driven anomalies and microstructure information that was previously ignored, diversifying the alpha source.


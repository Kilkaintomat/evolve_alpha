# Factor `1a95e8df` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`f409f5c4`; explore=`0e908435`; inspirations=`82579af3`, `2e3ab6af`

## Why this mutation
I have combined the liquidity-adjusted price-volume mechanism with a smoothed overnight gap reversal component to improve the signal's persistence and beta-neutrality. The use of ZSCORE and expanded window lengths addresses the excessive turnover and lack of cross-sectional nuance seen in previous versions.

## Insights used
- strategy_mutation [harmful] [high]
- mechanism_design [rigid] [high]
- new_mechanism [beneficial] [high]

## Concrete changes from the parent
1. **Implemented a multi-component alpha combining overnight gap mean-reversion with a VWAP-based liquidity anomaly.** — Integrating overnight gaps captures structural market-open inefficiencies, while VWAP-based metrics provide cross-sectional nuance, together reducing reliance on high-frequency noise.
2. **Replaced binary boolean logic with smoothed cross-sectional ZSCORE.** — Continuous rank-based metrics provide a more stable signal gradient, reducing turnover and improving RankIC consistency across the cross-section.


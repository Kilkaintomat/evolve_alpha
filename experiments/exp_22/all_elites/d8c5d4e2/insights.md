# Factor `d8c5d4e2` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`31db0be0`; explore=`3ddcf550`; inspirations=`4823b4ba`, `3fe097a8`

## Why this mutation
I am replacing the noisy short-term price-volume correlation with a more robust VWAP-pressure mechanism to better capture institutional microstructure frictions, while increasing the smoothing window to reduce signal turnover as per the lineage insights.

## Insights used
- strategy_mutation
- mechanism_expansion
- threshold_tuning

## Concrete changes from the parent
1. **Replaced the noisy high/volume correlation with a VWAP-pressure signal defined by (close / vwap - 1.0) * turnover.** — Shifting from raw price-volume correlation to vwap-relative pressure better identifies liquidity-driven institutional order flow, which is less saturated than simple momentum factors.
2. **Increased the smoothing decay window from 5 to 20 bars and added a 60-day rolling Amihud divergence term.** — Expanding the decay window directly addresses the excessive turnover (128.4) observed in the lineage, while the Amihud term adds a structural liquidity-risk component to improve factor persistence.


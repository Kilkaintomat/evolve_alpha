# Factor `f573cb8e` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`8f38856b`; explore=`01584d83`; inspirations=`7a20679e`, `73af7c4d`

## Why this mutation
I am transforming the high-turnover, low-decay alpha by introducing a low-frequency price-volume correlation mechanism and applying strong temporal smoothing to enforce long-term persistence. This addresses the harmful turnover and volatility insights while preserving the novel, low-correlation style of the parent.

## Insights used
- The signal has high turnover (91.4) and low IC decay (1.0). The mechanism is too fast. Replace 60-day decay with 252-day or higher to stabilize ranks.
- Explore 'price-volume interplay' by using the correlation of volume and return (VROC) instead of raw Amihud, which is currently yielding insignificant RankIC (-0.0038).

## Concrete changes from the parent
1. **Implemented a low-frequency price-volume correlation feature using a 126-day rolling window to capture structural execution frictions.** — Moving from high-frequency Amihud to a long-horizon price-volume correlation captures persistent institutional flow patterns, which are inherently slower and more stable for a ranking-based alpha.
2. **Replaced the short-term 60-day EMA with a 252-day DECAYLINEAR to enforce long-term structural persistence.** — High turnover metrics indicated that the signal was capturing noise rather than alpha. Enforcing a longer decay horizon penalizes high-frequency churn and forces the factor to align with long-term rank stability.


# Factor `82c635e6` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`3ce8b796`; explore=`df91eaf6`; inspirations=`aea206d9`, `93509467`

## Why this mutation
The prior strategy relied on excessively long DECAYLINEAR windows (720), which caused high lag and turnover. By reducing these to 60-120 bars, we improve agility, while the introduction of a Corwin-Schultz spread proxy provides a more robust microstructure edge than the previous static turnover normalization.

## Insights used
- High turnover (108.2) penalizes fitness. DECAYLINEAR(720) is too long for some components; consider increasing decay on abnormal_turnover to stabilize rankings and reduce turnover.
- Current liquidity conditioning relies on 20-day turnover. Incorporate a Corwin-Schultz spread proxy using high/low price ratios to detect liquidity-stressed names, improving performance during high-volatility regimes.

## Concrete changes from the parent
1. **Replaced static 720-day DECAYLINEAR smoothing with 60-120 day moving averages; specifically reduced the signal horizon to improve agility.** — Long decay windows create excessive lag and signal persistence that does not account for regime shifts. Reducing these windows allows the factor to react to recent market dynamics, improving RankICIR and reducing turnover penalty.
2. **Introduced a Corwin-Schultz spread proxy using rolling high/low ratios; specifically replaced raw turnover with a liquidity-stress indicator.** — Standard turnover metrics often fail to capture liquidity stress during high-volatility regimes. A spread proxy derived from high/low price ratios provides a structural liquidity signal that is more robust than simple volume counts.


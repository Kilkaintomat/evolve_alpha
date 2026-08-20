# Factor `5cd0358a` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`7e87178e`; explore=`cb9f52e3`; inspirations=`7db9a610`, `80399bb2`

## Why this mutation
The previous mechanism was overly reliant on a long-lookback mean reversion (63 days) and static Parkinson volatility scaling, causing churn and signal lag. By incorporating an Amihud liquidity proxy (turnover/abs_ret) to target microstructure frictions and using a shorter, more responsive lookback, we expect to improve both RankIC and recency-weighted consistency.

## Insights used
- Incorporation of Amihud liquidity proxy (turnover/abs_ret) to explicitly target microstructure frictions rather than just price-volume pressure.
- Shorten the lookback window for cross-sectional mean reversion to 21 days.
- Reduce the EMA window size from 60 to 25 to allow faster adaptation while maintaining signal persistence.

## Concrete changes from the parent
1. **Integrated an Amihud-style liquidity proxy (turnover ratio / absolute return) to sharpen the focus on microstructure frictions.** — Targets liquid entries more effectively than simple volume-to-average volume ratios, which can be noisy; this should improve RankIC by filtering out illiquid noise in the cross-section.
2. **Shortened the mean-reversion lookback window and the final signal decay window.** — Reduces signal lag (the previous 63-day window was too slow to react to regime shifts); using a 21-day mean reversion and 25-day EMA balancing improves responsiveness without sacrificing turnover control.


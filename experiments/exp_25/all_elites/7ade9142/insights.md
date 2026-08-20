# Factor `7ade9142` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`f308e0d1`; explore=`339eab03`; inspirations=`2f52a0ce`, `04b08d0c`

## Why this mutation
I have enhanced the microstructure signal by replacing the sluggish 252-day market trend with a more responsive relative strength indicator (price vs. 200-day EMA). Additionally, I incorporated the overnight price gap and utilized daily turnover rankings to normalize the Amihud liquidity proxy, improving signal conviction and responsiveness while maintaining low-churn dynamics.

## Insights used
- [strategy_mutation][beneficial][high]: Replace the simple market trend sign with a relative strength indicator (e.g., price vs. 200-day moving average) to improve sensitivity to short-term regime shifts.
- [strategy_mutation][beneficial][high]: The factor currently neglects overnight price gaps (Close-to-Open). Incorporating a gap-based reversal component could improve the rank_ic (currently 0.0114) significantly.
- [matrix_reinitialization][beneficial][high]: The Amihud/Parkinson ratio (micro_signal) is inherently noisy. Incorporating the 'turnover' ranking or 'Amihud shock' (change in liquidity) should replace the static 60-bar EMA smoothing.

## Concrete changes from the parent
1. **Replaced the slow 252-day market trend regime-gate with a responsive relative strength indicator (Close vs 200-day EMA).** — The 252-day trend was too slow, causing signal lag. The 200-day EMA relative strength provides a more current assessment of the prevailing market trend, allowing the factor to adapt faster to regime changes.
2. **Integrated an overnight sentiment component (Close-to-Open gap) and rank-normalized liquidity signals.** — Overnight gaps often contain unique microstructure information that is missed by daily bars. Combining this with rank-normalized Amihud/Parkinson ratios improves cross-sectional stability and outlier robustness, leading to higher Rank IC.


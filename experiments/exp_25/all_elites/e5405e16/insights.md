# Factor `e5405e16` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`d423e788`; explore=`54218566`; inspirations=`3e66429d`, `63fe94c9`

## Why this mutation
I am introducing a multi-scale reversal mechanism that combines short-term microstructure pressure (VWAP/Close) with a normalized Amihud liquidity metric. By using cross-sectional normalization (ZSCORE) and a faster decay horizon (20-day EMA), I address the excessive persistence and scaling issues noted in the prior generation while maintaining diversity from standard momentum clones.

## Insights used
- Factor autocorrelation is 0.992, indicating excessive persistence (too slow).
- Replacing this with a simpler DELTA/rank-based interaction would reduce noise and improve signal stability.
- Explore 'price-volume interaction' by adding a term comparing the volume-weighted average price to the close price, normalized by ATR, to detect potential intraday reversals.

## Concrete changes from the parent
1. **Implemented a ZSCORE-normalized multi-factor alpha composed of microstructure pressure and liquidity risk.** — Normalizing components before summation ensures that illiquidity and execution pressure contribute equally to the ranking, preventing one factor from dominating the signal.
2. **Reduced smoothing window from 120-day EMA to 20-day EMA.** — Decreasing the decay horizon accelerates signal response to residual return patterns, reducing the excessive autocorrelation observed in previous generations.


# Factor `df0306e1` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`05e6332a`; explore=`d8871087`; inspirations=`d7b8784c`, `8549a8a1`

## Why this mutation
I am introducing an overnight gap signal (Open/Close) and a volume-turnover interaction (Volume/SharesOutstanding) to diversify the mechanism away from pure price-VWAP trends, specifically addressing the high style correlation and excessive persistence identified in the parent. By combining these orthogonal signals with a volatility-scaled decay, I expect to improve RankICIR consistency and reduce the style_max_corr while maintaining the strong fitness baseline.

## Insights used
- mechanism_addition
- mechanism_expansion
- style_diversification

## Concrete changes from the parent
1. **Integrated an overnight gap component (Open/Close ratio) to capture regime-specific overnight risk premia.** — Overnight gaps are orthogonal to intraday VWAP pressure. Adding this provides a new source of alpha that helps decorrelate the factor from standard momentum, reducing style_max_corr.
2. **Weighted price pressure signals by volume/turnover (Volume/SharesOutstanding) to ensure signal reliability.** — Volume-based weighting filters out noise from illiquid periods where price movements are less reliable. This improves the quality of the cross-sectional ranking.
3. **Implemented volatility-based scaling using a 252-day trailing standard deviation.** — This acts as a risk-management layer to down-weight high-volatility regimes, directly addressing the poor Martin recency scores by dampening large, volatile factor swings.


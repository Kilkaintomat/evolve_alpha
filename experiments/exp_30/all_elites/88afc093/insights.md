# Factor `88afc093` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`130b06e1`; explore=`0ab675f1`; inspirations=`82579af3`, `0e908435`

## Why this mutation
The mutation shifts from high-frequency boolean price noise to a persistent macro-conditioned liquidity signal. By combining Amihud liquidity with USDRUB trend filters and using ZSCORE for continuous distribution, we reduce style correlation and turnover while improving RankIC stability.

## Insights used
- turnover_reduction
- signal_decomposition
- style_diversification
- new_mechanism

## Concrete changes from the parent
1. **Implemented a macro-conditioned liquidity factor; specifically using the product of Amihud illiquidity and the 60-day USDRUB trend.** — High turnover from price-only signals is replaced by a structural liquidity-based factor. Macro-conditioning provides persistence that is less susceptible to daily microstructure noise, addressing the turnover penalty.
2. **Replaced binary boolean ranking with a Z-scored continuous distribution.** — Binary signals provide poor tail information for the optimizer. Z-scoring enables the long-only book to better distinguish between high and low performing assets, improving overall RankIC.


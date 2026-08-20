# Factor `97729707` — how the LLM arrived at it

**Mutation archetype:** Hybrid

**Parents:** exploit=`ebc05e7d`; explore=`bb5903be`; inspirations=`8686a669`, `b299648b`

## Why this mutation
This mutation implements a regime-switching alpha mechanism using Brent crude oil trends to adjust the risk exposure, addressing the inconsistent Martin ratio noted in the lineage. I also integrated microstructure-based liquidity signals (Corwin-Schultz proxy) and smoothed the signal synthesis with longer-term operators to stabilize turnover and improve IC decay characteristics.

## Insights used
- turnover_optimization
- mechanism_expansion
- policy_bias

## Concrete changes from the parent
1. **Integrated a macro-regime filter using 60-day Brent oil trends to modulate signal sign during potentially volatile regimes.** — High drawdowns and poor Martin recency suggest the factor needs to adapt to market stress. Scaling by a macro-trend captures regime shifts that cause factor underperformance.
2. **Added Corwin-Schultz spread proxy (high/low ratios over 20 days) as a liquidity-premium signal.** — Capturing liquidity premiums via microstructure proxies diversifies the alpha mechanism beyond simple momentum, potentially lowering style_max_corr.
3. **Increased signal smoothing using 120-day DECAYLINEAR and 60-day EMA windows.** — The high turnover regularizer and inconsistent rank IC indicate excessive noise in the raw signal. Longer windows enforce temporal stability and reduce turnover costs.


# Factor `cb7fde20` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`77afc7ee`; explore=`e788db0b`; inspirations=`cf3d1828`, `90d0f314`

## Why this mutation
Combined liquidity-adjusted momentum with a macro-regime tilt and intraday volatility range to improve mechanism robustness while reducing turnover through adaptive smoothing. The strategy replaces the rigid IMAX recency with a more nuanced volume-turnover-volatility interaction to lower style correlation to traditional momentum.

## Insights used
- strategy_mutation
- turnover_optimization
- mechanics_diversification

## Concrete changes from the parent
1. **Replaced raw high-recency with a liquidity-volatility hybrid signal; specifically used (ret / turnover_ratio) normalized by Parkinson range.** — This change reduces the style-clone dependency on price momentum and incorporates microstructure frictions, which provides a more robust signal than raw price recency.
2. **Introduced a macro-conditioning multiplicative factor based on USDRUB trend; specifically calculated using TS_MEAN of delta(USDRUB).** — Macro-conditioning helps stabilize performance across different market cycles, addressing the poor consistency observed in the parent factor's Martin_recency.
3. **Increased signal smoothing window to 60 bars using DECAYLINEAR; specifically replaced the constant 30-bar window.** — Extending the window reduces signal churn and lowers turnover regularizer costs, which is critical for maintaining stable performance in the long-only book.


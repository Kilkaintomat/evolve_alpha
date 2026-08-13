# Factor `ae084833` — how the LLM arrived at it

**Mutation archetype:** Guided Innovation

**Parents:** exploit=`630512e3`; explore=`db959d79`; inspirations=`41c23d0e`, `41babfed`

## Why this mutation
This mutation introduces a volume-price divergence signal (VWAP deviation) and liquidity-surprise (volume-weighted returns) to improve alpha uniqueness and microstructure sensitivity, addressing the 'style_max_corr' and 'turnover_optimization' insights. By using an EMA(20) window, we balance signal immediacy with necessary noise reduction to improve the recency-weighted Sharpe and RankICIR.

## Insights used
- [turnover_optimization]
- [mechanism_diversification]
- [mechanism_expansion]

## Concrete changes from the parent
1. **Integration of volume-weighted relative volatility and microstructure pressure (VWAP divergence).** — Incorporating VWAP-based divergence (Close minus VWAP) captures intraday liquidity imbalances, while volume-weighted return residuals normalize for speculative noise. This expands the signal mechanism beyond simple returns, aiming to reduce correlation with standard momentum factors (style_max_corr).
2. **Adaptive smoothing via EMA(20) and ZSCORE normalization.** — Replacing static windows with shorter EMA-based smoothing reduces signal lag, directly addressing the high turnover and autocorrelation observed in previous iterations while improving the recency-weighted metrics (RankICIR_recency).


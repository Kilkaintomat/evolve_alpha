# Factor `b00463ca` — how the LLM arrived at it

**Mutation archetype:** Computational Reinvention

**Parents:** exploit=`342dcb53`; explore=`4b0b170b`; inspirations=`3f6bbff0`, `41c1405e`

## Why this mutation
The current factor suffers from excessive turnover and low information persistence due to static smoothing and primitive liquidity filtering. I am replacing the static decay and macro-volatility filters with a regime-adaptive structure that uses turnover-weighted VWAP mean reversion and dynamic volatility-of-volatility to improve signal quality and reduce unnecessary churn.

## Insights used
- Factor autocorrelation is 0.031 while turnover cost is high (305.3). Current ranking is too volatile. Increase smoothing or use slower windows to improve rank_icir.
- Incorporate cross-sectional lead-lag (market return momentum) or Amihud illiquidity measures (using volume/value data) to differentiate from current momentum-heavy style.
- Relax to 0.3 to increase coverage without significant slippage.

## Concrete changes from the parent
1. **Replaced static momentum and smoothing with a regime-aware Alpha signal using turnover-weighted VWAP divergence and Amihud illiquidity metrics.** — By incorporating microstructure signals (VWAP divergence) and liquidity-risk measures (Amihud), the factor gains predictive power on institutional flow rather than relying on stale price momentum; this directly addresses the high turnover and low autocorrelation issues.
2. **Introduced dynamic volatility-of-volatility filtering to replace static dampening.** — Static vol-scaling fails in changing regimes; dynamically scaling by recent volatility-of-volatility ensures the signal is suppressed during high-uncertainty periods, protecting the book from drawdowns.
3. **Relaxed the liquidity filter from 0.5 to 0.3 quantile and applied decay-linear smoothing.** — Expanding the universe coverage while applying more robust smoothing reduces the signal's sensitivity to transient noise, stabilizing the ranking and reducing turnover costs.

